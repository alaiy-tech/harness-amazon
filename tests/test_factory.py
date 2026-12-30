import json
import sys
import types

import pytest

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
    photo.write_text("x")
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
        drafts = {vid: s["template"]["draft"] | {"photos": ["main.jpg", "inuse1.jpg", "size.jpg", "box.jpg"]} for vid in s["variants"]}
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
