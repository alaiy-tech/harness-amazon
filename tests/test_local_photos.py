import pytest

from harness import remote, run


def test_local_photo_work_never_calls_modal(monkeypatch):
    monkeypatch.setenv("PHOTO_WORK", "local")
    monkeypatch.setattr(remote, "ask", lambda *a, **k: pytest.fail("called Modal"))
    with pytest.raises(RuntimeError, match="local"):
        remote.grouped("harness-ocr", "Reader", "read_many", [b"x"])
