import io
import json
from datetime import UTC, datetime

import modal
import pytest
from botocore.exceptions import ClientError

from gpu_server import worker
from harness import photos, remote, run


@pytest.fixture
def gateway(monkeypatch):
    # the real handler and the real harness client, with Modal and S3 faked
    for k, v in {"AWS_REGION": "ap-south-1", "AWS_DEFAULT_REGION": "ap-south-1", "MODAL_KEY": "secret", "MODAL_URL": "https://modal", "BUCKET": "b", "LIMIT_USD": "30",
                 "AWS_LIMIT_USD": "30", "GPU": json.dumps([
                     {"region": r, "image": "ami-1", "group": "sg-1", "subnets": n, "types": {"g5.xlarge": 1.006}} for r, n in (("us-east-1", ["a"]), ("us-west-2", ["b", "c"]))])}.items():
        monkeypatch.setenv(k, v)
    from modal_lambda import handler
    files, seen = {}, []

    class S3:
        def generate_presigned_url(self, action, Params, ExpiresIn):
            return "https://s3/" + Params["Key"]

        class exceptions:
            NoSuchKey = KeyError

        def get_object(self, Bucket, Key):
            return {"Body": io.BytesIO(files[Key])}

        def head_object(self, Bucket, Key):
            if Key not in files:
                raise ClientError({"Error": {"Code": "404"}}, "HeadObject")
            return {"ContentLength": 1}

        def list_objects_v2(self, Bucket, Prefix, StartAfter=""):
            return {"Contents": [{"Key": k, "LastModified": datetime.now(UTC)} for k in sorted(files) if k.startswith(Prefix) and k > StartAfter]}

        def delete_object(self, Bucket, Key):
            files.pop(Key, None)

        def put_object(self, Bucket, Key, Body):
            files[Key] = Body

    class Cls:
        @classmethod
        def with_options(cls, scaledown_window):
            seen.append(("scaledown", scaledown_window))
            return cls

        def __getattr__(self, method):
            def call(items):
                seen.append((method, len(items)))
                return [((2, 3), b"mask of " + i) if method == "mask_many" else i + b"!" for i in items]
            return type("M", (), {"remote": staticmethod(call)})

    def answer(request):
        key = request.url.path.lstrip("/")
        if request.url.host == "s3":
            if request.method == "PUT":
                files[key] = request.read()
            return remote.httpx.Response(200, content=files[key])
        out = handler.handler({"headers": dict(request.headers), "body": request.read().decode()}, None)
        return remote.httpx.Response(out["statusCode"], text=out["body"])

    monkeypatch.setattr(handler, "s3", S3())
    real = handler.spend
    monkeypatch.setattr(handler, "spend", lambda: 10.0)
    monkeypatch.setattr(modal.Cls, "from_name", lambda app, cls: Cls)
    monkeypatch.setattr(remote, "_client", lambda: remote.httpx.Client(transport=remote.httpx.MockTransport(answer)))
    return type("G", (), {"handler": handler, "seen": seen, "files": files, "real_spend": staticmethod(real)})


def test_photos_come_back_in_order_in_groups_of_8(gateway):
    jpgs = [bytes([0xFF, n]) for n in range(20)]
    assert remote.grouped("harness-upscale", "Upscaler", "upscale_many", jpgs) == [j + b"!" for j in jpgs]
    assert sorted(n for _, n in gateway.seen) == [4, 8, 8]


def test_a_batch_can_keep_its_containers_warm_longer(gateway, monkeypatch):
    monkeypatch.setenv("PHOTO_SCALEDOWN", "9999")
    remote.grouped("harness-upscale", "Upscaler", "upscale_many", [b"a"])
    assert gateway.seen == [("scaledown", 300), ("upscale_many", 1)]


def test_modals_bill_is_asked_once_a_minute_and_kept_while_it_refuses(gateway, monkeypatch):
    asked, now = [], [1e9]
    monkeypatch.setattr(gateway.handler.time, "time", lambda: now[0])
    monkeypatch.setattr(gateway.handler, "modal_bill", lambda: asked.append(1) or 12.5)
    assert [gateway.real_spend(), gateway.real_spend()] == [12.5, 12.5] and len(asked) == 1

    def refuse():
        raise modal.exception.ResourceExhaustedError("too many")
    monkeypatch.setattr(gateway.handler, "modal_bill", refuse)
    now[0] += 600
    assert gateway.real_spend() == 12.5
    now[0] += 3600
    monkeypatch.setattr(gateway.handler.time, "sleep", lambda s: None)
    with pytest.raises(modal.exception.ResourceExhaustedError):
        gateway.real_spend()
    monkeypatch.setattr(gateway.handler.time, "sleep", lambda s: gateway.files.update({"modal_bill.json": json.dumps({"at": now[0], "usd": 14}).encode()}))
    assert gateway.real_spend() == 14


def test_masks_keep_shape_and_bits(gateway):
    assert remote.grouped("harness-ocr", "Masker", "mask_many", [b"\x00a"]) == [[[2, 3], b"mask of \x00a"]]


@pytest.fixture
def aws(gateway, monkeypatch):
    # Modal is at its limit; the first region is full, the second has a free server, and that server does one job per wait
    monkeypatch.setattr(gateway.handler, "spend", lambda: 30.0)
    tried = []

    class EC2:
        up = False

        def describe_instances(self, Filters):
            return {"Reservations": [1] if self.up else []}

        def run_instances(self, **k):
            tried.append(k["SubnetId"])
            if k["SubnetId"] != "b":
                raise ClientError({"Error": {"Code": "InsufficientInstanceCapacity"}}, "RunInstances")
            EC2.up = True

    monkeypatch.setattr(gateway.handler, "ec2", lambda region: EC2())
    monkeypatch.setattr(worker, "run", lambda app, cls, method, items: [i + b"?" for i in items])
    monkeypatch.setattr(gateway.handler.time, "sleep", lambda s: EC2.up and worker.step(gateway.handler.s3, "b", "gpu"))
    gateway.tried = tried
    return gateway


def test_past_modals_limit_the_aws_server_starts_and_does_the_job(aws):
    assert remote.grouped("harness-upscale", "Upscaler", "upscale_many", [b"x", b"y"]) == [b"x?", b"y?"]
    assert aws.tried == ["a", "b"] and not aws.seen
    assert not [k for k in aws.files if k.startswith("queue/")]


def test_a_job_can_ask_for_the_aws_server_below_modals_limit(aws, monkeypatch):
    monkeypatch.setattr(aws.handler, "spend", lambda: 10.0)
    new = remote.ask("new_job")
    aws.files[new["job"] + ".in"] = remote.pack([b"x"])
    assert remote.ask("run_job", job=new["job"], app="harness-upscale", cls="Upscaler", method="upscale_many", on="aws")["get"]
    assert not aws.seen


def test_a_job_that_breaks_on_the_aws_server_says_why(aws, monkeypatch):
    monkeypatch.setattr(worker, "run", lambda *a: 1 / 0)
    with pytest.raises(RuntimeError, match="division by zero"):
        remote.grouped("harness-upscale", "Upscaler", "upscale_many", [b"x"])


def test_no_free_server_gives_up_and_leaves_no_job_behind(aws, monkeypatch):
    monkeypatch.setattr(aws.handler, "WAIT", 0)
    with pytest.raises(RuntimeError, match="503"):
        remote.grouped("harness-upscale", "Upscaler", "upscale_many", [b"x"])
    assert not [k for k in aws.files if k.startswith("queue/")]


def test_each_lane_only_takes_its_own_jobs(aws):
    aws.files["queue/j"], aws.files["j.in"] = json.dumps(["harness-ocr", "Reader", "read_many"]).encode(), b"[]"
    assert not worker.step(aws.handler.s3, "b", "gpu") and worker.step(aws.handler.s3, "b", "cpu")


def test_the_server_stays_on_for_a_job_under_way_but_not_for_a_stuck_one():
    assert worker.idle(601, set()) and not worker.idle(601, {"gpu"}) and worker.idle(1201, {"gpu"})


def test_preload_reads_every_part_of_every_file(tmp_path, monkeypatch):
    monkeypatch.setattr(worker, "CHUNK", 4)
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "a").write_bytes(b"x" * 10)
    (tmp_path / "b").write_bytes(b"y" * 3)
    assert worker.preload([tmp_path / "in", tmp_path / "b", tmp_path / "missing"]) == 13


def test_the_server_writes_its_cost_and_the_month_adds_up(aws):
    now = datetime.now(UTC)
    worker.bill(aws.handler.s3, "b", "i-1", 1.5, now)
    worker.bill(aws.handler.s3, "b", "i-1", 2.0, now)
    worker.bill(aws.handler.s3, "b", "i-2", 1.0, now)
    aws.files["spend/2020-01-01.json"] = b'{"i-0": 9}'
    assert aws.handler.aws_spend() == worker.month_spend(aws.handler.s3, "b", now) == 3.0
    assert remote.ask("spend") == {"spend_usd": 30.0, "limit_usd": 30.0, "aws_usd": 3.0, "aws_limit_usd": 30.0, "ok": True}


def test_over_both_limits_nothing_runs_and_nothing_falls_back(gateway, monkeypatch, tmp_path):
    monkeypatch.setattr(gateway.handler, "spend", lambda: 30.0)
    gateway.files["spend/" + datetime.now(UTC).date().isoformat() + ".json"] = b'{"i-1": 30}'
    from PIL import Image
    p = tmp_path / "a.jpg"
    Image.new("RGB", (100, 100)).save(p)
    before = p.read_bytes()
    monkeypatch.setattr(photos, "_remote_upscale", lambda jpgs: remote.grouped("harness-upscale", "Upscaler", "upscale_many", jpgs))
    with pytest.raises(remote.OverLimit):
        photos.upscale([str(p)])
    assert not gateway.seen and p.read_bytes() == before


def test_wrong_key_and_other_methods_are_refused(gateway, monkeypatch):
    with pytest.raises(RuntimeError, match="400"):
        remote.ask("run_job", job="0" * 32, app="other-app", cls="X", method="delete")
    monkeypatch.setenv("MODAL_KEY", "secret")
    bad = gateway.handler.handler({"headers": {"x-modal-key": "wrong"}, "body": json.dumps({"action": "new_job"})}, None)
    assert bad["statusCode"] == 403 and not gateway.seen


def test_links_use_the_regions_own_address(monkeypatch):
    for k, v in {"AWS_REGION": "ap-south-1", "AWS_DEFAULT_REGION": "ap-south-1", "BUCKET": "b", "AWS_ACCESS_KEY_ID": "x",
                 "AWS_SECRET_ACCESS_KEY": "x"}.items():
        monkeypatch.setenv(k, v)
    from modal_lambda import handler
    assert "s3.ap-south-1.amazonaws.com" in handler.link("put_object", "a.in")
