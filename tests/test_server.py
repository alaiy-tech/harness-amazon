import asyncio
import json

import pytest
from PIL import Image, ImageDraw

import server
from harness import amazon, bets, images, keepa, nayaglobal, price

TOOLS = {"claims_now", "list_feed", "cheap_funnel", "listing_costs", "check_bet", "candidates", "variant_photos", "photo_grid", "prep_photo", "check_main", "ai_edit",
         "save_photo_verdict", "save_photo_verdicts", "list_bets", "demand", "save_demand", "rules", "product_type", "list_bet", "enhance_candidates",
         "enhance_bet", "bets_find", "bets_summary", "claude_usage", "next_batch", "size_photo", "box_photo", "features_photo",
         "required_attributes", "search_check", "revert_price", "reprice", "steps_photo", "inuse_photo", "add_photos", "make_family", "set_photos", "family_photo", "run_options", "start_run", "selection_plan", "size_chart_photo", "description_photos", "sibling_batch", "clicked_batch", "save_cloud_run", "save_lesson", "build_product"}

DRAFT = {"title": "BlueSailor Box", "bullets": ["a"] * 5, "description": "d" * 1000, "keywords": "k", "hsn": "1",
         "product_type": "HOME"}
REAL_VARIANT = server._variant


@pytest.fixture
def store(tmp_path, monkeypatch, cloud):
    monkeypatch.setattr(server, "SNAPSHOTS", tmp_path / "snapshots")
    sent = []
    monkeypatch.setattr(server, "MIN_LIST_PHOTOS", 1)
    monkeypatch.setattr(server.chinese, "prefetch", lambda paths: None)
    monkeypatch.setattr(server.chinese, "read", lambda p, min_score=0.7: [])
    monkeypatch.setattr(nayaglobal, "current", lambda p, v: {"id": v, "price": {"amount": 1.0}})
    monkeypatch.setattr(images, "qa_main", lambda *a: [])
    monkeypatch.setattr(images, "upload", lambda paths: ["https://x/" + p for p in paths])
    monkeypatch.setattr(server, "_variant", lambda vid: {"V1": {"id": "V1", "product_id": "P1", "title": "Box", "asp": 499, "kg": 0.2, "category": {}}}.get(vid))
    monkeypatch.setattr(amazon, "put_listing", lambda sku, pt, a, preview=False: sent.append(preview) or {"status": "ACCEPTED", "issues": []})
    monkeypatch.setattr(amazon, "listing", lambda sku: None)
    monkeypatch.setattr(amazon, "required", lambda pt, listing: [])
    return cloud, sent


def saved(cloud):
    return bets.load()


def test_tools_registered():
    assert {t.name for t in asyncio.run(server.mcp.list_tools())} == TOOLS


def test_list_bet_refuses_without_verdict(store):
    path, sent = store
    assert "photo" in server.list_bet("V1", DRAFT)["refused"]
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    assert "demand" in server.list_bet("V1", DRAFT)["refused"]
    assert sent == []


def test_list_bet_goes_live(store):
    path, sent = store
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "Niche: 3 sellers, 400/month")
    assert server.list_bet("V1", DRAFT)["state"] == "live"
    assert sent == [True, False]
    bet = saved(path)[0]
    assert bet["state"] == "live" and bet["live_on"] and "Niche" in bet["notes"]
    assert bet["claude_account"] == {"name": "Asha", "email": "asha@example.com"}
    assert bets.summary(bets.load())["live_by_claude_account"] == {"Asha": 1}


def test_list_bet_stops_on_preview_errors(store, monkeypatch):
    path, sent = store
    monkeypatch.setattr(amazon, "put_listing", lambda sku, pt, a, preview=False: sent.append(preview) or
                        {"status": "INVALID", "issues": [{"severity": "ERROR", "message": "Color is required"}]})
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "big sales")
    result = server.list_bet("V1", DRAFT)
    assert result["errors"][0]["message"] == "Color is required"
    assert sent == [True]
    assert saved(path)[0]["state"] == "queued"


def test_list_bet_fails_gone_variant(store, monkeypatch):
    path, _ = store
    monkeypatch.setattr(nayaglobal, "current", lambda p, v: None)
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "big sales")
    server.list_bet("V1", DRAFT)
    assert saved(path)[0]["state"] == "failed"


def test_list_bet_refuses_bad_main(store, monkeypatch):
    path, sent = store
    monkeypatch.setattr(images, "qa_main", lambda *a: ["cut_off"])
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "big sales")
    assert "cut_off" in server.list_bet("V1", DRAFT)["refused"]
    assert sent == []


def test_list_bets_lists_the_rest_when_one_breaks_and_fetches_the_bets_once(store, monkeypatch):
    path, sent = store
    monkeypatch.setattr(server, "_variant", lambda vid: {"id": vid, "product_id": "P1", "title": "Box", "asp": 499, "kg": 0.2, "category": {}} if vid != "V9" else None)
    ids = [f"V{i}" for i in range(1, 8)]
    saved_all = server.save_photo_verdicts({v: {"photos": [v + ".jpg"], "notes": "clean"} for v in [*ids, "V9"]})
    assert saved_all["V3"] == {"queued": "V3"} and "refused" in saved_all["V9"]
    server.save_demand(ids, "big sales")
    good = amazon.put_listing

    def put(sku, *a, **k):
        if sku == "V3":
            raise RuntimeError("Amazon PUT: 500")
        return good(sku, *a, **k)
    monkeypatch.setattr(amazon, "put_listing", put)
    loads, load = [], bets.load
    monkeypatch.setattr(bets, "load", lambda: loads.append(1) or load())
    out = server.list_bets({v: DRAFT | {"title": "Box " + v} for v in ids})
    assert len(loads) == 1 and "500" in out["V3"]["error"] and out["V7"] == {"state": "live", "errors": []}
    rows = {b["variant_id"]: b for b in load()}
    assert rows["V3"]["state"] == "queued" and [rows[v]["listed_title"] for v in ids if v != "V3"] == ["Box " + v for v in ids if v != "V3"]
    assert rows["V7"]["photos"] == ["V7.jpg"] and rows["V7"]["notes"] == "big sales"


def test_list_bets_saves_photos_and_notes_and_tries_one_per_product_first(store, monkeypatch):
    path, sent = store
    products = {"V1": "P1", "V2": "P1", "V3": "P1", "W1": "P2", "W2": "P2"}
    monkeypatch.setattr(server, "_variant", lambda vid: {"id": vid, "product_id": products[vid], "title": "Box", "asp": 499, "kg": 0.2, "category": {}})
    put, refusing = [], [True]
    bad = {"status": "INVALID", "issues": [{"severity": "ERROR", "message": "size missing"}]}
    monkeypatch.setattr(amazon, "put_listing", lambda sku, *a, **k: put.append(sku) or (bad if refusing and sku[0] == "V" else {"status": "ACCEPTED", "issues": []}))
    drafts = {v: DRAFT | {"photos": [v + ".jpg"], "photo_notes": "clean", "notes": "big sales"} for v in products}
    out = server.list_bets(drafts, "cloud-2000")
    assert out["V1"]["errors"] and "V1" in out["V2"]["held"] and "V2" not in put and "V3" not in put
    assert out["W1"]["state"] == out["W2"]["state"] == "live"
    refusing.clear()
    assert all(r["state"] == "live" for r in server.list_bets({v: drafts[v] for v in ("V1", "V2", "V3")}, "cloud-2000").values())
    rows = {b["variant_id"]: b for b in bets.load()}
    assert all((b["run"], b["notes"], b["photo_notes"], b["photos"]) == ("cloud-2000", "big sales", "clean", [v + ".jpg"]) for v, b in rows.items())
    assert "already live" in server.list_bets({"W1": drafts["W1"] | {"photos": ["new.jpg"]}}, "mine")["W1"]["refused"]
    assert {b["variant_id"]: b for b in bets.load()}["W1"] == rows["W1"]


def test_build_product_fills_one_template_for_every_variant(tmp_path, monkeypatch):
    from PIL import Image, ImageDraw
    monkeypatch.setattr(images, "WORK", tmp_path)
    own = {}
    for vid, colour in {"V1": "red", "V2": "blue", "V3": "green"}.items():
        im = Image.new("RGB", (800, 800), "white")
        ImageDraw.Draw(im).rectangle((150, 150, 650, 650), fill=colour)
        own[vid] = str(tmp_path / f"{vid}.jpg")
        im.save(own[vid], quality=95)
    template = {"main": {"mode": "pad"}, "photo_notes": "{color} from its own photo", "notes": "sells 1,000 a month",
                "images": [{"kind": "inuse", "photo": own["V1"], "caption": "On a table", "shown_in": "Red"},
                           {"kind": "size", "photo": "{photo}", "dims": [10, 10], "width_cm": 10},
                           {"kind": "size", "photo": "{photo}", "dims": "{dims}", "width_cm": "{wide}"},  # V1 and V2 give none: skipped
                           {"kind": "box", "photo": "{photo}", "items": [{"photo": "{built_main}", "count": 1, "name": "{color} box"}]}],
                "draft": DRAFT | {"title": "BlueSailor Box, {color}", "weight_g": "{grams}", "extra": {"color": [{"value": "{color}"}]}}}
    variants = {v: {"photo": own[v], "color": c, "grams": 90} for v, c in {"V1": "Red", "V2": "Blue", "V3": "Green"}.items()}
    del variants["V3"]["grams"]
    del template["draft"]["weight_g"]  # a variant's own weight must reach its draft without the template naming it
    template["draft"]["style"] = "{grams}"
    variants["V2"] |= {"weight_g": 90, "weight_source": "estimate: by size"}
    out = server.build_product("P1", template, variants)
    drafts = json.loads(open(out["drafts"]).read())
    assert set(drafts) == {"V1", "V2"} and "grams" in out["failed"]["V3"] and out["built"] == 2
    d = drafts["V2"]
    assert d["title"] == "BlueSailor Box, Blue" and (d["weight_g"], d["weight_source"]) == (90, "estimate: by size") and d["extra"] == {"color": [{"value": "Blue"}]}
    assert d["photo_notes"] == "Blue from its own photo" and len(d["photos"]) == 4 and all("/V2/" in p for p in d["photos"])
    assert out["sheets"][0]["shows"][:2] == ["V1 main.jpg", "V2 main.jpg"] and template["images"][0]["kind"] == "inuse"
    pixels = lambda p: open(p, "rb").read()
    assert pixels(drafts["V1"]["photos"][1]) != pixels(d["photos"][1])  # only V2's says "shown in Red"


def test_list_bets_refuses_a_product_another_laptop_holds(store):
    path, sent = store
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "big sales")
    path.fill("claims", {"P1": {"laptop": "other", "name": "B", "account": "Ravi", "until": 9e9}})
    assert "Ravi" in server.list_bets({"V1": DRAFT})["V1"]["refused"] and sent == []


def test_list_gate_refuses_few_images_chinese_and_brands(monkeypatch):
    seen = {"a": "25 cm", "b": "ok", "c": "ok", "d": "不锈钢", "e": "Pikachu", "f": "·馨", "x/size.jpg": "山", "x/main.jpg": "山"}
    monkeypatch.setattr(server.chinese, "prefetch", lambda paths: None)
    monkeypatch.setattr(server.chinese, "read", lambda p, min_score=0.7: [{"text": seen[p], "score": 0.6 if p == "f" else 0.95}])
    assert server._unclean(["a", "b", "f"], DRAFT) is None  # a snowflake in a print
    assert server._unclean(["a", "b", "c"], DRAFT) is None
    assert "at least 3" in server._unclean(["a", "b", "b"], DRAFT)
    assert "Chinese" in server._unclean(["a", "b", "d"], DRAFT)
    assert "brand" in server._unclean(["a", "b", "e"], DRAFT)
    assert server._unclean(["a", "b", "x/size.jpg"], DRAFT) is None  # a buckle on our own drawing
    assert "Chinese" in server._unclean(["a", "b", "x/main.jpg"], DRAFT)
    for text, score, refused in [("一", 0.76, False), ("米", 0.9, True), ("羊皮", 0.6, True)]:  # a zip read as one stroke is not Chinese
        monkeypatch.setattr(server.chinese, "read", lambda p, min_score=0.7: [{"text": text, "score": score}])
        assert bool(server._unclean(["a", "b", "c"], DRAFT)) is refused


def test_listings_carry_their_approved_batch(store):
    path, sent = store
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "sells")
    assert "batches.json" in server.list_bet("V1", DRAFT | {"batch": "99"})["refused"] and sent == []
    server.list_bet("V1", DRAFT | {"batch": "01"})
    assert bets.by_batch(bets.load())["01"]["listed"] == 1


def test_list_feed_sends_one_file_and_marks_what_amazon_refused(store, monkeypatch):
    path, previews = store
    monkeypatch.setattr(server, "_variant", lambda vid: {"id": vid, "product_id": "P1", "title": "Box", "asp": 499, "kg": 0.2, "category": {}})
    sent = []
    monkeypatch.setattr(amazon, "send_feed", lambda items: sent.append([s for s, _, _ in items]) or "F1")
    monkeypatch.setattr(amazon, "feed_report", lambda feed_id: {"issues": [
        {"messageId": 2, "severity": "ERROR", "code": "90220", "message": "x is required"}, {"messageId": 1, "severity": "WARNING", "message": "w"}]})
    drafts = {v: DRAFT | {"photos": ["m.jpg"], "photo_notes": "clean", "notes": "sells"} for v in ("V1", "V2", "V3")}
    out = server.list_feed(drafts)
    assert sent == [["V1", "V2", "V3"]] and previews == [True] and out["codes"] == {"90220": 1}
    assert {b["variant_id"]: b["state"] for b in bets.load()} == {"V1": "live", "V2": "failed", "V3": "live"}


def test_a_sku_already_on_amazon_is_never_overwritten(store, monkeypatch):
    path, sent = store
    monkeypatch.setattr(amazon, "listing", lambda sku: {"sku": sku})
    monkeypatch.setattr(amazon, "send_feed", lambda items: pytest.fail("nothing to send"))
    drafts = {"V1": DRAFT | {"photos": ["m.jpg"], "photo_notes": "clean", "notes": "sells"}}
    assert "already on Amazon" in server.list_bets(drafts)["V1"]["refused"]
    assert "already on Amazon" in server.list_feed(drafts)["results"]["V1"]["refused"] and sent == []


def test_enhance_saves_snapshot(store, monkeypatch):
    path, _ = store
    order = []
    monkeypatch.setattr(amazon, "listing", lambda sku: order.append("snapshot") or {"sku": sku, "attributes": {}})
    monkeypatch.setattr(amazon, "patch_listing", lambda sku, pt, patches, preview=False: order.append(("patch", preview)) or {"status": "ACCEPTED", "issues": []})
    server.enhance_bet("ABC-1", "HOME", [{"op": "replace", "path": "/attributes/item_name", "value": []}], "visits, no orders")
    assert order == ["snapshot", ("patch", True), ("patch", False)]
    assert list(server.SNAPSHOTS.iterdir())
    bet = saved(path)[0]
    assert bet["kind"] == "enhance" and bet["sku"] == "ABC-1" and bet["state"] == "live"


def test_summary_orders_per_day(store):
    path, _ = store
    from datetime import date
    path.fill_bets([{"n": 1, "variant_id": "V1", "kind": "new", "state": "winning",
                                 "order_dates": [date.today().isoformat()] * 3}])
    s = server.bets_summary()
    assert s["orders_per_day_30d"] == 0.1 and s["by_state"] == {"winning": 1}


def test_enhance_candidates_skip_sold_and_bet(store, monkeypatch):
    path, _ = store
    from harness import run
    run.start("eshwar_listings", "amazon_in_eshwar")
    path.fill_bets([{"n": 1, "variant_id": "S3", "sku": "S3", "kind": "enhance", "state": "live"}])
    monkeypatch.setattr(amazon, "traffic", lambda s, e: {"B1": 10, "B2": 50, "B3": 7, "B4": 0})
    monkeypatch.setattr(amazon, "orders_since", lambda a: [{"sku": "S2", "status": "Shipped"}])
    monkeypatch.setattr(amazon, "skus_for", lambda asins: {"B1": "S1", "B2": "S2", "B3": "S3"})
    assert server.enhance_candidates(5) == [{"sku": "S1", "asin": "B1", "visits": 10}]


def test_photo_verdict_refuses_unknown_variant(store):
    assert "refused" in server.save_photo_verdict("V9", ["main.jpg"], "clean")


def test_list_bet_refuses_live_bet(store):
    path, sent = store
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "big sales")
    server.list_bet("V1", DRAFT)
    sent.clear()
    assert "live" in server.list_bet("V1", DRAFT)["refused"]
    assert sent == []


def test_ai_edit_refused_without_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(images, "ai_edit", lambda *a: pytest.fail("no AI call expected"))
    assert "OPENROUTER_API_KEY" in server.ai_edit("make it red", [], "o.png")["refused"]


def test_next_batch_returns_cleaned_photos_and_translated_text(tmp_path, monkeypatch):
    from harness import funnel, images, photos, translate
    v = {"id": "v1", "product_id": "p1", "title": "Bowl", "options": "Red", "asp": 499, "kg": 0.3,
         "check_logo": "Meng", "weight_doubt": False}
    monkeypatch.setattr(server, "LATEST", tmp_path / "latest.json")
    monkeypatch.setattr(funnel, "next_batch", lambda q, size, min_variants, platform: [v])
    monkeypatch.setattr(keepa, "demand", lambda term: {"sellers": 20, "monthly_sold": 9000, "best_rank": 5, "prices": [99]})
    monkeypatch.setattr(images, "sheet", lambda paths, out=None: str(out))
    monkeypatch.setattr(images, "WORK", tmp_path)
    monkeypatch.setattr(images, "is_white", lambda p: p.endswith("a.jpg"))
    monkeypatch.setattr(photos, "for_product", lambda vs: {"v1": {
        "kept": ["clean/a.jpg", "v1/recoloured_03.jpg"], "dropped": [{"photo": "b.jpg", "why": "mostly text"}],
        "recoloured": ["v1/recoloured_03.jpg"], "translated": [], "text": ["包邮", "ACME"]}})
    monkeypatch.setattr(translate, "english", lambda texts: {t: "free shipping" for t in texts})
    [r] = server.next_batch(["bowl"], 1)["variants"]
    assert r["photos"] == ["clean/a.jpg", "v1/recoloured_03.jpg"] and r["already_white"] == ["clean/a.jpg"]
    assert r["recoloured"] == ["v1/recoloured_03.jpg"]
    assert r["sheet"] == str(tmp_path / "v1" / "sheet.jpg")  # each variant its own sheet, not the product's
    assert r["dropped"] == [{"photo": "b.jpg", "why": "mostly text"}]
    assert r["text"] == ["包邮 = free shipping", "ACME"]
    assert r["short"] is True


def test_size_and_box_photos_go_in_the_variant_folder(tmp_path, monkeypatch):
    from harness import drawn
    monkeypatch.setattr(images, "WORK", tmp_path)
    monkeypatch.setattr(drawn, "size_image", lambda photo, out, dims, w, h=None, crop=None, body=None: str(out))
    monkeypatch.setattr(drawn, "box_image", lambda items, out: str(out))
    assert server.size_photo("v1", "a.jpg", [13.7, 10, 4.5], 13.7) == str(tmp_path / "v1" / "size.jpg")
    assert server.box_photo("v1", [{"photo": "a.jpg", "count": 1, "name": "Bowl"}]) == str(tmp_path / "v1" / "box.jpg")


def test_features_photo_goes_in_the_variant_folder(tmp_path, monkeypatch):
    from harness import drawn
    monkeypatch.setattr(images, "WORK", tmp_path)
    monkeypatch.setattr(drawn, "features_image", lambda items, out: str(out))
    items = [{"photo": "a.jpg", "title": "Rim", "text": "Thick"}]
    assert server.features_photo("v1", items) == str(tmp_path / "v1" / "features.jpg")


def test_list_bet_uses_draft_brand(store):
    path, _ = store
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "big sales")
    server.list_bet("V1", {**DRAFT, "brand": "BLUEGEARS"})
    assert saved(path)[0]["brand"] == "BLUEGEARS"


def test_next_batch_skips_terms_that_sell_little(tmp_path, monkeypatch):
    from harness import funnel, sqp
    monkeypatch.setattr(sqp, "STATS", tmp_path)
    asked = []
    monkeypatch.setattr(server, "LATEST", tmp_path / "latest.json")
    monkeypatch.setattr(keepa, "demand", lambda term: {"sellers": 20, "monthly_sold": {"brush": 52000, "mat": 600}[term],
                                                      "best_rank": 9, "prices": [100, 200, 300]})
    monkeypatch.setattr(funnel, "next_batch", lambda q, size, min_variants, platform: asked.append(q) or [])
    r = server.next_batch(["brush", "mat"], 10)
    assert asked == [["brush"]] and r["skipped"] == {"mat": "sells under 1000 a month"}
    assert r["terms"]["mat"] == {"sqp": None, "focus": None, "skip": None, "sellers": 20, "monthly_sold": 600, "best_rank": 9, "median_price": 200}
    assert r["variants"] == []


def test_required_attributes_lists_what_the_draft_must_add(monkeypatch):
    monkeypatch.setattr(amazon, "required", lambda pt, listing: ["item_name", "brand", "fabric_type", "pattern"])
    assert server.required_attributes("PILLOW") == ["fabric_type", "pattern"]


def test_nothing_is_sent_when_a_required_attribute_is_missing(store, monkeypatch):
    _, sent = store
    monkeypatch.setattr(amazon, "required", lambda pt, listing: ["item_name", "model_name", "merchant_shipping_group"])
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "big sales")
    assert "model_name" in server.list_bet("V1", DRAFT)["refused"]
    half = DRAFT | {"extra": {"model_name": [{"value": "x"}], "item_dimensions": [{"length": {"value": 1}}]}}
    assert "item_dimensions" in server.list_bet("V1", half)["refused"] and sent == []
    assert server.list_bet("V1", DRAFT | {"extra": {"model_name": [{"value": "x"}]}})["state"] == "live"


def test_list_bet_refuses_short_description(store):
    path, sent = store
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "sells")
    assert "R51" in server.list_bet("V1", DRAFT | {"description": "short"})["refused"]
    assert sent == []


def test_photo_verdict_keeps_scratch_images_in_work(store, tmp_path, monkeypatch):
    monkeypatch.setattr(images, "WORK", tmp_path / "work")
    scratch = tmp_path / "scratch" / "main.jpg"
    scratch.parent.mkdir()
    scratch.write_bytes(b"jpg")
    server.save_photo_verdict("V1", [str(scratch)], "ok")
    [kept] = bets.load()[0]["photos"]
    assert kept == str(tmp_path / "work" / "V1" / "final" / "01.jpg") and open(kept, "rb").read() == b"jpg"


def test_search_check_shows_titles(monkeypatch):
    monkeypatch.setattr(server.nayaglobal, "search", lambda q, page, platform: ([{"title": "Dog poop bag holder"}], True))
    assert server.search_check(["poop bag"]) == {"poop bag": {"results": "1+", "titles": ["Dog poop bag holder"]}}


def test_list_bet_reprices_with_the_drafts_weight_and_refuses_over_the_cap(store):
    path, sent = store
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "sells")
    assert "over the Rs 3000" in server.list_bet("V1", DRAFT | {"weight_g": 1500, "weight_source": "size table"})["refused"]
    assert server.list_bet("V1", DRAFT | {"weight_g": 400, "weight_source": "size table"})["state"] == "live"
    bet = saved(path)[0]
    assert (bet["kg"], bet["asp"], bet["supplier_kg"], bet["supplier_asp"]) == (0.4, price.asp(1.0, 0.4), 0.2, price.asp(1.0, 0.2))


def test_revert_price_goes_back_to_nayaglobals_weight(store, monkeypatch):
    path, sent = store
    patched = []
    monkeypatch.setattr(amazon, "patch_listing", lambda sku, pt, patches, preview=False: patched.append((pt, patches)) or {"status": "ACCEPTED", "issues": []})
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "sells")
    server.list_bet("V1", DRAFT | {"weight_g": 400, "weight_source": "size table"})
    n = saved(path)[0]["n"]
    assert server.revert_price([n]) == [{"bet": n, "asp": price.asp(1.0, 0.2)}]
    assert patched[0][0] == "HOME" and patched[0][1][0]["value"][0]["our_price"][0]["schedule"][0]["value_with_tax"] == price.asp(1.0, 0.2)
    assert saved(path)[0]["kg"] == 0.2 and "Nayaglobal" in saved(path)[0]["checks"][-1]
    assert "no price override" in server.revert_price([n + 1])[0]["refused"]


def test_list_bet_can_price_on_volumetric_weight(store):
    path, sent = store
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "sells")
    assert server.list_bet("V1", DRAFT | {"package_cm": [20, 10, 10], "weight_source": "size table"})["state"] == "live"
    bet = saved(path)[0]
    assert bet["kg"] == 0.4 and bet["asp"] == price.asp(1.0, 0.4) and "volumetric, packed 20 x 10 x 10 cm" in bet["checks"][-1]


def test_add_photos_appends_to_a_live_listing(store, monkeypatch):
    path, sent = store
    patched = []
    monkeypatch.setattr(amazon, "patch_listing", lambda sku, pt, patches, preview=False: patched.append(patches) or {"status": "ACCEPTED", "issues": []})
    monkeypatch.setattr(amazon, "listing", lambda sku: {"summaries": [{"productType": "HOME"}], "attributes": {"main_product_image_locator": [{"media_location": "https://x/main.jpg"}], "other_product_image_locator_1": [{"media_location": "u1"}], "other_product_image_locator_2": [{"media_location": "u2"}]}})
    server.save_photo_verdict("V1", ["main.jpg", "size.jpg"], "clean")
    server.save_demand(["V1"], "sells")
    assert server.add_photos("V1", ["steps.jpg"], "x")["refused"] == "not live on Amazon"
    server.list_bet("V1", DRAFT)
    with bets.edit() as items:
        bets.update(items, "V1", asin="B1")
    assert server.add_photos("V1", ["steps.jpg"], "how it works") == {"images": 3, "updated": ["V1"]}
    assert [p["path"] for p in patched[-1]] == ["/attributes/main_product_image_locator", "/attributes/other_product_image_locator_1", "/attributes/other_product_image_locator_2"]
    assert saved(path)[0]["photos"][-1] == "steps.jpg" and "how it works" in saved(path)[0]["photo_notes"]
    with bets.edit() as items:
        bets.update(items, "V1", parent_sku="P1-P499", parent_from="V1")
    assert server.set_photos("V1", ["main.jpg"], "group photo dropped") == {"images": 1, "updated": ["V1", "P1-P499"]}
    assert [(p["op"], p["path"]) for p in patched[-1]][1:] == [("delete", "/attributes/other_product_image_locator_1"), ("delete", "/attributes/other_product_image_locator_2")]


def test_make_family_puts_a_parent_and_links_the_children(store, monkeypatch):
    path, _ = store
    with bets.edit() as items:
        for v, colour in (("V1", "Red"), ("V2", "Blue")):
            items.append({"n": len(items) + 1, "variant_id": v, "product_id": "P1", "asp": 499, "asin": "B" + v, "state": "live",
                          "photos": ["m.jpg"], "history": []})
    attrs = {"V1": {"item_name": [{"value": "Red box"}], "color": [{"value": "Red"}], "purchasable_offer": [1]},
             "V2": {"item_name": [{"value": "Blue box"}], "color": [{"value": "Blue"}]}}
    monkeypatch.setattr(amazon, "listing", lambda sku: {"summaries": [{"productType": "HOME"}], "attributes": attrs[sku]} if sku in attrs else None)
    put, patched = [], []
    monkeypatch.setattr(amazon, "put_listing", lambda sku, pt, a, preview=False, requirements="LISTING": put.append((sku, a, preview, requirements)) or {"status": "ACCEPTED", "issues": []})
    monkeypatch.setattr(amazon, "patch_listing", lambda sku, pt, p, preview=False: patched.append((sku, p)) or {"status": "ACCEPTED", "issues": []})
    out = server.make_family(["V1", "V2"], "V1", "BlueSailor Box")
    assert out["parent_sku"] == "P1-P499" and out["theme"] == "COLOR"
    sku, a, preview, req = put[-1]
    assert not preview and req == "LISTING_PRODUCT_ONLY" and "purchasable_offer" not in a and "color" not in a
    assert a["item_name"][0]["value"] == "BlueSailor Box" and a["parentage_level"][0]["value"] == "parent"
    assert {s for s, _ in patched} == {"V1", "V2"} and patched[0][1][1]["value"][0]["parent_sku"] == "P1-P499"
    assert {(b["parent_sku"], b["parent_from"]) for b in saved(path)} == {("P1-P499", "V1")}
    assert "refused" in server.make_family(["V1", "V2"], "V3", "x")
    assert server.make_family(["V1"], "V1", "x", theme="STYLE")["parent_sku"] == "P1-P499-2"  # V2 still holds the first


def test_next_batch_skips_avoided_terms_without_asking_keepa(tmp_path, monkeypatch):
    from harness import funnel, selection, sqp
    monkeypatch.setattr(sqp, "STATS", tmp_path)
    monkeypatch.setattr(selection, "FILE", tmp_path / "selection.json")
    (tmp_path / "selection.json").write_text(json.dumps({"min_orders_for_fast_share": 30, "max_fast_share": 0.5, "price_vs_paid": 1.3,
        "focus": [], "avoid": [{"kind": "Lights", "terms": ["fairy light"], "why": "fast delivery"}]}))
    monkeypatch.setattr(server, "LATEST", tmp_path / "latest.json")
    monkeypatch.setattr(keepa, "demand", lambda term: pytest.fail("Keepa asked about an avoided term"))
    monkeypatch.setattr(funnel, "next_batch", lambda q, size, min_variants, platform: [])
    r = server.next_batch(["warm fairy lights"], 10)
    assert r["skipped"] == {"warm fairy lights": "avoid list: Lights (fast delivery)"}


def test_photos_showing_brand_or_bulky_size_are_dropped():
    keep = {"id": "a", "check_logo": "Mori", "text": ["Size: 20*10*5cm"]}
    branded = {"id": "b", "check_logo": "DADAGOU", "text": ["DaDaGou"]}
    bulky = {"id": "c", "check_logo": "", "text": ["Size:61*40*9cm"]}
    band = {"id": "d", "check_logo": "", "text": ["600*50*0.9"]}  # OCR lost the mm
    kept, dropped = server._drop_branded([keep, branded, bulky, band])
    assert kept == [keep, band] and dropped == {"brand_on_photos": ["b"], "size_on_photos_over_2kg": ["c"]}


def test_protected_brand_read_off_photos_drops_the_product():
    kept, dropped = server._drop_branded([{"id": "a", "check_logo": "", "text": ["drew"]}, {"id": "b", "check_logo": "", "text": ["Soft fleece"]}])
    assert [v["id"] for v in kept] == ["b"] and dropped["brand_on_photos"] == ["a"]


def test_list_bet_lowers_the_price_on_a_photo_weight_and_reprice_changes_a_live_bet(store, monkeypatch):
    path, sent = store
    patched = []
    monkeypatch.setattr(amazon, "patch_listing", lambda sku, pt, patches, preview=False: patched.append(patches) or {"status": "ACCEPTED", "issues": []})
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "sells")
    server.list_bet("V1", DRAFT | {"weight_g": 100, "weight_source": "size table"})
    bet = saved(path)[0]
    assert (bet["kg"], bet["asp"], bet["supplier_kg"]) == (0.1, price.asp(1.0, 0.1), 0.2)
    assert server.reprice([bet["n"]], 150, "size table") == [{"bet": bet["n"], "asp": price.asp(1.0, 0.15)}]
    assert saved(path)[0]["kg"] == 0.15 and saved(path)[0]["supplier_kg"] == 0.2 and "size table" in saved(path)[0]["checks"][-1]


def test_a_weight_without_its_source_is_refused(store):
    server.save_photo_verdict("V1", ["main.jpg"], "clean")
    server.save_demand(["V1"], "sells")
    assert "weight_source" in server.list_bet("V1", DRAFT | {"weight_g": 100})["refused"]
    assert "weight_source" in server.list_bet("V1", DRAFT | {"package_cm": [20, 10, 10]})["refused"]
    assert "refused" in server.reprice([1], 100, " ")[0]


def test_n_pack_is_its_own_sku_priced_and_drawn_for_n_units(store, tmp_path, monkeypatch):
    cloud, sent = store
    unit = {"id": "V1", "product_id": "P1", "title": "Box", "asp": 499, "kg": 0.2, "weight_kg": 0.2, "price": {"amount": 1.0}, "category": {}}
    monkeypatch.setattr(server, "_variant", REAL_VARIANT)
    monkeypatch.setattr(server, "_kept", lambda: [unit])
    pack = server._variant("V1-3PK")
    assert (pack["id"], pack["unit_id"], pack["pack"], pack["kg"], pack["weight_kg"]) == ("V1-3PK", "V1", 3, 0.6, pytest.approx(0.6))
    assert pack["asp"] == price.asp(3.0, 0.6) < 3 * price.asp(1.0, 0.2)
    assert server._variant("V1") == unit
    a = amazon.listing_attributes("V1-3PK", DRAFT | {"weight_g": 600}, "B", pack["asp"], ["u"])
    assert a["number_of_items"][0]["value"] == 3 and a["unit_count"][0]["value"] == 3


def test_n_pack_lists_under_its_own_sku_and_never_overwrites(store, monkeypatch):
    cloud, sent = store
    unit = {"id": "V1", "product_id": "P1", "title": "Box", "asp": 499, "kg": 0.2, "price": {"amount": 1.0}, "category": {}}
    monkeypatch.setattr(server, "_variant", REAL_VARIANT)
    monkeypatch.setattr(server, "_kept", lambda: [unit])
    asked = []
    monkeypatch.setattr(nayaglobal, "current", lambda p, v: asked.append(v) or {"id": v, "price": {"amount": 1.0}})
    server.save_photo_verdict("V1-3PK", ["main.jpg"], "clean")
    server.save_demand(["V1-3PK"], "packs of 3 sell")
    monkeypatch.setattr(amazon, "listing", lambda sku: {"sku": sku})
    assert "not overwriting" in server.list_bet("V1-3PK", DRAFT)["refused"]
    monkeypatch.setattr(amazon, "listing", lambda sku: None)
    assert server.list_bet("V1-3PK", DRAFT)["state"] == "live"
    bet = saved(cloud)[0]
    assert bet["sku"] == "V1-3PK" and bet["unit_id"] == "V1" and bet["asp"] == price.asp(3.0, 0.6)
    assert asked and set(asked) == {"V1"}


@pytest.mark.parametrize("n", [2, 3, 6])
def test_pack_main_passes_the_main_checks(tmp_path, n):
    photo = tmp_path / "one.jpg"
    im = Image.new("RGB", (1600, 1600), "white")
    ImageDraw.Draw(im).rectangle((300, 200, 1300, 1400), fill=(40, 90, 160))
    im.save(photo)
    out = server.drawn.pack_image(str(photo), n, photo)
    assert images.qa_main(out) == []


def test_a_variant_without_a_size_only_loses_its_size_image(monkeypatch):
    monkeypatch.setattr(server.images, "prep_once", lambda *a, **k: {})
    for kind in ("size", "box"):
        monkeypatch.setitem(server.BUILDERS, kind, lambda vid, kind=kind, **k: kind)
    template = {"images": [{"kind": "size", "photo": "{built_main}", "dims": "{dims}"}, {"kind": "box", "items": []}],
                "draft": {"title": "x"}, "photo_notes": "", "notes": ""}
    assert server._build("1", template, {"photo": "p", "dims": [1, 2]})["photos"][1:] == ["size", "box"]
    assert server._build("1", template, {"photo": "p"})["photos"][1:] == ["box"]
