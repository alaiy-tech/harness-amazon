# The harness's only way to Modal: this holds the Modal token, so laptops need just MODAL_URL and MODAL_KEY.
# Once Modal's monthly limit is reached, jobs go to our own AWS photo server instead (gpu_server/worker.py), which is
# started here when there is work and turns itself off.
# Photos are too big for a Lambda request, so each job's input and output go through S3 as JSON.
import base64
import hmac
import json
import os
import re
import time
import uuid
from datetime import UTC, datetime

import boto3
import modal
from botocore.config import Config
from botocore.exceptions import ClientError

from harness.wire import pack, unpack

METHODS = {("harness-ocr", "Reader", "read_many"), ("harness-ocr", "Masker", "mask_many"),
           ("harness-upscale", "Upscaler", "upscale_many"), ("harness-translate", "Translator", "translate")}
APPS = {app for app, _, _ in METHODS}
FREE = ("Free Storage", "Network Egress Allowance", "Reservation Adjustment")
# the region's own address: links to the global one redirect while a bucket is new
s3 = boto3.client("s3", endpoint_url=f"https://s3.{os.environ['AWS_REGION']}.amazonaws.com", config=Config(signature_version="s3v4"))
FULL = ("InsufficientInstanceCapacity", "Unsupported")
WAIT = 840  # seconds, inside this Lambda's 900: a new server needs about 8 minutes


def link(action, key):
    return s3.generate_presigned_url(action, Params={"Bucket": os.environ["BUCKET"], "Key": key}, ExpiresIn=900)


def modal_bill():
    # this month's cost for the whole workspace that eats credits or is billed (free storage and egress left out)
    bill = modal.Workspace.from_context().billing.summary()
    return round(float(bill.metered_cost + sum(bill.adjustments.get(k, 0) for k in FREE)), 2)


def spend():
    # Modal refuses to give its bill when asked for every job, so all jobs share one answer for a minute (an hour if it refuses)
    bucket = os.environ["BUCKET"]
    for wait in (3, 5, 10, 20, None):
        now = time.time()
        saved = json.loads(s3.get_object(Bucket=bucket, Key="modal_bill.json")["Body"].read()) if there("modal_bill.json") else {"at": 0}
        if now - saved["at"] < 60:
            return saved["usd"]
        try:
            usd = modal_bill()
        except modal.exception.ResourceExhaustedError:
            if now - saved["at"] < 3600:
                return saved["usd"]
            if not wait:
                raise
            time.sleep(wait)  # another job that asked at the same time saves the answer meanwhile
            continue
        s3.put_object(Bucket=bucket, Key="modal_bill.json", Body=json.dumps({"at": now, "usd": usd}).encode())
        return usd


def aws_days(since):
    # the photo server writes its own cost per day (gpu_server/worker.py)
    bucket = os.environ["BUCKET"]
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket=bucket, Prefix="spend/", StartAfter=f"spend/{since}").get("Contents", [])]
    return [{"day": k[6:16], "usd": sum(json.loads(s3.get_object(Bucket=bucket, Key=k)["Body"].read()).values())} for k in keys]


def aws_spend():
    return round(sum(d["usd"] for d in aws_days(f"{datetime.now(UTC):%Y-%m}")), 2)


def ec2(region):
    return boto3.client("ec2", region_name=region)


def start_server():
    regions = json.loads(os.environ["GPU"])
    up = [{"Name": "tag:Name", "Values": ["harness-gpu"]}, {"Name": "instance-state-name", "Values": ["pending", "running"]}]
    if any(ec2(r["region"]).describe_instances(Filters=up)["Reservations"] for r in regions):
        return
    for r, (kind, usd), subnet in ((r, t, n) for r in regions for t in r["types"].items() for n in r["subnets"]):
        boot = f"#!/bin/bash\n/opt/harness/start.sh {os.environ['BUCKET']} {usd} {os.environ['AWS_LIMIT_USD']}\n"
        try:
            # jobs arrive several at once: the same token within 5 minutes gives the same server, not a second one
            ec2(r["region"]).run_instances(
                ImageId=r["image"], InstanceType=kind, SubnetId=subnet, MinCount=1, MaxCount=1, SecurityGroupIds=[r["group"]],
                IamInstanceProfile={"Name": "harness-gpu"}, UserData=boot, InstanceInitiatedShutdownBehavior="terminate",
                MetadataOptions={"HttpTokens": "required"}, ClientToken=f"harness-gpu-{kind}-{subnet}-{int(time.time() // 300)}",
                TagSpecifications=[{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": "harness-gpu"}]}])
            return
        except ClientError as e:
            if e.response["Error"]["Code"] not in FULL:
                raise


def there(key):
    try:
        return bool(s3.head_object(Bucket=os.environ["BUCKET"], Key=key))
    except ClientError as e:
        if e.response["Error"]["Code"] != "404":
            raise
        return False


def run_on_aws(job, target):
    bucket, start, looked = os.environ["BUCKET"], time.time(), 0
    s3.put_object(Bucket=bucket, Key="queue/" + job, Body=json.dumps(target).encode())
    while time.time() - start < WAIT:
        if there(job + ".out"):
            return 200, {"get": link("get_object", job + ".out")}
        if there(job + ".err"):
            return 500, {"error": "AWS photo server: " + s3.get_object(Bucket=bucket, Key=job + ".err")["Body"].read().decode()}
        if time.time() - looked > 30:
            start_server()  # also when it turned itself off just before this job, or AWS was full a moment ago
            looked = time.time()
        time.sleep(2)
    s3.delete_object(Bucket=bucket, Key="queue/" + job)
    return 503, {"error": "AWS photo server gave no answer in 14 minutes: AWS may have no free GPU server, try again later"}


def new_job(ask):
    job = uuid.uuid4().hex
    return 200, {"job": job, "put": link("put_object", job + ".in")}


def run_job(ask):
    target = (ask["app"], ask["cls"], ask["method"])
    if target not in METHODS or not re.fullmatch(r"[0-9a-f]{32}", ask["job"]):
        return 400, {"error": "unknown job"}
    usd, limit = spend(), float(os.environ["LIMIT_USD"])
    if usd >= limit or ask.get("on") == "aws":  # "on" is for trying the AWS server before Modal's limit
        aws, aws_limit = aws_spend(), float(os.environ["AWS_LIMIT_USD"])
        if aws >= aws_limit:
            return 402, {"error": f"photo spend this month is ${usd} on Modal and ${aws} on AWS, at or over ${limit:g} and ${aws_limit:g}"}
        return run_on_aws(ask["job"], target)
    items = unpack(s3.get_object(Bucket=os.environ["BUCKET"], Key=ask["job"] + ".in")["Body"].read())
    try:
        cls = modal.Cls.from_name(*target[:2])
        if ask.get("scaledown"):  # a batch keeps its containers warm between groups; these are their own containers
            cls = cls.with_options(scaledown_window=min(max(int(ask["scaledown"]), 30), 300))
        out = getattr(cls(), target[2]).remote(items)
    except modal.exception.NotFoundError:
        return 404, {"error": f"{target[0]} is not on this Modal account: run scripts/setup_modal.py"}
    s3.put_object(Bucket=os.environ["BUCKET"], Key=ask["job"] + ".out", Body=pack(out))
    return 200, {"get": link("get_object", ask["job"] + ".out")}


def status(ask):
    missing = []
    for app, cls, _ in sorted(METHODS):
        try:
            modal.Cls.from_name(app, cls).hydrate()
        except modal.exception.NotFoundError:
            missing.append(app)
    return 200, {"spend_usd": spend(), "missing_apps": sorted(set(missing))}


def spends(ask):
    usd, aws, limit, aws_limit = spend(), aws_spend(), float(os.environ["LIMIT_USD"]), float(os.environ["AWS_LIMIT_USD"])
    return 200, {"spend_usd": usd, "limit_usd": limit, "aws_usd": aws, "aws_limit_usd": aws_limit, "ok": usd < limit or aws < aws_limit}


def costs(ask):
    start = datetime.fromisoformat(ask["start"]).replace(tzinfo=UTC)
    return 200, [{"day": r.interval_start.date().isoformat(), "usd": float(r.cost), "app": r.description}
                 for r in modal.Workspace.from_context().billing.report(start=start) if r.description in APPS] + aws_days(ask["start"])


ACTIONS = {"new_job": new_job, "run_job": run_job, "status": status, "spend": spends, "costs": costs}


def handler(event, context):
    sent = event["headers"].get("x-modal-key", "")
    if not hmac.compare_digest(sent.encode(), os.environ["MODAL_KEY"].encode()):
        code, out = 403, {"error": "wrong key"}
    else:
        body = event.get("body") or "{}"
        ask = json.loads(base64.b64decode(body) if event.get("isBase64Encoded") else body)
        action = ACTIONS.get(ask.get("action"))
        code, out = action(ask) if action else (400, {"error": "unknown action"})
    return {"statusCode": code, "headers": {"content-type": "application/json"}, "body": json.dumps(out)}
