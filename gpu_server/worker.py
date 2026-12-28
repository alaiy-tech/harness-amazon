# Runs on the AWS photo server: takes jobs queued by modal_lambda/handler.py from S3 and runs them with the same code as
# Modal (modal_apps/). Turns the server off after IDLE seconds without work, or at the monthly limit.
import importlib
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

from harness.wire import pack, unpack

IDLE = 600
STALE = timedelta(minutes=15)  # the Lambda that queued it has given up
MODULES = {"harness-ocr": "ocr", "harness-upscale": "upscale", "harness-translate": "translate"}
LANES = {"cpu": ["harness-ocr"], "gpu": ["harness-upscale", "harness-translate"]}  # side by side, one job each
MODELS = ["/x4.pth", "/root/.u2net", "/opt/venv", "/model"]
CHUNK = 4 << 20
loaded = {}


def preload(paths=MODELS):
    # a new server's disk fetches each part from S3 when first read, about 6 MB/s one after another: read many parts at once
    files = [f for p in map(Path, paths) for f in ([p] if p.is_file() else sorted(p.rglob("*"))) if f.is_file()]

    def read(part):
        with open(part[0], "rb") as f:
            f.seek(part[1])
            return len(f.read(CHUNK))

    start = time.time()
    with ThreadPoolExecutor(64) as pool:
        size = sum(pool.map(read, [(f, at) for f in files for at in range(0, f.stat().st_size, CHUNK)]))
    print(f"preloaded {size / 1e9:.1f} GB in {time.time() - start:.0f} s", flush=True)
    return size


def idle(quiet, busy):
    return quiet > (2 * IDLE if busy else IDLE)  # a job under way gets longer, but a stuck one can't keep the server on


def run(app, cls, method, items):
    if cls not in loaded:
        loaded[cls] = getattr(importlib.import_module(f"modal_apps.{MODULES[app]}"), cls)()
    return getattr(loaded[cls], method).local(items)


def step(s3, bucket, lane):
    queued = s3.list_objects_v2(Bucket=bucket, Prefix="queue/").get("Contents", [])
    for q in sorted(queued, key=lambda q: q["LastModified"]):
        job = q["Key"].removeprefix("queue/")
        if datetime.now(UTC) - q["LastModified"] > STALE:
            s3.delete_object(Bucket=bucket, Key=q["Key"])
            continue
        try:
            target = json.loads(s3.get_object(Bucket=bucket, Key=q["Key"])["Body"].read())
        except s3.exceptions.NoSuchKey:
            continue
        if target[0] not in LANES[lane]:
            continue
        try:
            items = unpack(s3.get_object(Bucket=bucket, Key=job + ".in")["Body"].read())
            s3.put_object(Bucket=bucket, Key=job + ".out", Body=pack(run(*target, items)))
        except Exception as e:
            print("job failed", job, target, repr(e), flush=True)
            s3.put_object(Bucket=bucket, Key=job + ".err", Body=repr(e)[:500].encode())
        s3.delete_object(Bucket=bucket, Key=q["Key"])
        return True
    return False


def bill(s3, bucket, server, usd, now):
    # one small file per day, {server: usd so far that day}; each server only ever raises its own figure
    key = f"spend/{now.date().isoformat()}.json"
    try:
        day = json.loads(s3.get_object(Bucket=bucket, Key=key)["Body"].read())
    except s3.exceptions.NoSuchKey:
        day = {}
    s3.put_object(Bucket=bucket, Key=key, Body=json.dumps(day | {server: round(usd, 4)}).encode())


def month_spend(s3, bucket, now):
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket=bucket, Prefix=f"spend/{now:%Y-%m}").get("Contents", [])]
    return sum(sum(json.loads(s3.get_object(Bucket=bucket, Key=k)["Body"].read()).values()) for k in keys)


def main():
    import boto3
    bucket, server = os.environ["BUCKET"], os.environ["SERVER"]
    price, limit = float(os.environ["USD_PER_HOUR"]), float(os.environ["LIMIT_USD"])
    s3 = boto3.client("s3", region_name=os.environ["AWS_REGION"])
    last, busy = [time.time()], set()

    def lane(name):
        while True:
            busy.add(name)
            worked = step(s3, bucket, name)
            busy.discard(name)
            if worked:
                last[0] = time.time()
            else:
                time.sleep(2)

    threads = [threading.Thread(target=lane, args=(n,), daemon=True) for n in LANES]
    for t in threads:
        t.start()
    threading.Thread(target=preload, daemon=True).start()
    usd, day, since = 0.0, datetime.now(UTC).date(), time.time() - float(open("/proc/uptime").read().split()[0])
    while all(t.is_alive() for t in threads):
        now = datetime.now(UTC)
        if now.date() != day:
            usd, day = 0.0, now.date()
        usd, since = usd + (time.time() - since) / 3600 * price, time.time()
        bill(s3, bucket, server, usd, now)
        if idle(time.time() - last[0], busy) or month_spend(s3, bucket, now) >= limit:
            break
        time.sleep(30)


def selftest():
    # run once while the server image is built, so a broken image is never used
    import io

    from PIL import Image, ImageDraw
    im = Image.new("RGB", (400, 400), "white")
    ImageDraw.Draw(im).rectangle([120, 120, 280, 280], fill="red")
    ImageDraw.Draw(im).text((20, 20), "HELLO 25 cm", fill="black", font_size=40)
    out = io.BytesIO()
    im.save(out, "JPEG")
    jpg = out.getvalue()
    return {"text": [t[0] for t in run("harness-ocr", "Reader", "read_many", [jpg])[0]],
            "mask": list(run("harness-ocr", "Masker", "mask_many", [jpg])[0][0]),
            "upscaled": Image.open(io.BytesIO(run("harness-upscale", "Upscaler", "upscale_many", [jpg])[0])).size,
            "english": run("harness-translate", "Translator", "translate", ["不锈钢"])}


if __name__ == "__main__":
    if "selftest" in sys.argv:
        print("SELFTEST " + json.dumps(selftest()))
    else:
        try:
            main()
        finally:
            subprocess.run(["shutdown", "-h", "now"])
