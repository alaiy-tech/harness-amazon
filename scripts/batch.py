"""One batch from a script: source, packet per product, build, check, send, readback.

source <config.json>   config: {"terms": [...], "want": regex, "skip": regex, "variants": n, "per_product": n, "pages": n},
                       or "ids": [product ids already chosen] in place of terms, want and skip
photos <pid>           clean every variant's photos (Modal) and print them with one sheet per distinct set
build <pid> <spec>     spec: {"template": as build_product's, "variants": {id: values}} -> work/<pid>/drafts.json
check <pid>            Amazon preview of one draft per product type, plus our own gates
send <pid>...          list the drafts (list_feed from 100 up)
readback <pid>...      price, issues and status of what was sent
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import server
from harness import amazon, bets, chinese, claims, funnel, images, nayaglobal, price, run, store

WORK = ROOT / "runs/batch"
# words the rules' patterns misread on vehicle gear: an e-scooter seat cover is not mains powered, a helmet bag not a helmet
HARMLESS = re.compile(r"electric[- ]?(vehicle|car|bike|bicycle|scooter|motorcycle|motor)\w*|helmet[- ](bag|lock|hook|net|cover|liner|pad)\w*", re.I)


def folder(pid):
    (WORK / pid).mkdir(parents=True, exist_ok=True)
    return WORK / pid


def read(path):
    return json.loads(Path(path).read_text())


def write(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1))


def reject(v):
    title = v["title"]
    v["title"] = HARMLESS.sub(" ", title)
    try:
        why = funnel.reject(v)  # also sets kg and asp on v
        if why == "no weight":  # CLAUDE.md "No real weight": the reviewer estimates it, and the price follows the estimate
            real, v["weight_kg"] = v.get("weight_kg"), 0.001
            why = funnel.reject(v)  # the other checks
            v.update(weight_kg=real, kg=0, asp=0)
        return why
    finally:
        v["title"] = title


def free(sku):
    return amazon.listing(sku) is None


def packet(pid, kept):
    seen = {}
    for v in kept:
        seen.setdefault(v.get("image") or v["id"], v)
    shown = list(seen.values())[:16]
    firsts = [images.fetch(v)[0] for v in shown]
    gallery = images.fetch(kept[0])[:12]
    try:
        # img.alicdn.com is blocked here, and one blocked picture fails the whole download
        desc = images.description_photos(kept[0] | {"description": re.sub(r'src="https?://img\.alicdn[^"]*"', "", kept[0].get("description") or "")})
    except Exception as e:
        print(pid, "description photos failed:", repr(e)[:100])
        desc = []
    out = folder(pid)
    sheets = {"variants": images.sheet(firsts, out=out / "variants.jpg"), "gallery": images.sheet(gallery, out=out / "gallery.jpg"),
              "description": images.sheet(desc, out=out / "description.jpg") if desc else None}
    write(out / "packet.json", {
        "product_id": pid, "title": kept[0]["title"], "category": kept[0]["category"], "brand_field": kept[0].get("brand"),
        "attributes": kept[0]["attributes"], "bullet_points": kept[0]["bullet_points"], "sheets": sheets,
        "variant_sheet_order": [v["id"] for v in shown], "description_photos": desc,
        "variants": [{"id": v["id"], "options": v["options"], "weight_g": round((v.get("weight_kg") or 0) * 1000), "kg": v["kg"],
                      "asp": v["asp"], "dimensions": v.get("dimensions")} for v in kept]})


LEAFY = {"ARTIFICIAL_PLANT", "ARTIFICIAL_TREE", "ARTIFICIAL_FLOWER"}


def told_apart(found):
    # Nayaglobal gives some products no option names: a photo of its own then says which variant it is
    photos = [v.get("image") for v in found]
    return len(found) == 1 or (all(photos) and len(set(photos)) == len(photos))


def source(config):
    c = read(config)
    if why := run.check(sources=run.PLATFORMS):
        sys.exit(why)
    want, skip = re.compile(c.get("want", ""), re.I), re.compile(c.get("skip", "(?!)"), re.I)
    state = funnel._tried()
    tried, done = state["variants"], set(state["products"])
    have = {b["variant_id"] for b in bets.load()}
    found_rows = {i: (c.get("term", "chosen"), "") for i in c.get("ids", []) if i not in done and not (WORK / i / "packet.json").exists()}
    for term in c.get("terms", []):  # one search at a time: several at once take minutes each
        for page in range(1, c.get("pages", 2) + 1):
            try:
                products, more = nayaglobal.search(term, page, run.platform())
            except Exception as e:
                print("search failed:", term, repr(e)[:150], flush=True)
                break
            for row in products:
                pid = row["id"]
                if pid not in done and not (WORK / pid / "packet.json").exists() and want.search(row["title"]) and not skip.search(row["title"]):
                    found_rows.setdefault(pid, (term, row["title"]))
            if not more:
                break
        print("searched", term, "candidates", len(found_rows), flush=True)
    total, made = [0], []

    def one(item):
        pid, (term, title) = item
        if total[0] >= c["variants"] or not claims.claim([pid])["mine"]:
            return
        try:
            found = nayaglobal.variants(pid)
            fresh, why = [], {}
            named = told_apart(found)
            for v in found:
                if v["id"] in tried or v["id"] in have:
                    why["tried"] = why.get("tried", 0) + 1
                elif r := reject(v):
                    why[r] = why.get(r, 0) + 1
                elif v["asp"] > c.get("max_asp", price.MAX_ASP):
                    why["over the term's price line"] = why.get("over the term's price line", 0) + 1
                elif named or any(v["options"].values()):
                    fresh.append(v)
                else:
                    why["no option names"] = why.get("no option names", 0) + 1
            fresh = fresh[:c.get("per_product", 60)]
            with ThreadPoolExecutor(4) as pool:
                kept = [v for v, ok in zip(fresh, pool.map(free, [v["id"] for v in fresh])) if ok]
            if not kept:
                print(pid, "nothing", why, f"taken on Amazon {len(fresh)}", flush=True)
                return
            for v in kept:
                v |= {"term": term, "weight_doubt": v["weight_kg"] == 0.05, "check_logo": funnel.supplier_brand(v)}
            packet(pid, kept)
        except Exception as e:  # one broken product must not stop the sourcing
            print(pid, "failed:", repr(e)[:200], flush=True)
            return
        with bets.locked():
            known = {v["id"]: v for v in server._kept()} | {v["id"]: v for v in kept}
            server.LATEST.write_text(json.dumps({"kept": list(known.values())}, ensure_ascii=False))
            total[0] += len(kept)
        made.append(pid)
        store.merge("tried", {"variants": {v["id"]: "sent" for v in kept}})
        print(pid, len(kept), f"Rs {min(v['asp'] for v in kept)}-{max(v['asp'] for v in kept)}", kept[0]["title"][:90], flush=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, found_rows.items()))
    print("products", len(made), "variants", total[0])


def photos(pid):
    ids = [v["id"] for v in read(WORK / pid / "packet.json")["variants"]]
    done = server._with_photos([server._variant(i) for i in ids])
    sheets = {}
    for v in done:
        if v["sheet"]:
            key = tuple(Path(p).read_bytes() for p in v["photos"][1:])
            sheets.setdefault(key, v["id"])
    write(WORK / pid / "photos.json", done)
    for v in done:
        print(json.dumps({k: v[k] for k in ("id", "options", "photos", "already_white", "dropped", "recoloured")}, ensure_ascii=False))
    print("sheets to look at:", [str(images.WORK / i / "sheet.jpg") for i in sheets.values()])
    print("text read off the photos:", list(dict.fromkeys(t for v in done for t in v["text"]))[:120])


def build(pid, spec):
    s = read(spec)
    drafts, failed = {}, {}

    def one(vid):
        try:
            built = server._build(vid, s["template"], s["variants"][vid])
            leafy = s["template"]["draft"].get("product_type") in LEAFY  # foliage has a ragged outline by nature
            if issues := [i for i in images.qa_main(built["photos"][0]) if not (leafy and i == "ragged_edge")]:
                return "main image: " + ", ".join(issues)
            if len(set(built["photos"])) < server.MIN_LIST_PHOTOS:
                return "fewer than 3 images"
            return built
        except Exception as e:
            return repr(e)[:300]
    with ThreadPoolExecutor(4) as pool:
        for vid, built in zip(s["variants"], pool.map(one, s["variants"])):
            (failed if isinstance(built, str) else drafts)[vid] = built
    out = folder(pid)
    seen = {}
    for vid, d in drafts.items():
        for p in d["photos"]:
            seen.setdefault(Path(p).read_bytes(), (vid, p))
    shown = sorted(seen.values(), key=lambda x: Path(x[1]).name != "main.jpg")
    for old in out.glob("built*.jpg"):
        old.unlink()
    tiles = {}
    for i in range(0, len(shown), server.PER_SHEET):
        part = shown[i:i + server.PER_SHEET]
        sheet = images.sheet([p for _, p in part], out=out / f"built{i // server.PER_SHEET + 1}.jpg")
        tiles[sheet] = [f"{vid} {Path(p).name}" for vid, p in part]
        print(sheet, tiles[sheet])
    write(out / "built.json", tiles)  # which variant each tile is from: the sheet shows only the file name
    write(out / "drafts.json", drafts)
    print("built", len(drafts), "failed", json.dumps(failed, ensure_ascii=False))
    return drafts, failed


def drafts_of(pids):
    return {v: d for p in pids for v, d in read(WORK / p / "drafts.json").items()}


def check(pid, previewed=()):
    # previewed: product types Amazon's preview already passed in this run (the send previews each product again)
    drafts = drafts_of([pid])
    done, found = set(), {}
    for vid, d in drafts.items():
        problems = []
        if not 900 <= len(d["description"]) <= 1100:
            problems.append(f"description {len(d['description'])} characters")
        if len(d["title"]) > 150 or len(d["keywords"].encode()) >= 250 or len(d["bullets"]) != 5 or any(len(b) > 150 for b in d["bullets"]):
            problems.append("title over 150, search terms 250+ bytes, or bullets not 5 of up to 150")
        if why := server._unclean(d["photos"], d):
            problems.append(why)
        if d["product_type"] not in done:
            done.add(d["product_type"])
            v = server._variant(vid)
            if d.get("weight_g") and d.get("weight_source"):  # the listing is priced on the draft's weight (server._prepare)
                v = v | {"kg": d["weight_g"] / 1000, "asp": price.asp(v["price"]["amount"], d["weight_g"] / 1000)}
            attributes = amazon.listing_attributes(vid, {"weight_g": round(v["kg"] * 1000)} | d, d["brand"], v["asp"], ["u"])
            if gaps := amazon.missing(d["product_type"], attributes):
                problems.append(f"missing attributes: {gaps}")
            elif d["product_type"] not in previewed:
                url = images.upload(d["photos"])
                attributes = amazon.listing_attributes(vid, {"weight_g": round(v["kg"] * 1000)} | d, d["brand"], v["asp"], url)
                problems += [f"{e.get('code')} {e.get('message')}" for e in amazon.errors(amazon.put_listing(vid, d["product_type"], attributes, preview=True))]
        if problems:
            found[vid] = problems
            print(vid, problems)
    print("checked", len(drafts))
    return found


def holdable(d):
    # batch 14: BlueSailor is only for bags (a listing's brand can't be changed later); other bike items wait for the user
    return d.get("batch") == "14" and d.get("brand") == "BlueSailor" and not re.search(r"\bbags?\b|pouch", d["title"], re.I)


def send(pids):
    drafts = drafts_of(pids)
    if held := [v for v, d in drafts.items() if holdable(d)]:
        print("held for the brand decision", len(held), held)
        drafts = {v: d for v, d in drafts.items() if v not in held}
    name = f"batch {next(iter(drafts.values()))['batch']}"
    if len(drafts) >= 100:
        out = server.list_feed(drafts, run_name=name)
        results = out.get("results", out)
        print("codes", out.get("codes"), "feeds", out.get("feeds"))
    else:
        results = server.list_bets(drafts, run_name=name)
    write(WORK / f"sent-{'-'.join(pids)[:60]}.json", results)
    bad = {v: r for v, r in results.items() if r.get("state") != "live" or r.get("errors")}
    print("live", len(results) - len(bad), "of", len(drafts))
    print("not live", json.dumps(bad, ensure_ascii=False)[:4000])


def readback(pids):
    drafts = drafts_of(pids)
    known = {b["variant_id"]: b for b in bets.load() if b["variant_id"] in drafts and b.get("state") == "live"}

    def one(vid):
        item = amazon.listing(vid)
        if not item:
            return vid, "not there yet"
        summary = (item.get("summaries") or [{}])[0]
        offer = (item.get("offers") or [{}])[0].get("price", {}).get("amount")
        issues = [f"{i.get('code')} {i.get('message')[:120]}" for i in item.get("issues", []) if i.get("severity") == "ERROR"]
        wrong = [] if offer is None or round(float(offer)) == known[vid]["asp"] else [f"price {offer} not {known[vid]['asp']}"]
        return vid, {"asin": summary.get("asin"), "status": summary.get("status"), "type": summary.get("productType"), "problems": issues + wrong}
    with ThreadPoolExecutor(4) as pool:
        out = dict(pool.map(one, known))
    held = [v for v, r in out.items() if isinstance(r, dict) and any("100521" in p for p in r["problems"])]
    for v, r in out.items():
        if not isinstance(r, dict) or r["problems"] or not r["asin"]:
            print(v, r)
    print("sent live", len(known), "with ASIN", sum(isinstance(r, dict) and bool(r["asin"]) for r in out.values()),
          "held", len(held), "products held", len({known[v]["product_id"] for v in held}))


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command in ("send", "readback"):
        {"send": send, "readback": readback}[command](args)
    else:
        {"source": source, "photos": photos, "build": build, "check": check}[command](*args)
