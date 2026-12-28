# Builds the disk image of the AWS photo server (gpu_server/worker.py and the Modal apps' code and models), and lets the
# harness-modal Lambda start servers from it once Modal's monthly limit is reached. Run it again after changing the worker or
# modal_apps/. Costs about $1. Servers have no incoming access; the image holds no keys.
import base64
import io
import json
import tarfile
import time

import boto3
from deploy_lambda import REGION, ROOT, aws, lam, update
from setup_modal import NAME, code

from harness.run import AWS_LIMIT_USD

GPU = "harness-gpu"
REGIONS = ["us-east-1", "us-west-2"]  # tried in this order; Mumbai had no free g5 for long stretches (28 Dec 2026)
TYPES = {"g5.xlarge": 1.006, "g5.2xlarge": 1.212}  # USD per hour in both, tried in this order
ec2 = {r: boto3.client("ec2", region_name=r) for r in REGIONS}
iam, s3 = aws["iam"], aws["s3"]
BASE = "Deep Learning OSS Nvidia Driver AMI GPU PyTorch 2.12 (Ubuntu 24.04)*"
START = """#!/bin/bash
shutdown -h +360
T=$(curl -sX PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 300')
export BUCKET=$1 USD_PER_HOUR=$2 LIMIT_USD=$3 AWS_REGION=%s
export SERVER=$(curl -s -H "X-aws-ec2-metadata-token: $T" http://169.254.169.254/latest/meta-data/instance-id)
cd /opt/harness && export HOME=/root PYTHONPATH=/opt/harness
/opt/venv/bin/python -m gpu_server.worker > /var/log/harness.log 2>&1
shutdown -h now
""" % REGION


def build_script(bucket):
    files = [ROOT / "gpu_server" / "worker.py", ROOT / "harness" / "wire.py", *(ROOT / "modal_apps").glob("*.py")]
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:xz") as t:
        for f in files:
            t.add(f, f.relative_to(ROOT))
        start = tarfile.TarInfo("start.sh")
        start.size, start.mode = len(START), 0o755
        t.addfile(start, io.BytesIO(START.encode()))
    return f"""#!/bin/bash
shutdown -h +50
exec > /var/log/build.log 2>&1
set -x
export HOME=/root
mkdir -p /opt/harness && cd /opt/harness && echo {base64.b64encode(out.getvalue()).decode()} | base64 -d | tar xJ
(while fuser /var/lib/dpkg/lock-frontend; do sleep 3; done; apt-get update && apt-get install -y python3-venv libgl1 libglib2.0-0t64)
python3 -m venv /opt/venv && P=/opt/venv/bin/python
$P -m pip install -q torch==2.9.1 transformers==4.56.0 accelerate huggingface_hub spandrel pillow numpy rapidocr==3.10.1 onnxruntime==1.32.0 opencv-python-headless rembg==2.0.94 modal==1.7.1 boto3
curl -fsSL -o /x4.pth https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth
$P -c "from huggingface_hub import snapshot_download; snapshot_download('tencent/HY-MT1.5-1.8B', local_dir='/model')"
PYTHONPATH=/opt/harness $P -m gpu_server.worker selftest
$P -c "import boto3; boto3.client('s3', region_name='{REGION}').upload_file('/var/log/build.log', '{bucket}', 'build.log')"
sync; shutdown -h now
"""


def ensure_role(bucket):
    try:
        iam.create_role(RoleName=GPU, AssumeRolePolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]}))
        iam.create_instance_profile(InstanceProfileName=GPU)
        iam.add_role_to_instance_profile(InstanceProfileName=GPU, RoleName=GPU)
        time.sleep(15)
    except iam.exceptions.EntityAlreadyExistsException:
        pass
    iam.put_role_policy(RoleName=GPU, PolicyName=GPU, PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": jobs(bucket)}))


def jobs(bucket):
    return [{"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], "Resource": f"arn:aws:s3:::{bucket}/*"},
            {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": f"arn:aws:s3:::{bucket}"}]


def network(region):
    subnets = ec2[region].describe_subnets(Filters=[{"Name": "default-for-az", "Values": ["true"]}])["Subnets"]
    vpc = subnets[0]["VpcId"]
    found = ec2[region].describe_security_groups(Filters=[{"Name": "group-name", "Values": [GPU]}, {"Name": "vpc-id", "Values": [vpc]}])["SecurityGroups"]
    group = found[0]["GroupId"] if found else ec2[region].create_security_group(
        GroupName=GPU, Description="harness photo server: no incoming access", VpcId=vpc)["GroupId"]
    return {"region": region, "group": group, "subnets": [n["SubnetId"] for n in subnets], "types": TYPES}


def launch(net, script):
    here = ec2[net["region"]]
    base = max(here.describe_images(Owners=["amazon"], Filters=[{"Name": "name", "Values": [BASE]}])["Images"], key=lambda i: i["CreationDate"])
    for _ in range(20):
        for kind in TYPES:
            for subnet in net["subnets"]:
                try:
                    return here.run_instances(
                        ImageId=base["ImageId"], InstanceType=kind, SubnetId=subnet, MinCount=1, MaxCount=1, SecurityGroupIds=[net["group"]],
                        IamInstanceProfile={"Name": GPU}, UserData=script, MetadataOptions={"HttpTokens": "required"},
                        InstanceInitiatedShutdownBehavior="stop",
                        BlockDeviceMappings=[{"DeviceName": "/dev/sda1", "Ebs": {"VolumeSize": 60, "VolumeType": "gp3", "DeleteOnTermination": True}}],
                        TagSpecifications=[{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": GPU + "-build"}]}])["Instances"][0]["InstanceId"]
                except here.exceptions.ClientError as e:
                    if e.response["Error"]["Code"] not in ("InsufficientInstanceCapacity", "Unsupported"):
                        raise
        print("no free g5 server, trying again in a minute", flush=True)
        time.sleep(60)
    raise SystemExit("no free g5 server")


def allow_lambda(bucket, account):
    # start servers only from the harness's own image, group and role; the tag is set at launch
    doc = iam.get_role_policy(RoleName=NAME, PolicyName=NAME)["PolicyDocument"]
    keep = [s for s in doc["Statement"] if any(a.startswith("logs:") for a in s["Action"])]
    arn = f"arn:aws:ec2:*:{account}"
    doc["Statement"] = [*keep, *jobs(bucket),
        {"Effect": "Allow", "Action": "ec2:DescribeInstances", "Resource": "*"},
        {"Effect": "Allow", "Action": "ec2:RunInstances", "Resource": f"{arn}:instance/*",
         "Condition": {"StringEquals": {"ec2:InstanceType": list(TYPES), "aws:RequestTag/Name": GPU}}},
        {"Effect": "Allow", "Action": "ec2:RunInstances", "Resource": [
            "arn:aws:ec2:*::image/*", *(f"{arn}:{r}/*" for r in ("network-interface", "volume", "subnet", "security-group"))]},
        {"Effect": "Allow", "Action": "ec2:CreateTags", "Resource": f"{arn}:instance/*", "Condition": {"StringEquals": {"ec2:CreateAction": "RunInstances"}}},
        {"Effect": "Allow", "Action": "iam:PassRole", "Resource": f"arn:aws:iam::{account}:role/{GPU}"}]
    iam.put_role_policy(RoleName=NAME, PolicyName=NAME, PolicyDocument=json.dumps(doc))


if __name__ == "__main__":
    account = aws["sts"].get_caller_identity()["Account"]
    bucket = f"{NAME}-jobs-{account}"
    nets = [network(r) for r in REGIONS]
    home = ec2[REGIONS[0]]
    ensure_role(bucket)
    server = launch(nets[0], build_script(bucket))
    print("building on", server, flush=True)
    try:
        home.get_waiter("instance_running").wait(InstanceIds=[server])  # the next waiter fails on a server still starting
        home.get_waiter("instance_stopped").wait(InstanceIds=[server], WaiterConfig={"Delay": 15, "MaxAttempts": 220})
        log = s3.get_object(Bucket=bucket, Key="build.log")["Body"].read().decode()
        test = [l for l in log.splitlines() if l.startswith("SELFTEST ")]
        if not test:
            raise SystemExit("the photo code failed its test on the server:\n" + log[-3000:])
        print(test[0], flush=True)
        name = f"{GPU}-{int(time.time())}"
        nets[0]["image"] = home.create_image(InstanceId=server, Name=name)["ImageId"]
        home.get_waiter("image_available").wait(ImageIds=[nets[0]["image"]], WaiterConfig={"Delay": 15, "MaxAttempts": 160})
    finally:
        home.terminate_instances(InstanceIds=[server])
    for net in nets[1:]:
        net["image"] = ec2[net["region"]].copy_image(Name=name, SourceImageId=nets[0]["image"], SourceRegion=REGIONS[0])["ImageId"]
    for net in nets[1:]:
        ec2[net["region"]].get_waiter("image_available").wait(ImageIds=[net["image"]], WaiterConfig={"Delay": 15, "MaxAttempts": 240})
    # job files go after a day; the small spend records (under 1 KB) stay
    s3.put_bucket_lifecycle_configuration(Bucket=bucket, LifecycleConfiguration={"Rules": [
        {"ID": "one-day", "Status": "Enabled", "Filter": {"ObjectSizeGreaterThan": 1024}, "Expiration": {"Days": 1}}]})
    allow_lambda(bucket, account)
    update(NAME, code(), {"GPU": json.dumps(nets), "AWS_LIMIT_USD": str(AWS_LIMIT_USD)})
    for net in nets:  # images of earlier builds: each costs about $2 a month to keep
        for old in ec2[net["region"]].describe_images(Owners=["self"], Filters=[{"Name": "name", "Values": [GPU + "-*"]}])["Images"]:
            if old["ImageId"] != net["image"]:
                ec2[net["region"]].deregister_image(ImageId=old["ImageId"], DeleteAssociatedSnapshots=True)
    print("ready:", {n["region"]: n["image"] for n in nets})
