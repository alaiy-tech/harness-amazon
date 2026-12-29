import json

import pytest
from PIL import Image

from harness import onecall, review


def photo(path, colour):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (300, 300), colour).save(path)
    return str(path)


@pytest.fixture
def product(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "WORK", tmp_path)
    monkeypatch.setattr(onecall, "LOG", tmp_path / "calls.jsonl")
    monkeypatch.setattr(review.time, "sleep", lambda s: None)
    folder = tmp_path / "p1"
    a, b, c = (photo(folder / "clean" / f"{n}.jpg", col) for n, col in (("a", "red"), ("b", "blue"), ("c", "green")))
    variants = [{"id": "v1", "options": {"Color": "Red"}, "photos": [a, c], "dropped": [], "text": ["soft"]},
                {"id": "v2", "options": {"Color": "Blue"}, "photos": [b, c], "dropped": [], "text": []},
                {"id": "v3", "options": {"Color": "Pink"}, "photos": [c], "dropped": [{"photo": "x/01.jpg", "why": "Chinese on the product"}], "text": []}]
    (folder / "packet.json").write_text(json.dumps({"title": "bag", "variants": [{"id": v["id"], "kg": .1} for v in variants]}))
    (folder / "photos.json").write_text(json.dumps(variants))
    return folder, a, b, c


def reply(monkeypatch, answer, seen=None):
    def ask(packet, model=None, post=None, check=None):
        if seen is not None:
            seen.append(packet)
        return check(answer() if callable(answer) else answer, packet["facts"]), {"usd": .003, "prompt_tokens": 10, "completion_tokens": 5}
    monkeypatch.setattr(onecall, "ask", ask)


def test_spec_labels_become_paths_and_a_main_is_the_variants_own_photo(product, monkeypatch):
    folder, a, b, c = product
    seen = []
    reply(monkeypatch, {"write": {"template": {"images": [{"kind": "inuse", "photo": "B1"}], "draft": {}},
                                  "variants": {"v1": {"photo": "A1"}, "v2": {"photo": "A1"}, "v3": {"photo": "B1"}}}, "marks": []}, seen)
    got = review.spec("p1")
    assert got["template"]["images"][0]["photo"] == c
    assert got["variants"] == {"v1": {"photo": a}, "v2": {"photo": b}}
    assert "v3" in got["dropped"] and got["usd"] == .003
    assert "A1" in seen[0]["text"] and a not in seen[0]["text"] and len(seen[0]["sheets"]) == 2
    assert json.loads((folder / "review_cost.json").read_text())[0]["kind"] == "spec"


def test_marks_drop_doubt_and_leave_out_variants(product, monkeypatch):
    base = {"template": {"images": [], "draft": {}}, "variants": {"v1": {"photo": "A1"}, "v2": {"photo": "A2"}}}
    reply(monkeypatch, base | {"marks": [{"where": "A1", "what": "sewn patch", "kind": "brand", "variants": "all"}]})
    assert "brand" in review.spec("p1")["drop"]
    reply(monkeypatch, base | {"marks": [{"where": "A2", "what": "cartoon dog", "kind": "character", "variants": ["v2"]},
                                         {"where": "A1", "what": "plate", "kind": "unreadable", "variants": ["v1"]},
                                         {"where": "A1", "what": "Hello", "kind": "plain", "variants": "all"}]})
    got = review.spec("p1")
    assert list(got["variants"]) == ["v1"] and "character" in got["dropped"]["v2"] and "plate" in got["doubt"]
    reply(monkeypatch, {"marks": []})
    assert "doubt" in review.spec("p1") and "variants" not in review.spec("p1")


def test_a_failed_call_is_tried_again_but_the_cap_is_not(product, monkeypatch):
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ConnectionError("reset")
        return {"drop": "restricted kind", "marks": []}
    reply(monkeypatch, flaky)
    assert review.spec("p1")["drop"] == "restricted kind" and len(calls) == 3

    def capped():
        calls.append(1)
        raise RuntimeError("review spend cap: $50.00 of $50.00 used today")
    calls.clear()
    reply(monkeypatch, capped)
    with pytest.raises(RuntimeError):
        review.spec("p1")
    assert len(calls) == 1


def test_verdict_names_files_and_drops_what_was_not_answered(product, monkeypatch):
    folder, a, b, c = product
    main1, main2 = photo(folder / "v1" / "main.jpg", "red"), photo(folder / "v2" / "main.jpg", "blue")
    draft = lambda *p: {"title": "t", "bullets": ["b"], "description": "d", "photos": list(p)}
    (folder / "drafts.json").write_text(json.dumps({"v1": draft(main1, c), "v2": draft(main2, c), "v3": draft(c, a)}))
    seen = []
    reply(monkeypatch, {"ok": ["v1", "zz"], "redo": {"v2": "main is cut"}, "drop_images": {"*": ["T3"], "v1": ["main.jpg"]}, "doubt": "patch on T1"}, seen)
    got = review.verdict("p1")
    assert got["ok"] == ["v1"] and got["redo"] == {"v2": "main is cut"} and got["drop"] == {"v3": "not answered by the reviewer"}
    assert got["drop_images"] == {"*": ["c.jpg"], "v1": ["main.jpg"]} and got["doubt"] == "patch on T1" and got["usd"] == .003
    assert len(seen[0]["sheets"]) == 1 and '"T1": "main.jpg"' in seen[0]["text"]
