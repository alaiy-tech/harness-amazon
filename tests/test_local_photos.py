import threading
from types import SimpleNamespace

import pytest
from PIL import Image

from PIL import Image
from harness import chinese, remote, run


def test_local_photo_work_never_calls_modal(monkeypatch):
    monkeypatch.setenv("PHOTO_WORK", "local")
    monkeypatch.setattr(remote, "ask", lambda *a, **k: pytest.fail("called Modal"))
    with pytest.raises(RuntimeError, match="local"):
        remote.grouped("harness-ocr", "Reader", "read_many", [b"x"])


def _no_modal(monkeypatch):
    monkeypatch.setattr(remote, "ask", lambda *a, **k: pytest.fail("called Modal"))


def test_reading_here_leaves_the_other_work_on_modal(monkeypatch, tmp_path):
    from PIL import Image

    from harness import chinese, images
    _no_modal(monkeypatch)  # reading here is the default
    monkeypatch.setattr(chinese, "_local", lambda p: [["hi", 0.9, [[0, 0], [9, 0], [9, 9], [0, 9]]]])
    monkeypatch.setattr(chinese, "_raw", {})
    monkeypatch.setattr(images, "_masks", {})
    monkeypatch.setattr(images, "_remove", lambda im: __import__("numpy").full((*im.size[::-1], 4), 255, "uint8"))
    paths = []
    for n in range(3):
        Image.new("RGB", (40, 30), (n, 0, 0)).save(tmp_path / f"{n}.png")
        paths.append(tmp_path / f"{n}.png")
    chinese.prefetch(paths)
    images.prefetch_masks(paths)
    assert len(chinese._raw) == 3 and [m.shape for m in images._masks.values()] == [(30, 40)] * 3
    assert remote.choice("PHOTO_UPSCALE", "gpu", "resize") == "gpu" and not remote.local()


def test_upscaling_choices(monkeypatch, tmp_path):
    from PIL import Image

    from harness import photos
    sent = []
    monkeypatch.setattr(photos, "_remote_upscale", lambda jpgs: sent.append(len(jpgs)) or jpgs)

    def small():
        paths = [str(tmp_path / f"{n}.jpg") for n in range(3)]
        for p in paths:
            Image.new("RGB", (400, 200), "red").save(p)
        return paths

    photos.upscale(small())
    monkeypatch.setenv("PHOTO_UPSCALE", "main")
    paths = small()
    photos.upscale(paths, {paths[0]})
    assert sent == [3, 1] and [Image.open(p).size for p in paths] == [(400, 200), (1600, 800), (1600, 800)]
    for how in ("resize", "sharpen"):
        monkeypatch.setenv("PHOTO_UPSCALE", how)
        paths = small()
        photos.upscale(paths, {paths[0]})
        assert sent == [3, 1] and Image.open(paths[0]).size == (1600, 800)


def test_translation_choices(monkeypatch, tmp_path):
    from harness import translate
    monkeypatch.setattr(translate, "_done", {})
    monkeypatch.setattr(translate, "LOG", tmp_path / "logs" / "translate.jsonl")
    monkeypatch.setattr(translate, "remote", lambda xs: pytest.fail("called Modal"))
    asked = []

    def post(url, json, **k):
        asked.append(json["messages"][0]["content"])
        said = '{"0": "Thick edge", "1": 7}'  # one answer missing, one not text: both erased
        return type("R", (), {"raise_for_status": lambda s: None, "json": lambda s: {"choices": [{"message": {"content": said}}], "usage": {"cost": 0.0001}}})()

    monkeypatch.setattr(translate.httpx, "post", post)
    monkeypatch.setenv("PHOTO_TRANSLATE", "openrouter")
    assert translate.english(["厚边", "包邮", "现货"]) == {"厚边": "Thick edge", "包邮": "", "现货": ""}
    assert len(asked) == 1 and '"0": "厚边"' in asked[0] and "0.0001" in translate.LOG.read_text()
    monkeypatch.setenv("PHOTO_TRANSLATE", "erase")
    assert translate.english(["拉链款"]) == {"拉链款": ""} and len(asked) == 1


def test_products_prepared_side_by_side_share_one_job(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    jobs = []
    monkeypatch.setattr(remote, "_job", lambda app, cls, method, items: jobs.append(len(items)) or [i * 2 for i in items])
    monkeypatch.setattr(remote.time, "sleep", lambda s: threading.Event().wait(s))  # conftest turns sleep off
    monkeypatch.setenv("PHOTO_POOL_WAIT", "0.3")
    monkeypatch.setenv("PHOTO_GROUP", "64")
    with ThreadPoolExecutor(5) as pool:
        out = list(pool.map(lambda n: remote.grouped("harness-upscale", "Upscaler", "upscale_many", [n] * 6), range(5)))
    assert out == [[n * 2] * 6 for n in range(5)] and sum(jobs) == 30 and len(jobs) <= 2
    monkeypatch.setenv("PHOTO_POOL_WAIT", "0")
    monkeypatch.setenv("PHOTO_GROUP", "4")
    jobs.clear()
    assert remote.grouped("harness-upscale", "Upscaler", "upscale_many", list(range(10))) == [i * 2 for i in range(10)]
    assert sorted(jobs) == [2, 4, 4]


def test_a_failed_shared_job_fails_every_caller(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    monkeypatch.setattr(remote, "_job", lambda *a: 1 / 0)
    monkeypatch.setattr(remote.time, "sleep", lambda s: threading.Event().wait(s))
    monkeypatch.setenv("PHOTO_POOL_WAIT", "0.2")

    def one(n):
        with pytest.raises(ZeroDivisionError):
            remote.grouped("harness-ocr", "Reader", "read_many", [n])
        return True

    with ThreadPoolExecutor(3) as pool:
        assert all(pool.map(one, range(3)))


def test_a_photo_already_read_is_not_read_again_after_a_restart(monkeypatch, tmp_path):
    Image.new("RGB", (40, 30), "white").save(tmp_path / "a.png")
    calls = []
    out = SimpleNamespace(boxes=[[[0, 0], [9, 0], [9, 9], [0, 9]]], txts=("hi",), scores=(0.9,))
    monkeypatch.setattr(chinese, "_ocr", lambda: lambda p: calls.append(p) or out)
    first = chinese._local(tmp_path / "a.png")
    assert chinese._local(tmp_path / "a.png") == first and len(calls) == 1


def test_a_photo_is_read_once_even_after_a_restart(monkeypatch, tmp_path):
    from harness import chinese
    calls = []
    monkeypatch.setattr(chinese, "_read_here", lambda p: calls.append(p) or [["中文", 0.9, [[0, 0], [9, 0], [9, 9], [0, 9]]]])
    (tmp_path / "a.jpg").write_bytes(b"photo")
    first = chinese._local(tmp_path / "a.jpg")
    assert chinese._local(tmp_path / "a.jpg") == first and len(calls) == 1
    (tmp_path / "a.jpg").write_bytes(b"another photo")
    chinese._local(tmp_path / "a.jpg")
    assert len(calls) == 2


def test_a_pattern_misread_as_chinese_can_be_cleared(monkeypatch, tmp_path):
    p = tmp_path / "a.png"
    Image.new("RGB", (100, 100), "white").save(p)
    box = [[1, 1], [20, 1], [20, 5], [1, 5]]
    monkeypatch.setattr(chinese, "_read_here", lambda path: [["空品", .57, box], ["现货", .99, box]])
    chinese.not_text(p)
    assert [t["text"] for t in chinese.read(p, .5)] == ["现货"]
