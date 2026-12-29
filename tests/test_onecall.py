import json
from types import SimpleNamespace

import pytest
from PIL import Image

from harness import onecall


def photo(path, colour):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (300, 300), colour).save(path)
    return str(path)


def product(tmp_path, n=2):
    variants = [{"id": f"v{i}", "product_id": "p", "title": "Felt cat tunnel", "image": "u", "options": {"Color": f"c{i}"},
                 "weight_kg": 0.2, "asp": 500, "description": "<p>Soft&nbsp;felt</p>"} for i in range(n)]
    shared = photo(tmp_path / "shared.jpg", "grey")
    cleaned = {v["id"]: {"kept": [photo(tmp_path / v["id"] / "01.jpg", (i * 7, 255 - i * 7, 9)), shared], "dropped": [], "text": ["60 cm"]}
               for i, v in enumerate(variants)}
    return variants, cleaned


def reply(variants, **over):
    return {"product": {"decision": "list", "reason": None, "why": ""}, "variants": variants, "images": [{"photo": "B1", "caption": "In use"}],
            "drop_photos": [], "brand": "BLUETAILS", "title": "BLUETAILS Cat Tunnel | Felt | {color}", "bullets": ["Lead: fact"] * 5,
            "description": "x" * 950, "keywords": "kitten hideaway", "hsn": "63079090", "size_cm": [60, 25, 25], "size_source": "photo B1"} | over


def test_packet_shows_each_own_photo_once_and_the_shared_ones_apart(tmp_path):
    variants, cleaned = product(tmp_path)
    (packet,) = onecall.packets(variants, cleaned, folder=tmp_path / "review")
    assert [v["own_photo"] for v in packet["facts"]["variants"]] == ["A1", "A2"]
    assert set(packet["labels"]) == {"A1", "A2", "B1"} and len(packet["sheets"]) == 2
    assert packet["facts"]["description_text"] == "Soft felt" and packet["facts"]["photo_text"] == ["60 cm"]


def test_a_variant_whose_own_photo_the_cleaning_dropped_has_none(tmp_path):
    variants, cleaned = product(tmp_path)
    cleaned["v1"] = {"kept": cleaned["v1"]["kept"][1:], "dropped": [{"photo": "/w/v1/01.jpg", "why": "Chinese on the product"}], "text": []}
    (packet,) = onecall.packets(variants, cleaned, folder=tmp_path / "review")
    assert [v["own_photo"] for v in packet["facts"]["variants"]] == ["A1", None]
    result = onecall.checked(reply([{"v": 1, "decision": "list"}, {"v": 2, "decision": "list"}]), packet["facts"])
    assert [v["decision"] for v in result["variants"]] == ["list", "drop"]


def test_more_own_photos_than_two_sheets_hold_become_a_second_call(tmp_path):
    variants, cleaned = product(tmp_path, onecall.PER_SHEET * onecall.OWN_SHEETS + 1)
    first, second = onecall.packets(variants, cleaned, folder=tmp_path / "review")
    assert len(first["facts"]["variants"]) == 32 and len(first["sheets"]) == 3
    assert [v["own_photo"] for v in second["facts"]["variants"]] == ["A1"]


def test_a_dropped_product_or_a_variant_left_out_lists_nothing(tmp_path):
    variants, cleaned = product(tmp_path)
    (packet,) = onecall.packets(variants, cleaned, folder=tmp_path / "review")
    dropped = onecall.checked(reply([{"v": 1, "decision": "list"}], product={"decision": "drop", "reason": "logo", "why": "x"}), packet["facts"])
    assert dropped["product"]["reason"] == "other" and {v["decision"] for v in dropped["variants"]} == {"drop"}
    partial = onecall.checked(reply([{"v": 1, "decision": "list"}]), packet["facts"])
    assert [(v["id"], v["decision"]) for v in partial["variants"]] == [("v0", "list"), ("v1", "drop")]
    nothing = onecall.checked(reply([{"v": 1, "decision": "drop"}, {"v": 2, "decision": "drop"}]), packet["facts"])
    assert nothing["product"]["decision"] == "drop"


def test_ask_is_one_post_with_the_brief_and_sheets_and_logs_what_it_cost(tmp_path, monkeypatch):
    monkeypatch.setattr(onecall, "LOG", tmp_path / "calls.jsonl")
    variants, cleaned = product(tmp_path)
    (packet,) = onecall.packets(variants, cleaned, folder=tmp_path / "review")
    sent = []
    answer = {"choices": [{"message": {"content": "```json\n" + json.dumps(reply([{"v": 1, "decision": "list"}, {"v": 2, "decision": "drop"}])) + "\n```"}}],
              "usage": {"prompt_tokens": 5000, "completion_tokens": 700, "cost": 0.003}}
    post = lambda body: sent.append(body) or SimpleNamespace(status_code=200, json=lambda: answer)
    result, usage = onecall.ask(packet, post=post)
    assert len(sent) == 1 and sent[0]["model"] == onecall.MODEL
    parts = sent[0]["messages"][0]["content"]
    assert parts[0]["text"].startswith(onecall.BRIEF) and [p["type"] for p in parts[1:]] == ["image_url", "image_url"]
    assert [v["decision"] for v in result["variants"]] == ["list", "drop"] and usage["usd"] == 0.003
    assert onecall.spent() == 0.003
    monkeypatch.setenv("REVIEW_CAP_USD", "0.003")
    with pytest.raises(RuntimeError, match="cap"):
        onecall.ask(packet, post=post)


def test_text_problems_are_the_ones_the_listing_code_refuses():
    assert onecall.text_problems(reply([])) == []
    bad = reply([], title="Cat Tunnel!", bullets=["x"] * 4, description="short", hsn="6307", brand="Acme", keywords="猫")
    assert onecall.text_problems(bad) == ["title", "bullets", "description 5 characters", "hsn", "brand", "Chinese in the text"]


def test_template_builds_from_own_photos_and_chosen_images(tmp_path):
    variants, cleaned = product(tmp_path)
    (packet,) = onecall.packets(variants, cleaned, folder=tmp_path / "review")
    result = onecall.checked(reply([{"v": 1, "decision": "list", "color": "Grey"}, {"v": 2, "decision": "drop"}],
                                   images=[{"photo": "B1", "caption": "In use"}, {"photo": "D1", "caption": "never"}]), packet["facts"])
    made, values = onecall.template(result, packet, "PET_TOY", batch="03")
    assert list(values) == ["v0"] and values["v0"]["photo"] == packet["labels"]["A1"] and values["v0"]["color"] == "Grey"
    assert [i["kind"] for i in made["images"]] == ["inuse", "size"] and made["images"][0]["photo"] == packet["labels"]["B1"]
    assert made["draft"]["extra"] == {"color": ["{color}"]} and made["draft"]["batch"] == "03" and made["draft"]["product_type"] == "PET_TOY"
    estimated, _ = onecall.template(result | {"size_source": "estimate"}, packet, "PET_TOY")
    assert [i["kind"] for i in estimated["images"]] == ["inuse"] and "estimated" in estimated["photo_notes"]
