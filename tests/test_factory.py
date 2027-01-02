import json
import os
import sys
import types

import pytest
from PIL import Image

sys.path.insert(0, "scripts")
import factory
from factory import steps

SPEC = {"template": {"images": [], "draft": {"title": "BlueSailor Box", "bullets": ["a"] * 5, "description": "d" * 1000, "keywords": "k",
                                               "hsn": "1", "product_type": "STORAGE_BOX", "brand": "BlueSailor"}}}


@pytest.fixture
def world(tmp_path, monkeypatch, cloud):
    w = types.SimpleNamespace(sent=[], problems={}, listings={}, feed={})
    for name in ("WORK", "META", "QUEUE", "CONFIG", "LEDGERS", "NEEDED"):
        monkeypatch.setattr(factory, name, tmp_path / name.lower())
    monkeypatch.setattr(factory, "HOLD_SENDS", tmp_path / "hold_sends")
    factory.LEDGERS.mkdir()
    factory.CONFIG.write_text(json.dumps({"29": {"terms": ["box"], "wide": ["basket"]}}))
    photo = tmp_path / "p.jpg"
    Image.new("RGB", (40, 40), "red").save(photo)
    w.photo = str(photo)
    monkeypatch.setattr(factory.nayaglobal, "search", lambda term, page, platform: (
        [{"id": f"{term}{n}", "title": term, "variant_count": n + 1} for n in (1, 2)] if page == 1 else [], False))

    def source(path):
        c = json.loads(path.read_text())
        for pid in c["ids"]:
            if pid != "box1":  # nothing viable in that one
                factory.write(factory.WORK / pid / "packet.json", {"variants": [{"id": pid + "a"}, {"id": pid + "b"}], "sheets": {}})

    def photos(pid):
        factory.write(factory.WORK / pid / "photos.json", [{"id": pid + x, "photos": [w.photo] * 3, "sheet": w.photo} for x in "ab"])

    def build(pid, spec):
        s = json.loads(spec.read_text())
        drafts = {vid: s["template"]["draft"] | {"photos": ["main.jpg", "inuse1.jpg", "size.jpg", "box.jpg"], "extra": {"color": vid}} for vid in s["variants"]}
        factory.write(factory.WORK / pid / "drafts.json", drafts)
        return drafts, {}

    def list_feed(drafts, run_name=None):
        w.sent.append(sorted(drafts))
        return {"results": {vid: w.feed.get(vid, {"state": "live", "errors": []}) for vid in drafts}, "codes": {}}
    monkeypatch.setattr(steps, "source", source)
    monkeypatch.setattr(steps, "photos", photos)
    monkeypatch.setattr(steps, "build", build)
    monkeypatch.setattr(steps, "check", lambda pid, previewed=(): dict(w.problems))
    monkeypatch.setattr(factory.server, "list_feed", list_feed)
    monkeypatch.setattr(factory, "product_types", lambda batch, term, title="": {"STORAGE_BOX": {}})
    monkeypatch.setattr(factory.amazon, "real_type", lambda t: t)
    monkeypatch.setattr(factory.amazon, "listing", lambda vid: w.listings.get(vid, {"summaries": [{"asin": "B0" + vid, "productType": "STORAGE_BOX", "status": ["DISCOVERABLE", "BUYABLE"]}]}))
    monkeypatch.setattr(factory.bets, "load", lambda: [])
    monkeypatch.setattr(factory.bets, "save", lambda changes: None)
    w.kg = {}
    monkeypatch.setattr(factory.server, "_variant", lambda vid: {"kg": w.kg.get(vid, .2), "price": {"amount": 1}})
    w.families = []
    monkeypatch.setattr(factory.server, "make_family", lambda ids, parent, title: w.families.append((sorted(ids), parent, title)) or {"parent_sku": "P1"})
    monkeypatch.setattr(factory, "tidy", lambda s: None)
    return w


def review(pid, kind, answer):
    factory.write(factory.WORK / pid / f"{kind}.json", answer)


def spec(pid, w, **more):
    return SPEC | {"variants": {pid + x: {"photo": w.photo} for x in "ab"}} | more


def to_ready(pid, w):
    factory.advance(pid, "claude")
    review(pid, "spec", spec(pid, w))
    factory.advance(pid, "claude")
    review(pid, "verdict", {"ok": [pid + "a", pid + "b"]})
    factory.advance(pid, "claude")
    assert factory.state(pid)["stage"] == "ready"


def lines(capsys):
    return [json.loads(l) for l in capsys.readouterr().out.splitlines() if l.startswith("{")]


def test_a_product_goes_from_search_to_live(world, capsys):
    assert factory.source("29")
    assert factory.state("box2")["stage"] == "sourced" and factory.meta("29")["skip"] == ["box1"]
    factory.advance("box2", "claude")
    assert factory.state("box2")["stage"] == "photographed"
    factory.queue(n=5)
    task = lines(capsys)[-1]
    assert task["kind"] == "spec" and task["model"] == "haiku" and task["products"] == ["box2"] and "spec-box2.json" in task["prompt"]
    factory.queue(n=5)
    assert not lines(capsys)  # handed out once
    review("box2", "spec", spec("box2", world))
    factory.advance("box2", "claude")
    assert factory.state("box2")["stage"] == "checked" and factory.read(factory.WORK / "box2/drafts.json")["box2a"]["batch"] == "29"
    review("box2", "verdict", {"ok": ["box2a", "box2b"], "drop_images": {"*": ["inuse1.jpg"]}})
    factory.advance("box2", "claude")
    assert factory.send("29", force=True) == 2 and world.sent == [["box2a", "box2b"]]
    assert "inuse1.jpg" not in factory.read(factory.WORK / "box2/drafts.json")["box2a"]["photos"]
    assert factory.send("29", force=True) == 0  # never twice
    s = factory.state("box2")
    factory.save(s | {"sent_at": 1})
    factory.readback("29")
    assert factory.state("box2")["stage"] == "done"
    factory.status(["29"])
    row = lines(capsys)[-1]
    assert (row["live"], row["sent"], row["products"], row["stopped"]) == (2, 2, 1, None)


def test_a_killed_send_is_not_sent_again(world, monkeypatch):
    factory.source("29")
    to_ready("box2", world)
    s = factory.state("box2")
    factory.save(s | {"stage": "sending"})
    monkeypatch.setattr(factory.bets, "load", lambda: [{"variant_id": "box2a", "state": "live", "sku": "box2a"}])
    factory.send("29", force=True)
    assert world.sent == [["box2b"]] and factory.state("box2")["stage"] == "sent"


def test_terms_widen_when_supply_runs_out(world):
    while factory.source("29"):
        pass
    m = factory.meta("29")
    assert set(m["terms"]) == {"box", "basket"} and m["supply"].startswith("exhausted") and factory.state("basket2")


def test_a_doubtful_spec_waits_for_claude(world, monkeypatch, capsys):
    fake = types.SimpleNamespace(spec=lambda pid: spec(pid, world, doubt="is that a logo?", usd=0.01), verdict=lambda pid: {"ok": [pid + "a"], "usd": 0.002})
    monkeypatch.setitem(sys.modules, "harness.review", fake)
    import harness
    monkeypatch.setattr(harness, "review", fake, raising=False)
    factory.source("29")
    factory.advance("box2", "openrouter")
    assert factory.state("box2")["stage"] == "photographed" and not (factory.WORK / "box2/spec.json").exists()
    factory.queue(n=5)
    task = lines(capsys)[-1]
    ticket = factory.read(factory.QUEUE / "spec-box2.json")
    assert task["model"] == "sonnet" and ticket["doubt"] == "is that a logo?" and ticket["draft"].endswith("spec.draft.json")
    review("box2", "spec", spec("box2", world))  # Claude settles it; the verdict is the cheap model's again
    factory.advance("box2", "openrouter")
    s = factory.state("box2")
    assert s["stage"] == "ready" and s["variants"]["box2b"]["s"] == "dropped" and s["usd"] == 0.012


def test_both_reviewers_openrouter_takes_over_when_nobody_asks(world, monkeypatch):
    fake = types.SimpleNamespace(spec=lambda pid: spec(pid, world), verdict=lambda pid: {"ok": [pid + "a", pid + "b"]})
    monkeypatch.setitem(sys.modules, "harness.review", fake)
    import harness
    monkeypatch.setattr(harness, "review", fake, raising=False)
    factory.source("29")
    monkeypatch.setattr(factory, "ASKED", factory.time.time())  # a supervisor is taking tasks: wait for Claude
    factory.advance("box2", "both")
    assert factory.state("box2")["stage"] == "photographed" and (factory.QUEUE / "spec-box2.json").exists()
    monkeypatch.setattr(factory, "ASKED", 0)
    monkeypatch.setattr(factory, "NOBODY", -1)
    factory.advance("box2", "both")
    assert factory.state("box2")["stage"] == "ready" and not list(factory.QUEUE.glob("*-box2.json"))


def test_queue_hands_out_no_more_than_the_day_allows(world, monkeypatch, capsys):
    factory.CONFIG.write_text(json.dumps({"29": {"terms": ["box"]}, "claude": {"day": 1, "night": 1}}))
    monkeypatch.setattr(factory.nayaglobal, "search", lambda term, page, platform: ([{"id": f"p{n}", "title": "x"} for n in (2, 3)] if page == 1 else [], False))
    factory.source("29")
    factory.advance("p2", "claude")
    factory.advance("p3", "claude")
    factory.queue()
    factory.queue()
    assert [x["products"] for x in lines(capsys)] == [["p2", "p3"]]  # one subagent, several products


def test_translated_photos_only_while_under_three_images(world):
    factory.source("29")
    factory.advance("box2", "claude")
    other = world.photo.replace("p.jpg", "t.jpg")
    open(other, "w").write("x")
    photos = factory.read(factory.WORK / "box2/photos.json")
    factory.write(factory.WORK / "box2/photos.json", [v | {"photos": [world.photo, other], "translated": [other]} for v in photos] )
    images = [{"kind": "inuse", "photo": other, "caption": "c"}, {"kind": "size", "photo": "{photo}", "dims": [1, 2, 3], "width_cm": 3},
              {"kind": "box", "items": [{"photo": "{built_main}", "count": 1, "name": "Box"}]}]
    review("box2", "spec", spec("box2", world) | {"template": SPEC["template"] | {"images": images}})
    factory.advance("box2", "claude")
    assert [i["kind"] for i in factory.read(factory.WORK / "box2/spec.json")["template"]["images"]] == ["size", "box"]


@pytest.mark.parametrize("problem, stage", [("description 400 characters", "checked"), ("8541 no match", "dropped")])
def test_gate_problems_go_back_to_the_reviewer_then_drop(world, problem, stage):
    factory.source("29")
    world.problems = {"box2a": [problem]}
    for n in (1, 2):
        factory.advance("box2", "claude")
        review("box2", "spec", spec("box2", world))
        factory.advance("box2", "claude")
        fix = factory.read(factory.WORK / "box2/fix.json")
        assert factory.state("box2")["stage"] == "photographed" and fix["problems"] == world.problems and fix["previous_spec"].endswith(f"spec.{n}.json")
    review("box2", "spec", spec("box2", world))
    factory.advance("box2", "claude")
    s = factory.state("box2")  # our gate's complaint costs only the variant it is about; Amazon's preview stands for them all
    assert s["stage"] == stage and (stage == "dropped" or (s["variants"]["box2a"]["s"], s["variants"]["box2b"]["s"]) == ("dropped", "ok"))


def test_amazon_codes_go_in_the_ledger_once_and_a_returning_one_stops(world):
    factory.source("29")
    to_ready("box2", world)
    world.feed = {"box2a": {"state": "failed", "errors": [{"code": "8541", "message": "no match"}]}, "box2b": {"state": "failed", "errors": [{"code": "8541", "message": "no match"}]}}
    factory.send("29", force=True)
    ledger = (factory.LEDGERS / "amazon-errors-29.md").read_text()
    assert ledger.count("| 8541 |") == 1 and "| 2 |" in ledger and not factory.meta("29")["stopped"]
    s = factory.state("box2")
    assert s["stage"] == "photographed" and factory.read(factory.WORK / "box2/fix.json")["problems"]["box2a"] == ["8541 no match"]
    factory.edit_meta("29", lambda m: m["codes"]["8541 STORAGE_BOX"].update(at=1))  # the fix was in the hints long before this spec
    to_ready("box2", world)
    factory.send("29", force=True)
    assert "8541" in factory.meta("29")["stopped"]


def test_held_products_get_no_more_and_three_stop_the_batch(world, monkeypatch):
    monkeypatch.setattr(factory.nayaglobal, "search", lambda term, page, platform: ([{"id": f"p{n}", "title": "x"} for n in range(2, 6)] if page == 1 else [], False))
    factory.source("29")
    for pid in ("p2", "p3", "p4", "p5"):
        to_ready(pid, world)
    s = factory.state("p5")
    factory.save(s | {"stage": "checked"})  # still with the reviewer
    factory.send("29", force=True)
    world.listings = {"p2a": {"summaries": [{"asin": "B1", "productType": "STORAGE_BOX"}], "issues": [{"code": "100521", "severity": "ERROR", "message": "under review"}]}}
    for pid in ("p2", "p3", "p4"):
        factory.save(factory.state(pid) | {"sent_at": 1})
    factory.readback("29")
    s = factory.state("p2")
    assert s["stage"] == "held" and s["variants"]["p2a"]["s"] == "held" and s["variants"]["p2b"]["s"] == "live"
    assert factory.state("p3")["stage"] == "done" and not factory.meta("29")["stopped"]
    factory.save(factory.state("p5") | {"stage": "ready"})
    assert factory.send("29", force=True) == 0  # same search term as the held product: waits
    assert not factory.source("29") and "holds" in factory.meta("29")["supply"]
    # the hold is over but nobody can buy it yet: it is read again, not left marked "held"
    hold, world.listings = world.listings, {"p2a": {"summaries": [{"asin": "B1", "productType": "STORAGE_BOX", "status": ["DISCOVERABLE"]}]}}
    factory.save(factory.state("p2") | {"read_at": 0})
    factory.readback("29")
    s = factory.state("p2")
    assert s["variants"]["p2a"]["s"] == "sent" and s["stage"] != "done"
    world.listings = hold
    factory.save(s | {"stage": "held"} | {"variants": s["variants"] | {"p2a": s["variants"]["p2a"] | {"s": "held"}}})
    world.listings |= {v: world.listings["p2a"] for v in ("p3a", "p4a")}
    for pid in ("p3", "p4"):
        factory.save(factory.state(pid) | {"stage": "sent", "read_at": 0, "variants": {pid + "a": {"s": "sent"}, pid + "b": {"s": "live"}}})
    factory.readback("29")
    assert "3 products held" in factory.meta("29")["stopped"]
    assert (factory.LEDGERS / "amazon-errors-29.md").read_text().count("| 100521 |") == 1


def test_a_hold_that_ended_in_a_removal_frees_its_term(world):
    factory.source("29")
    s = factory.state("box2")
    ids = list(s["variants"])
    factory.save(s | {"stage": "held", "sent_at": 1, "read_at": 0, "variants": {ids[0]: {"s": "held"}, ids[1]: {"s": "sent", "at": factory.time.time()}}})
    world.listings = {ids[0]: {"summaries": [{"asin": "B1", "productType": "STORAGE_BOX"}], "issues": [{"code": "18146", "severity": "ERROR", "message": "Trademark misuse"}]},
                      ids[1]: {"summaries": [{"asin": "B2", "productType": "STORAGE_BOX", "status": ["DISCOVERABLE"]}], "issues": []}}
    factory.readback("29")
    s = factory.state("box2")
    assert s["stage"] == "sent" and s["variants"][ids[0]]["s"] == "failed" and s["variants"][ids[1]]["s"] == "sent"
    assert not factory.held_terms("29")


def test_a_title_a_few_characters_over_is_cut_at_a_word():
    title = "BlueSailor Gold Line Flower Canvas Painting | Modern Flower Wall Art Print for Living Room | Unframed Canvas Core | 70 x 100 cm | Black and Gold and Teal and Blue"
    assert 150 < len(title) <= 165
    cut = factory.shorter(title)
    assert len(cut) <= 150 and "70 x 100 cm" in cut and " for |" not in cut
    assert factory.shorter("Short | title") == "Short | title"


def test_a_redo_keeps_what_passed(world):
    factory.source("29")
    factory.advance("box2", "claude")
    review("box2", "spec", spec("box2", world))
    factory.advance("box2", "claude")
    review("box2", "verdict", {"ok": ["box2a"], "redo": {"box2b": "use pad for the main"}})
    factory.advance("box2", "claude")
    s = factory.state("box2")
    fix = factory.read(factory.WORK / "box2/fix.json")
    assert s["stage"] == "photographed" and s["variants"]["box2a"]["s"] == "passed" and fix["only_variants"] == ["box2b"]
    review("box2", "spec", SPEC | {"variants": {"box2b": {"photo": world.photo}}})
    factory.advance("box2", "claude")
    review("box2", "verdict", {"ok": ["box2b"]})
    factory.advance("box2", "claude")
    assert factory.state("box2")["stage"] == "ready" and set(factory.read(factory.WORK / "box2/drafts.json")) == {"box2a", "box2b"}


def test_a_listing_nobody_can_buy_yet_is_not_live(world):
    factory.source("29")
    to_ready("box2", world)
    factory.send("29", force=True)
    world.listings = {"box2a": {"summaries": [{"asin": "B9", "productType": "STORAGE_BOX", "status": ["DISCOVERABLE"]}]}}
    factory.save(factory.state("box2") | {"sent_at": 1})
    factory.readback("29")
    s = factory.state("box2")
    assert s["stage"] == "sent" and (s["variants"]["box2a"]["s"], s["variants"]["box2a"]["asin"]) == ("sent", "B9")
    world.listings["box2a"]["summaries"][0]["status"].append("BUYABLE")
    factory.save(s | {"read_at": 0})
    factory.readback("29")
    assert factory.state("box2")["stage"] == "done"


def test_two_sends_at_once_take_different_products(world, monkeypatch):
    monkeypatch.setattr(factory.nayaglobal, "search", lambda term, page, platform: ([{"id": f"p{n}", "title": "x"} for n in (2, 3)] if page == 1 else [], False))
    factory.source("29")
    to_ready("p2", world)
    ready, drafts = factory.to_send("29", 1, True)
    factory._sending.update(s["pid"] for s in ready)  # the first send is waiting for Amazon's report
    to_ready("p3", world)
    assert factory.send("29", force=True) == 2 and world.sent == [["p3a", "p3b"]]
    assert factory.state("p2")["stage"] == "sending"
    factory._sending.clear()


def test_buyable_variants_at_one_price_become_a_family(world, monkeypatch):
    factory.source("29")
    to_ready("box2", world)
    factory.send("29", force=True)
    spec_file = factory.WORK / "box2/spec.json"
    got = factory.read(spec_file)
    got["template"]["draft"]["title"] = "BlueSailor Box | Foldable | {color}"
    factory.write(spec_file, got)
    monkeypatch.setattr(factory.bets, "load", lambda: [{"variant_id": v, "asp": 500} for v in ("box2a", "box2b")])
    factory.save(factory.state("box2") | {"sent_at": 1})
    factory.readback("29")
    assert world.families == [(["box2a", "box2b"], "box2a", "BlueSailor Box | Foldable")]
    assert factory.state("box2")["families"] == {"500": "P1"}


def test_an_answered_task_is_no_longer_counted_as_out(world, monkeypatch, capsys):
    factory.CONFIG.write_text(json.dumps({"29": {"terms": ["box"]}, "claude": {"day": 1, "night": 1, "per_subagent": 1}}))
    monkeypatch.setattr(factory.nayaglobal, "search", lambda term, page, platform: ([{"id": f"p{n}", "title": "x"} for n in (2, 3)] if page == 1 else [], False))
    factory.source("29")
    factory.advance("p2", "claude")
    factory.advance("p3", "claude")
    factory.queue()
    first = lines(capsys)[-1]["products"]
    factory.queue()
    assert not lines(capsys)  # the one subagent allowed is still out
    review(first[0], "spec", spec(first[0], world))
    factory.queue()
    assert [x["products"] for x in lines(capsys)] == [[p for p in ("p2", "p3") if p not in first]]


def test_no_supplier_weight_asks_for_an_estimate_and_counts_it(world, capsys):
    factory.source("29")
    world.kg = {"box2a": 0, "box2b": 0}
    factory.advance("box2", "claude")
    review("box2", "spec", spec("box2", world))
    factory.advance("box2", "claude")
    fix = factory.read(factory.WORK / "box2/fix.json")
    assert factory.state("box2")["stage"] == "photographed" and "weight_g" in json.dumps(fix)
    got = spec("box2", world)
    review("box2", "spec", got | {"template": got["template"] | {"draft": got["template"]["draft"] | {"weight_g": 300, "weight_source": "estimate: fabric box 30 cm, with bag"}}})
    factory.advance("box2", "claude")
    s = factory.state("box2")
    assert s["stage"] == "checked" and s["est"] == ["box2a", "box2b"]


def test_one_variant_products_are_sourced_last(world, monkeypatch):
    factory.CONFIG.write_text(json.dumps({"29": {"terms": ["box"]}}))
    monkeypatch.setattr(factory.nayaglobal, "search", lambda term, page, platform: ([{"id": "p1", "title": "x", "variant_count": 1}, {"id": "p2", "title": "x", "variant_count": 3}] if page == 1 else [], False))
    factory.source("29")
    assert [s["pid"] for s in factory.products("29")] == ["p2"]
    while factory.source("29") and len(factory.products("29")) < 2:
        pass
    assert sorted(s["pid"] for s in factory.products("29")) == ["p1", "p2"]


def test_claims_the_supplier_does_not_state_go_back(world):
    factory.source("29")
    factory.advance("box2", "claude")
    got = spec("box2", world)
    got["template"] = got["template"] | {"images": [{"kind": "inuse", "photo": world.photo, "caption": "In a wardrobe"}],
                                          "draft": got["template"]["draft"] | {"title": "BlueSailor Waterproof Box"}}
    review("box2", "spec", got)
    factory.advance("box2", "claude")
    problems = json.dumps(factory.read(factory.WORK / "box2/fix.json")["problems"])
    assert "waterproof" in problems


def test_price_line(tmp_path, monkeypatch):
    for name in ("WORK", "META", "LEDGERS"):
        monkeypatch.setattr(factory, name, tmp_path / name.lower())
    monkeypatch.setattr(factory, "CONFIG", tmp_path / "factory.json")
    factory.CONFIG.write_text(json.dumps({"29": {"terms": ["box"]}, "10": {"terms": ["box"], "median_times": 2}}))
    monkeypatch.setattr(factory.server, "demand", lambda term: {"prices": [100, 200, 900]})
    assert factory.line("29", "box") == factory.price.MAX_ASP
    assert factory.line("10", "box") == 400


def test_nothing_is_sent_while_sending_is_on_hold(world):
    factory.HOLD_SENDS.write_text("")
    factory.save({"pid": "p1", "batch": "29", "term": "box", "stage": "ready", "at": {}, "variants": {"p1a": {"s": "ok"}}})
    factory.write(factory.WORK / "p1/drafts.json", {"p1a": {"product_type": "STORAGE_BOX"}})
    assert factory.send("29", force=True) == 0 and not world.sent
    factory.HOLD_SENDS.unlink()
    factory.send("29", force=True)
    assert world.sent == [["p1a"]]


def test_a_rejected_supplier_key_never_drops_a_ready_listing(world):
    factory.save({"pid": "p1", "batch": "29", "term": "box", "stage": "ready", "at": {}, "variants": {"p1a": {"s": "ok"}}})
    factory.write(factory.WORK / "p1/drafts.json", {"p1a": {"product_type": "STORAGE_BOX"}})
    world.feed["p1a"] = {"error": "Refused: AUTH_FAILED"}
    for _ in range(4):
        factory.send("29", force=True)
    s = factory.state("p1")
    assert s["stage"] == "ready" and s["variants"]["p1a"]["s"] == "ok"


def test_queue_waits_to_fill_a_subagent(world, capsys):
    factory.CONFIG.write_text(json.dumps({"29": {"terms": ["box"]}, "claude": {"day": 1, "night": 1, "per_subagent": 4, "fill_minutes": 8}}))
    factory.source("29")
    factory.advance("box2", "claude")
    factory.queue()
    assert not lines(capsys)
    import os, time
    for p in factory.QUEUE.glob("spec-*.json"):
        os.utime(p, (time.time() - 500, time.time() - 500))
    factory.queue()
    assert [x["products"] for x in lines(capsys)] == [["box2"]]


def test_maker_known_for_its_logo_is_dropped_before_the_photo_work(world, monkeypatch):
    factory.CONFIG.write_text(json.dumps({"29": {"terms": ["box"]}, "logo_brands": ["Bao Bao Hui"]}))
    factory.source("29")
    factory.write(factory.WORK / "box2/packet.json", (factory.read(factory.WORK / "box2/packet.json") or {}) | {"brand_field": "BAOBAOHUI"})
    monkeypatch.setattr(factory.steps, "photos", lambda pid: pytest.fail("photo work was started"))
    factory.advance("box2", "claude")
    assert factory.state("box2")["stage"] == "dropped"


def test_only_an_estimated_size_costs_the_size_image():
    assert factory.GUESSED.search("dimensions and weight estimated from the photos")
    assert factory.GUESSED.search("Estimated size, check it")
    assert not factory.GUESSED.search("weight placeholder 50 g replaced by estimate; dimensions 12 x 9 cm from the supplier's photo")
    assert not factory.GUESSED.search("weight estimated from the photos and size")


def test_a_slightly_short_description_is_topped_up():
    assert 900 <= len(factory.topped_up("d" * 865)) <= 1100
    assert factory.topped_up("d" * 950) == "d" * 950
    assert factory.topped_up("d" * 400) == "d" * 400


def test_variants_written_inside_the_template_are_moved_out(world):
    factory.source("29")
    factory.advance("box2", "claude")
    given = spec("box2", world)
    review("box2", "spec", {"template": given["template"] | {"variants": given["variants"]}})
    factory.advance("box2", "claude")
    assert not (factory.WORK / "box2/fix.json").exists() and factory.read(factory.WORK / "box2/spec.json")["variants"]


def test_kitty_in_our_own_text_becomes_kitten():
    d = {"title": "Kitty Toy", "description": "For a kitty.", "bullets": ["kitty fun"], "keywords": "kitten kitty cat"}
    factory.no_kitty(d)
    assert d == {"title": "Kitten Toy", "description": "For a kitten.", "bullets": ["kitten fun"], "keywords": "kitten cat"}


def test_a_spec_that_drops_every_variant_drops_the_product(world, monkeypatch):
    s = {"pid": "p", "batch": "29", "stage": "photographed", "at": {}, "variants": {"pa": {"s": "new"}}}
    monkeypatch.setattr(factory, "answer", lambda *a: {"template": {}, "variants": {}, "dropped": {"pa": "no photo of one ball"}})
    factory.spec(s, None)
    assert s["stage"] == "dropped" and "one ball" in s["why"]


def test_amazons_pick_for_the_title_comes_before_the_terms_types(monkeypatch):
    kept = {}
    monkeypatch.setattr(factory, "meta", lambda batch: kept)
    monkeypatch.setattr(factory, "edit_meta", lambda batch, change: change(kept))
    monkeypatch.setattr(factory, "attributes_of", lambda name: {"of": name})
    monkeypatch.setattr(factory.amazon, "call", lambda method, path, q: {"productTypes": [
        {"name": n} for n in (["FURNITURE_COVER"] if "itemName" in q else ["PET_TOY", "HOME"])]})
    assert list(factory.product_types("21", "cat sofa", "Stool cover")) == ["FURNITURE_COVER", "PET_TOY", "HOME"]
    assert list(kept["types"]["cat sofa"]) == ["PET_TOY", "HOME"]


def test_a_part_must_be_sold_as_a_part(world):
    factory.source("29")
    factory.advance("box2", "claude")
    packet = factory.read(factory.WORK / "box2/packet.json")
    packet["variants"][0]["options"] = {"Style": "Small arched replacement board single"}
    factory.write(factory.WORK / "box2/packet.json", packet)
    review("box2", "spec", spec("box2", world))
    factory.advance("box2", "claude")
    problems = factory.read(factory.WORK / "box2/fix.json")["problems"]
    assert "part only" in json.dumps(problems["box2a"]) and "box2b" not in problems
    assert factory.part_only("Pearl feather replacement head") and not factory.part_only("Wand + 5 replacement heads")


def test_no_word_three_times_in_a_title():
    assert factory.no_thrice("BLUETAILS Cat Feather Wand | Feather Head | Purple Feather") == "BLUETAILS Cat Feather Wand | Feather Head | Purple"
    assert factory.no_thrice("A Cat Toy | Cat Ball | Cat | 30 x 30 cm") == "A Cat Toy | Cat Ball | 30 x 30 cm"
    assert factory.no_thrice("Cat Mat for Sofa for Wall for Door | 60 x 60 cm") == "Cat Mat for Sofa for Wall for Door | 60 x 60 cm"


def test_a_photo_that_cuts_the_product_off_is_marked():
    from PIL import Image
    whole, cut = Image.new("RGB", (400, 400), "white"), Image.new("RGB", (400, 400), "white")
    whole.paste("navy", (100, 100, 300, 300))
    cut.paste("navy", (100, 200, 300, 400))
    assert factory.images.touches_edge(cut) and not factory.images.touches_edge(whole)
    whole.paste("brown", (0, 0, 60, 400))  # a prop at the side is no reason
    assert not factory.images.touches_edge(whole)


def test_a_field_amazon_asked_for_is_in_the_next_reviewers_list(world, monkeypatch):
    monkeypatch.setattr(factory.amazon, "_schema", lambda name: {"properties": {"capacity": {}}})
    monkeypatch.setattr(factory, "shape_of", lambda prop: "shape")
    factory.learn_needed("HANDBAG", {"a": "missing attributes: ['capacity', 'not_a_field']"})
    assert factory.with_needed({"HANDBAG": {"style": "x"}, "HAT": {}}) == {"HANDBAG": {"style": "x", "capacity": "shape"}, "HAT": {}}
    assert "HANDBAG" not in factory.with_needed({"HAT": {}})


def test_new_terms_start_an_exhausted_batch_again(world):
    while factory.source("29"):
        pass
    assert not factory.has_supply("29")
    factory.CONFIG.write_text(json.dumps({"29": {"terms": ["box", "lamp"], "wide": ["basket"]}}))
    assert factory.has_supply("29")


def test_source_passes_over_another_computers_products(world, monkeypatch):
    monkeypatch.setattr(factory.claims, "taken", lambda ids: {"box2": {}} if "box2" in ids else {})
    factory.source("29")
    assert not factory.state("box2") and "box2" not in factory.meta("29")["skip"]


def test_reviewer_is_told_what_we_already_sell(monkeypatch):
    monkeypatch.setattr(factory, "_sold", {"at": 0, "titles": []})
    monkeypatch.setattr(factory.bets, "load", lambda: [
        {"listed_title": "BlueSailor Foam Wall Panel | Brick", "state": "live"}, {"listed_title": "BlueSailor Foam Wall Panel | Stone", "state": "failed"},
        {"listed_title": "BlueSailor Hair Clip", "state": "live"}])
    assert factory.already_sold("3D foam brick wall sticker") == ["BlueSailor Foam Wall Panel | Brick"]


def test_size_image_is_drawn_on_the_finished_main():
    made = {"template": {"images": [{"kind": "size", "photo": "{photo}", "crop": [0, 0, 1, 1]}, {"kind": "inuse", "photo": "{photo}"}, {"kind": "size", "photo": "other.jpg"}]},
            "variants": {"a": {"photo": "p.jpg"}}}
    assert [i["photo"] for i in factory.clean_size_photo(made)["template"]["images"]] == ["{built_main}", "{photo}", "other.jpg"]


def test_nothing_is_sent_before_the_supervisor_has_looked(world):
    factory.CONFIG.write_text(json.dumps({"look": True, "29": {"terms": ["box"], "wide": []}}))
    factory.source("29")
    to_ready("box2", world)
    assert factory.state("box2")["stage"] == "ready"
    assert not factory.send("29", force=True) and world.sent == []
    (factory.WORK / "box2" / "seen").touch()
    factory.send("29", force=True)
    assert world.sent == [["box2a", "box2b"]]


def test_a_description_just_short_is_finished_here(world, monkeypatch):
    monkeypatch.setitem(SPEC["template"]["draft"], "description", "d" * 880)
    factory.source("29")
    to_ready("box2", world)
    drafts = factory.read(factory.WORK / "box2" / "drafts.json")
    assert all(900 <= len(d["description"]) <= 1100 for d in drafts.values()) and factory.state("box2")["fixes"] == 0


def test_variants_without_option_names_need_their_own_photos():
    import batch
    v = lambda photo: {"image": photo, "options": {}}
    assert batch.told_apart([v("a"), v("b")]) and batch.told_apart([v(None)])
    assert not batch.told_apart([v("a"), v("a")]) and not batch.told_apart([v("a"), v(None)])


def test_a_thickness_of_foam_is_not_a_brand():
    from harness import rules
    assert rules.text_reject("a soft 3 mm foam face") is None and rules.text_reject("a soft 3mm foam face") is None
    assert rules.text_reject("MM Foam panel") == "brand"


def test_a_shared_fault_is_written_once(tmp_path, monkeypatch):
    monkeypatch.setattr(factory, "WORK", tmp_path)
    folder = tmp_path / "1"
    folder.mkdir()
    factory.write(folder / "drafts.json", {v: {"photos": ["main.jpg", "a.jpg", "b.jpg"]} for v in "abc"})
    monkeypatch.setattr(factory, "answer", lambda *a: {"ok": ["a"], "redo": {"*": "no height", "b": "wrong name"}})
    asked = {}
    monkeypatch.setattr(factory, "again", lambda s, problems: asked.update(problems) or True)
    s = {"pid": "1", "batch": "18", "fixes": 0, "stage": "checked", "variants": {v: {"s": "new"} for v in "abc"}}
    factory.verdict(s, "claude")
    assert asked["reviewer of the built images"] == {"b": "no height; wrong name", "c": "no height"}
    assert s["variants"]["a"]["s"] == "passed"


def test_figures_outside_the_crop_do_not_change_the_main():
    crop = [0.18, 0.13, 0.78, 0.72]
    assert not factory.inside([0.8, 0.33, 0.98, 0.46], crop) and not factory.inside([0.37, 0.7, 0.59, 0.81], crop)
    assert factory.inside([0.3, 0.3, 0.5, 0.4], crop) and factory.inside([0.8, 0.33, 0.98, 0.46], None)


def test_a_nameless_variant_without_its_own_photo_is_not_reviewed(tmp_path, monkeypatch):
    monkeypatch.setattr(factory, "WORK", tmp_path)
    (tmp_path / "1").mkdir()
    lost = [{"photo": "/w/1/01.jpg", "why": "Chinese on the product"}]
    factory.write(tmp_path / "1/photos.json", [{"id": "a", "options": {}, "photos": ["x"], "dropped": lost}, {"id": "b", "options": {}, "photos": ["x"], "dropped": []},
                                               {"id": "c", "options": {"Color": "Red"}, "photos": ["x"], "dropped": lost}])
    monkeypatch.setattr(factory.steps, "photos", lambda pid: None)
    s = {"pid": "1", "batch": "18", "stage": "sourced", "at": {}, "variants": {v: {"s": "new"} for v in "abc"}}
    factory.photograph(s, "claude")
    assert [v for v, x in s["variants"].items() if x["s"] == "dropped"] == ["a"]


def test_a_spec_corrected_by_hand_is_used_and_brings_no_dropped_variant_back(world):
    pid = "shelf1"
    factory.write(factory.WORK / pid / "packet.json", {"variants": [{"id": pid + "a"}, {"id": pid + "b"}], "sheets": {}})
    s = {"pid": pid, "batch": "02", "stage": "photographed", "at": {}, "fixes": 0, "variants": {pid + "a": {"s": "dropped", "why": "build: cut off"}, pid + "b": {"s": "dropped", "why": "reviewer: x"}}}
    factory.write(factory.WORK / pid / "spec.json", spec(pid, world))
    factory.write(factory.WORK / pid / "mine.json", spec(pid, world, notes="mine"))
    factory.write(factory.WORK / pid / "photos.json", [])
    factory.corrected(s)
    assert s["stage"] == "specced" and not (factory.WORK / pid / "mine.json").exists()
    factory.build(s, "claude")
    made = json.loads((factory.WORK / pid / "spec.json").read_text())
    assert made["notes"] == "mine" and list(made["variants"]) == [pid + "a"]


def test_the_reviewers_photo_list_says_shared_things_once():
    v = lambda i: {"id": i, "options": {"Color": i}, "photos": [f"{i}.jpg", "room.jpg", "room.jpg"], "text": ["hello", i], "translated": ["room.jpg"],
                   "dropped": [{"photo": f"/w/{i}/01.jpg", "why": "Chinese"}] if i == "b" else []}
    out = factory.short_list([v("a"), v("b"), v("c")], ["a", "b"])
    assert out["photos_every_variant_has"] == ["room.jpg"] and out["text_on_every_variant"] == ["hello"] and out["translated"] == ["room.jpg"]
    assert [x["own_photos"] for x in out["variants"]] == [["a.jpg"], ["b.jpg"]] and [x.get("own_photo_dropped") for x in out["variants"]] == [None, "Chinese"]


def test_an_estimated_weight_keeps_the_size_image():
    assert not factory.size_guessed("weight estimated: the supplier's 10 g is a placeholder; film thickness assumed") and not factory.size_guessed(None)
    assert not factory.size_guessed("thickness estimated from the photos (no figure stated for the 8 cm strips); size from the option names")
    assert not factory.size_guessed("thickness 0.1 cm estimated")
    assert factory.size_guessed("weight estimated; dimensions estimated from the photos")


def test_values_several_variants_share_are_filled_in():
    got = factory.merged({"shared": {"pink": {"photo": "a", "color": "Pink"}, "s1": {"length": 100}}, "variants": {"1": {"use": ["pink", "s1"], "check": "x"}, "2": {"use": "pink", "color": "Rose"}, "3": {"photo": "b"}}}, ["/w/a", "/w/z"])
    assert got["variants"] == {"1": {"photo": "/w/a", "color": "Pink", "length": 100, "check": "x"}, "2": {"photo": "/w/a", "color": "Rose"}, "3": {"photo": "b"}}


def test_images_given_per_design_become_one_template():
    im = lambda photo, dims: [{"kind": "size", "photo": photo, "dims": dims}, {"kind": "inuse", "photo": photo, "caption": "Room"}]
    got = factory.merged({"template": {"images": "{imgs}", "draft": {}}, "shared": {"x": {"imgs": im("a", [1])}, "y": {"imgs": im("b", [2])}}, "variants": {"1": {"use": "x", "photo": "a"}, "2": {"use": "y", "photo": "b"}}})
    assert got["template"]["images"] == [{"kind": "size", "photo": "{img0_photo}", "dims": "{img0_dims}"}, {"kind": "inuse", "photo": "{img1_photo}", "caption": "Room"}]
    assert got["variants"]["2"] == {"photo": "b", "img0_photo": "b", "img0_dims": [2], "img1_photo": "b"}
    got = factory.merged({"template": {"images": ["{one}", {"kind": "box"}]}, "variants": {"1": {"one": {"kind": "size", "dims": [1]}}, "2": {"one": {"kind": "size", "dims": [2]}}}})
    assert got["template"]["images"] == [{"kind": "size", "dims": "{img0_dims}"}, {"kind": "box"}]


def test_themes_take_turns_and_builds_come_first():
    s = lambda pid, stage, n=1: {"pid": pid, "stage": stage, "variants": {str(i): {"s": "new"} for i in range(n)}}
    a, b = [s("a1", "photographed"), s("a2", "sourced"), s("a3", "sourced")], [s("b1", "sourced"), s("b2", "sourced")]
    assert [x["pid"] for x in factory.to_clean({"18": [s("few", "sourced", 2), s("many", "sourced", 40)]}, {}, 1)] == ["many"]
    assert [x["pid"] for x in factory.to_clean({"18": a, "10": b}, {}, 3)] == ["b1", "a2", "b2"]
    assert [x["pid"] for x in factory.to_clean({"18": [*a, s("a4", "specced")], "10": b}, {}, 3)] == ["b1"]


def test_the_send_and_the_build_share_the_plant_exemption(monkeypatch, tmp_path):
    im = Image.new("RGB", (400, 400), "white")
    for x in range(60, 340, 4):
        im.paste("green", (x, 60 + x % 24, x + 2, 340 - x % 28))
    im.save(p := tmp_path / "p.png")
    assert "ragged_edge" in factory.images.qa_main(p, "RUG") and "ragged_edge" not in factory.images.qa_main(p, "ARTIFICIAL_PLANT")


def test_a_weight_beside_the_variant_reaches_the_draft(monkeypatch, tmp_path):
    monkeypatch.setattr(factory.server.images, "prep_once", lambda *a, **k: {})
    monkeypatch.setattr(factory.server.images, "WORK", tmp_path)
    template = {"images": [], "draft": {"title": "x"}, "photo_notes": "", "notes": ""}
    got = factory.server._build("1", template, {"photo": "p", "weight_g": 550, "weight_source": "estimate: area"})
    assert (got["weight_g"], got["weight_source"]) == (550, "estimate: area")
    assert "weight_g" not in factory.server._build("1", template, {"photo": "p"})


def test_a_variant_left_out_by_hand_is_dropped(monkeypatch, tmp_path):
    monkeypatch.setattr(factory, "WORK", tmp_path)
    (tmp_path / "9").mkdir()
    (tmp_path / "9" / "mine.json").write_text(json.dumps({"template": {"images": [], "draft": {}}, "variants": {"1": {"photo": "p"}}, "dropped": {"2": "Chinese"}}))
    s = {"pid": "9", "batch": "18", "stage": "checked", "at": {}, "variants": {"1": {"s": "ok"}, "2": {"s": "ok"}}}
    factory.corrected(s)
    assert s["stage"] == "specced" and s["variants"]["2"] == {"s": "dropped", "why": "Chinese"}


def test_a_wrongly_dropped_variant_comes_back_only_when_named(monkeypatch, tmp_path):
    monkeypatch.setattr(factory, "WORK", tmp_path)
    (tmp_path / "9").mkdir()
    (tmp_path / "9" / "mine.json").write_text(json.dumps({"template": {"images": [], "draft": {}}, "variants": {"1": {"photo": "p"}, "2": {"photo": "p"}}, "revive": ["2"]}))
    s = {"pid": "9", "batch": "18", "stage": "checked", "at": {}, "variants": {"1": {"s": "dropped", "why": "reviewer: x"}, "2": {"s": "dropped", "why": "reviewer: y"}}}
    factory.corrected(s)
    assert s["variants"]["1"]["s"] == "dropped" and s["variants"]["2"] == {"s": "new"}
    assert "revive" not in json.loads((tmp_path / "9" / "spec.json").read_text())


def test_two_variants_with_one_title_colour_and_size_go_back():
    red, blue = {"color": [{"value": "Red"}]}, {"color": [{"value": "Blue"}]}
    d = {"1": {"title": "Patch", "extra": red}, "2": {"title": "patch", "extra": red}, "3": {"title": "Patch", "extra": blue}}
    assert factory.twins(d) == ["1", "2"]


def test_a_hand_correction_without_photos_is_not_used(monkeypatch, tmp_path):
    monkeypatch.setattr(factory, "WORK", tmp_path)
    (tmp_path / "9").mkdir()
    (tmp_path / "9" / "mine.json").write_text(json.dumps({"template": {"images": [], "draft": {}}, "variants": {"1": {}}}))
    s = {"pid": "9", "batch": "18", "stage": "checked", "at": {}, "variants": {"1": {"s": "ok"}}}
    factory.corrected(s)
    assert s["stage"] == "checked" and (tmp_path / "9" / "mine.bad.json").exists()


def test_a_soft_item_with_a_parcel_volume_for_weight_goes_back(world):
    factory.source("29")
    world.kg = {"box2a": .3, "box2b": .79}
    factory.advance("box2", "claude")
    got = spec("box2", world)
    review("box2", "spec", got | {"template": got["template"] | {"draft": got["template"]["draft"] | {"product_type": "HAT"}}})
    factory.advance("box2", "claude")
    assert "package volume" in json.dumps(factory.read(factory.WORK / "box2/fix.json"))


def test_a_spec_one_bracket_short_is_mended_and_a_broken_one_goes_out_again(tmp_path):
    f = tmp_path / "spec.json"
    f.write_text('{"template": {"draft": {"title": "x"},\n "shared": {"a": {}},\n "variants": {"1": {"use": ["a"]}}}')
    factory.mended(f)
    assert set(factory.read(f)) == {"template", "shared", "variants"}
    f.write_text('{"template": oops')
    factory.mended(f)
    assert f.exists()  # may still be being written
    os.utime(f, (0, 0))
    factory.mended(f)
    assert not f.exists()


def test_same_main_from_another_supplier_is_found(tmp_path, monkeypatch):
    from PIL import Image, ImageDraw
    monkeypatch.setattr(factory, "WORK", tmp_path)
    for pid, color, box in (("1", "red", (50, 100, 350, 200)), ("2", "red", (80, 90, 380, 191)), ("3", "blue", (50, 100, 350, 200))):
        im = Image.new("RGB", (400, 400), "white")
        ImageDraw.Draw(im).rectangle(box, fill=color)
        im.save(tmp_path / f"{pid}.png")
        factory.write(tmp_path / pid / "drafts.json", {pid + "a": {"photos": [str(tmp_path / f"{pid}.png")]}})
        factory.write(tmp_path / pid / "state.json", {"variants": {pid + "a": {"s": "ok"}}})
    assert factory.same_mains("1") == {"1a": "2a"}
    assert factory.same_mains("3") == {}


def test_a_spec_put_right_by_hand_gets_the_fields_amazon_asks_for(tmp_path, monkeypatch):
    monkeypatch.setattr(factory, "WORK", tmp_path)
    monkeypatch.setattr(factory.amazon, "real_type", lambda t: t)
    (tmp_path / "9").mkdir()
    (tmp_path / "9" / "photos.json").write_text(json.dumps([{"photos": ["p"]}]))
    (tmp_path / "9" / "mine.json").write_text(json.dumps({"template": {"images": [], "draft": {"title": "Gloves", "product_type": "GLOVES", "extra": {}}}, "variants": {"1": {"photo": "p"}}}))
    factory.corrected({"pid": "9", "batch": "14", "stage": "photographed", "variants": {"1": {"s": "new"}}, "at": {}, "term": "gloves"})
    assert {"model_name", "glove_type", "hand_orientation"} <= json.loads((tmp_path / "9" / "spec.json").read_text())["template"]["draft"]["extra"].keys()


def test_a_knit_pattern_is_not_a_figure():
    assert [factory.is_figure(t) for t in ("12cm", "20.5cm", "100", "8", "0000000", "000008")] == [True, True, True, False, False, False]


def test_bluegears_is_not_offered_again_where_amazon_refused_it():
    made = lambda brand, ptype: {"template": {"draft": {"brand": brand, "product_type": ptype}}}
    codes = {"8560 GLOVES": {}}
    assert factory.no_exemption(made("BLUEGEARS", "GLOVES"), codes) == "GLOVES"
    assert factory.no_exemption(made("BlueSailor", "GLOVES"), codes) is None
    assert factory.no_exemption(made("BLUEGEARS", "CAR_COVER"), codes) is None
    assert factory.no_exemption(made("BLUETAILS", "WAIST_PACK"), {}) == "WAIST_PACK"
    assert factory.no_exemption(made("BLUETAILS", "PET_APPAREL"), {"8560 PET_APPAREL": {}}) is None


def test_plain_text_is_nested_for_every_type(monkeypatch):
    monkeypatch.setattr(factory.amazon, "real_type", lambda t: t)
    extra = {"outer": [{"material": "Oxford"}], "inner": [{"material": "Nylon"}], "closure": [{"type": "Zipper"}], "size_info": [{"display_name": "20 cm"}]}
    size = {"kind": "size", "dims": [20, 14], "width_cm": 20}
    got = {"variants": {}, "template": {"images": [size], "draft": {"title": "Bag", "product_type": "HANDBAG", "extra": extra}}}
    factory.complete({"batch": "04"}, got)
    assert extra["closure"] == [{"type": [{"value": "Zipper", "language_tag": "en_IN"}]}]
    assert all(isinstance(x, list) for k in ("outer", "inner", "size_info") for x in extra[k][0].values())
    assert size == {"kind": "size", "dims": [20, 14]}


def test_a_variants_own_photo_counts_when_the_gallery_has_it_too():
    red, grey, back = "/c/red.jpg", "/c/grey.jpg", "/c/back.jpg"
    vs = [{"id": "1", "photos": [red, grey, back]}, {"id": "2", "photos": [grey, grey, back]},
          {"id": "3", "photos": [grey, back], "dropped": [{"photo": "/w/3/01.jpg", "why": "Chinese"}]}]
    short = factory.short_list(vs, ["1", "2", "3"])
    assert [v.get("own_photos") for v in short["variants"]] == [["red.jpg"], ["grey.jpg"], None]


def test_nested_fields_are_filled_and_leftovers_refused():
    import server
    assert server._fill("Fit: {b2}", {"b2": "waist of {waist}", "waist": "30 cm"}) == "Fit: waist of 30 cm"
    d = {"title": "BLUETAILS Pants {size}", "bullets": ["b"] * 5, "description": "d" * 950, "keywords": "k"}
    assert "unfilled" in factory.text_problems(d)[0]


def test_filler_sentences_are_left_out():
    got = {"variants": {}, "template": {"images": [], "draft": {"description": "A small nylon bag. Pick the colour that suits you, and check the photos for the exact shade. It holds a phone. Each bag ships as one unit."}}}
    factory.complete({"batch": "04"}, got)
    assert got["template"]["draft"]["description"] == "A small nylon bag. It holds a phone."


def test_plain_shared_values_reach_every_variant():
    spec = factory.merged({"shared": {"material": "Cotton", "red": {"color": "Red"}}, "variants": {"1": {"use": ["red"]}, "2": {"material": "Linen"}}, "template": {}})
    assert spec["variants"] == {"1": {"material": "Cotton", "color": "Red"}, "2": {"material": "Linen"}}


def test_an_estimated_volume_or_depth_leaves_the_size_image():
    assert not factory.size_guessed("storage volume in litres estimated from the size; depth 6 cm is estimated")
    assert factory.size_guessed("length 24 cm estimated from the photos")


def test_holds_a_person_accepted_do_not_stop_a_batch_again_but_a_new_one_does(world, monkeypatch):
    held = [{"pid": str(n), "stage": "held", "variants": {"v": {"s": "held", "since": factory.time.time()}}} for n in range(3)]
    monkeypatch.setattr(factory, "products", lambda batch: held)
    factory.edit_meta("29", lambda m: m.update(held_at_resume=["0", "1", "2"]))
    factory.stops("29")
    assert not factory.meta("29")["stopped"]
    held.append(held[0] | {"pid": "9"})
    factory.stops("29")
    assert factory.meta("29")["stopped"]


def test_parents_take_up_to_six_variants_with_none_left_alone():
    assert [len(g) for g in factory.parts(list(range(13)), 6)] == [4, 4, 5] and factory.parts([1, 2], 6) == [[1, 2]]


def test_a_new_kind_goes_out_as_one_product_until_one_is_live(monkeypatch):
    ready = [{"pid": str(n), "stage": "ready", "kind": "a|T", "variants": {}} for n in range(3)]
    monkeypatch.setattr(factory, "products", lambda batch: ready)
    assert [s["pid"] for s in factory.first_of_kind("29", ready)] == ["0"]
    ready[0] |= {"stage": "sent"}
    assert factory.first_of_kind("29", ready[1:]) == []
    ready[0] |= {"stage": "done", "variants": {"v": {"s": "live"}}}
    assert len(factory.first_of_kind("29", ready[1:])) == 2


def test_no_rfid_claims_reach_a_draft():
    d = factory.no_rfid({"title": "BlueSailor RFID Blocking Wallet", "keywords": "rfid wallet anti-theft purse",
                         "bullets": ["RFID blocking lining.", "Long shape."], "description": "A wallet. It blocks RFID scans. Holds cards."})
    assert d == {"title": "BlueSailor Wallet", "keywords": "wallet purse", "bullets": ["Long shape."], "description": "A wallet. Holds cards."}
