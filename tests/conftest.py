import base64
import io
import os
import threading

import httpx
import pytest
from botocore.exceptions import ClientError

from harness import price


@pytest.fixture(autouse=True)
def no_settings(monkeypatch):
    # a machine's own .env must not change what the tests see
    for name in [n for n in os.environ if n.startswith("PHOTO_")] + ["HARNESS_ACCOUNT"]:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def readings(monkeypatch, tmp_path):
    from harness import chinese
    monkeypatch.setattr(chinese, "READ", tmp_path / "_read")


@pytest.fixture(autouse=True)
def fixed_rate(monkeypatch):
    monkeypatch.setattr(price, "usd_to_rmb", lambda: 7.2)  # no network in tests


@pytest.fixture(autouse=True)
def nayaglobal_files(monkeypatch, tmp_path):
    # the request log, the product cache and the shared pace file stay out of the real work folder
    from harness import nayaglobal
    for name in ("CALLS", "CACHE", "PACE"):
        monkeypatch.setattr(nayaglobal, name, tmp_path / "nayaglobal" / name.lower())
    monkeypatch.setattr(nayaglobal, "PER_MINUTE", 1e9)


@pytest.fixture(autouse=True)
def photo_readings(monkeypatch, tmp_path):
    from harness import chinese
    monkeypatch.setattr(chinese, "READ", tmp_path / "ocr")


@pytest.fixture(autouse=True)
def claude_login(monkeypatch, tmp_path):
    (tmp_path / ".claude.json").write_text('{"oauthAccount": {"displayName": "Asha", "emailAddress": "asha@example.com"}}')
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))


@pytest.fixture(autouse=True)
def open_run(monkeypatch, tmp_path):
    # tests run as a Nayaglobal -> Amazon.in run unless they change it
    from harness import run
    monkeypatch.setattr(run, "CURRENT", tmp_path / "current.json")
    monkeypatch.setattr(run, "photo_spend", lambda: {"spend_usd": 10.0, "aws_usd": 0.0, "ok": True})
    run.start("nayaglobal", "amazon_in_eshwar")


@pytest.fixture(autouse=True)
def cloud(monkeypatch, tmp_path):
    # the real bets Lambda over a fake S3 that, like the real one, refuses a write onto a copy it has since replaced
    for k, v in {"AWS_DEFAULT_REGION": "ap-south-1", "BUCKET": "b", "BETS_KEY": "secret", "BETS_URL": "https://bets"}.items():
        monkeypatch.setenv(k, v)
    from bets_lambda import handler
    from harness import claims, store
    monkeypatch.setattr(claims, "FILE", tmp_path / "laptop")
    s3 = FakeS3(handler)
    monkeypatch.setattr(handler, "s3", s3)
    monkeypatch.setattr(store.time, "sleep", lambda s: None)

    def post(body):
        out = handler.handler({"headers": {"x-bets-key": os.environ["BETS_KEY"]}, "body": base64.b64encode(body).decode()}, None)
        return httpx.Response(out["statusCode"], headers=out["headers"], content=base64.b64decode(out["body"]))

    monkeypatch.setattr(store, "_post", post)
    return s3


class FakeS3:
    def __init__(self, handler):
        self.zipped, self.unzip = handler.zipped, handler.unzip
        self.files, self.version, self.lock = {}, 0, threading.Lock()
        for name in handler.NAMES:
            self.fill(name, {})

    def fill(self, name, data):
        self.version += 1
        self.files[name + ".json.gz"] = (self.zipped(data), str(self.version))

    def data(self, name):
        return self.unzip(self.files[name + ".json.gz"][0])

    def fill_bets(self, items):
        self.fill("bets", {b["variant_id"]: b for b in items})

    def get_object(self, Bucket, Key):
        body, etag = self.files[Key]
        return {"Body": io.BytesIO(body), "ETag": etag}

    def head_object(self, Bucket, Key):
        return {"ContentLength": len(self.files[Key][0])}

    def generate_presigned_url(self, action, Params, ExpiresIn):
        return "https://s3/" + Params["Key"]

    def put_object(self, Bucket, Key, Body, IfMatch):
        with self.lock:
            if self.files[Key][1] != IfMatch:
                raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
            self.version += 1
            self.files[Key] = (Body, str(self.version))
