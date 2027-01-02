"""A batch run unattended: Claude sessions only supervise. Every step's result is on disk, so a killed run goes on where it stopped.

run <batch>... [--reviewer both|claude|openrouter] [--workers 3] [--group 100]   work through the batches' terms (rules/factory.json)
status [<batch>...]     one JSON line per batch: what a supervisor reads
queue [<batch>]         claude reviewer: the next review tasks, one JSON line each, never more out at once than rules/factory.json
                        allows ("claude": {"day": 2, "night": 5}, India time); a task is handed out again after 20 minutes
sample <batch> [n]      n sent products for a second look (Sonnet, 20 a batch)
resume <batch>          clear a stop, after a person has looked at why

A product moves: sourced -> photographed -> (spec.json) specced -> built and checked -> (verdict.json) ready -> sent -> done,
or dropped / held. Its folder runs/batch/<pid>/ holds state.json and the files of each step.
The model steps come from --reviewer: "openrouter" calls harness.review.spec(pid) and .verdict(pid); "claude" waits for a
subagent to write spec.json / verdict.json (scripts/factory_brief.md); "both" (the default) waits for Claude while a
supervisor is taking tasks with `queue`, and goes to OpenRouter by itself when nobody has for 10 minutes (the usage limit),
and back when `queue` is called again. A spec with "doubt" always waits for Claude.
"""
import json
import os
import random
import re
import resource
import shutil
import statistics
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import batch as steps
import cv2
import numpy as np
import server
from PIL import Image, ImageDraw
from harness import amazon, bets, chinese, claims, images, nayaglobal, price, remote

WORK = steps.WORK
META = WORK / "_factory"
QUEUE = WORK / "_queue"
HOLD_SENDS = META / "hold_sends"  # while this file is there nothing is sent to Amazon
CONFIG = ROOT / "rules/factory.json"
BRIEF = ROOT / "scripts/factory_brief.md"
NEEDED = ROOT / "rules/needed_attributes.json"  # product type: fields Amazon turned out to need
LEDGERS = ROOT / "runs"
THEMES = json.loads((ROOT / "rules/batches.json").read_text())
HOLD = "100521"
SIZES = {"xs": "x_s", "s": "s", "m": "m", "l": "l", "xl": "x_l"} | {k: f"{n}x_l" for n in range(2, 7) for k in (f"{n}xl", f"{n}x", "x" * n + "l")}
HATS = [("bucket", "bucket_hat"), ("fisherman", "bucket_hat"), ("cowboy", "cowboy_hat"), ("baseball", "baseball_cap"), ("beanie", "beanie"), ("newsboy", "newsboy_cap"), ("fedora", "fedora")]
OPEN = ("sourced", "photographed", "specced", "checked")  # stages before ready: a worker moves these on
AHEAD = 30          # products in work before more are sourced: reviewers are the slow part, and claims last 12 hours
TAKE = 6            # products read from Nayaglobal per sourcing round
FIXES = 2           # times a product goes back to the reviewer with our gate's or Amazon's complaints
HANDED = 20 * 60    # a review task nobody answered is handed out again
ASKED = None        # set per test; else the time `queue` was last called
NOBODY = 10 * 60    # with reviewer "both": no `queue` call for this long means Claude is at its limit
READBACK_AFTER = 5 * 60
READBACK_EVERY = 10 * 60
HELD_EVERY = 3600
NOT_BUYABLE_AFTER = 24 * 3600
SENDS = 4  # feeds waiting for Amazon's report at once
MISSING_AFTER = 3 * 3600
MAX_WAIT = 15 * 60  # ready drafts go even when the group is not full
TEXT_PROBLEM = re.compile(r"^(description|title over|missing attributes|\d{3,})")
_build = threading.Semaphore(1)  # background removal runs here, in memory: one product at a time (each uses 4 threads)
_files = threading.Lock()


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def mended(path):
    # reviewers sometimes close the template one bracket short: put it back, or set the file aside so the task goes out again
    try:
        text = Path(path).read_text()
        json.loads(text)
    except OSError:
        return
    except ValueError:
        text = re.sub(r',(\s*"(?:shared|variants)"\s*:)', r"},\1", text, count=1)
        try:
            Path(path).write_text(json.dumps(json.loads(text), ensure_ascii=False))
        except ValueError:
            if time.time() - Path(path).stat().st_mtime > 60:  # younger may still be being written
                Path(path).rename(Path(path).with_suffix(".bad.json"))


def write(path, data):
    # whole or not at all: a run can be killed at any moment
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}")
    part.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    part.replace(path)


def log(*words):
    print(time.strftime("%H:%M:%S"), *words, flush=True)


# ---- what is on disk

def state(pid):
    return read(WORK / pid / "state.json")


def save(s):
    write(WORK / s["pid"] / "state.json", s)


def move(s, stage, **more):
    if stage == "dropped" and (passed := read(WORK / s["pid"] / "passed.json")):  # the rebuild failed: what had passed still goes
        (WORK / s["pid"] / "passed.json").unlink()
        write(WORK / s["pid"] / "drafts.json", passed)
        for vid in passed:
            s["variants"][vid] = {"s": "ok"}
        stage, more = "ready", {}
    s.update(stage=stage, **more)
    s["at"][stage] = int(time.time())
    save(s)
    log(s["batch"], s["pid"], stage, more.get("why", ""))


def products(batch):
    found = (read(p) for p in WORK.glob("*/state.json"))
    return [s for s in found if s and s["batch"] == batch]


def meta(batch):
    return {"batch": batch, "terms": {}, "skip": [], "codes": {}, "previewed": [], "examples": {}, "stopped": None, "supply": "",
            "started": int(time.time())} | (read(META / f"{batch}.json") or {})


def edit_meta(batch, change):
    with _files:
        m = meta(batch)
        change(m)
        write(META / f"{batch}.json", m)
        return m


def config(batch):
    c = (read(CONFIG) or {}).get(batch)
    if not c or not c.get("terms"):
        sys.exit(f"rules/factory.json has no terms for batch {batch}")
    return {"wide": [], "want": "", "skip": "(?!)", "per_product": 40, "pages": 6, "target": 1500} | c


def stop(batch, why):
    edit_meta(batch, lambda m: m.update(stopped=m["stopped"] or f"{time.strftime('%d %b %H:%M')} {why}"))
    log(batch, "STOPPED:", why)


def count(s, *kinds):
    return sum(v["s"] in kinds for v in s["variants"].values())


def drop(s, vids, why):
    for vid in vids:
        s["variants"][vid] = {"s": "dropped", "why": why}


def left(s):
    # variants still to be listed
    return [vid for vid, v in s["variants"].items() if v["s"] in ("new", "ok")]


# ---- the model steps

def shape_of(prop):
    # how one attribute is written in a draft's extra, from Amazon's schema
    fields = prop.get("items", {}).get("properties", {})
    one = {}
    for name, f in fields.items():
        if name == "marketplace_id":
            continue
        if name == "language_tag":
            one[name] = "en_IN"
        elif f.get("properties"):
            one[name] = {k: (x.get("enum") or ["number" if x.get("type") == "number" else "text"])[0] if k != "unit" else
                         next((u for u in x.get("enum", []) if u in ("centimeters", "grams", "milliliters")), (x.get("enum") or ["?"])[0])
                         for k, x in f["properties"].items()}
        else:
            options = f.get("enum") or [e for a in f.get("anyOf", []) for e in a.get("enum", [])]
            one[name] = ("one of: " if len(options) <= 40 else "text, e.g. ") + ", ".join(map(str, options[:40])) if options else "text"
    return [one]


def attributes_of(name):
    props = amazon._schema(name)["properties"]
    return {a: shape_of(props[a]) for a in server.required_attributes(name) if a not in ("merchant_shipping_group", "model_name") and a in props}


def product_types(batch, term, title=""):
    # Amazon's product types, each with the attributes a draft's extra must carry: its own pick for this title first,
    # then those of the term, asked once per term
    ask = lambda **q: [f["name"] for f in amazon.call("GET", "/definitions/2020-09-01/productTypes", q)["productTypes"]]
    known = meta(batch).get("types", {}).get(term)
    if known is None:
        known = {name: attributes_of(name) for name in ask(keywords=term)[:3] or ["HOME"]}
        edit_meta(batch, lambda m: m.setdefault("types", {}).update({term: known}))
    refused = (read(CONFIG) or {}).get("avoid_types", [])  # types that asked for a barcode
    best = [n for n in ask(itemName=title[:150]) if n not in refused][:1] if title else []
    return {name: known.get(name) or attributes_of(name) for name in best} | known


def with_needed(types, passed=()):
    # fields Amazon asked for only once the other values were in: learned from every theme's refusals, for these types and those that passed here
    out = {k: dict(v) for k, v in types.items()}
    for name, fields in (read(NEEDED) or {}).items():
        if name in types or name in passed:
            props = amazon._schema(name)["properties"]
            out.setdefault(name, {}).update({a: shape_of(props[a]) for a in fields if a in props and a not in out.get(name, {})})
    return out


def learn_needed(ptype, problems):
    found = {a for lack in re.findall(r"missing attributes: \[(.*?)\]", json.dumps(problems, ensure_ascii=False)) for a in re.findall(r"'([a-z_]+)'", lack)}
    known = read(NEEDED) or {}
    if ptype and found - set(known.get(ptype, [])):
        write(NEEDED, dict(sorted((known | {ptype: sorted(found | set(known.get(ptype, [])))}).items())))


_sold = {"at": 0, "titles": []}


def already_sold(title, n=25):
    # our live listings most like this product, for the reviewer to spot a duplicate (R86)
    if time.time() - _sold["at"] > 1800:
        _sold.update(titles=sorted({b["listed_title"] for b in bets.load() if b.get("listed_title") and b.get("state") in ("live", "winning")}), at=time.time())
    words = lambda t: set(re.findall(r"[a-z]{4,}", t.lower()))
    mine = words(title)
    near = sorted(((len(mine & words(t)), t) for t in _sold["titles"]), reverse=True)[:n]
    return [t for score, t in near if score >= 2]


GUESSED = re.compile(r"(dimension|dims|size|height|width|length)[^;.]*estimat|estimated? (dimension|dims|size)", re.I)


def size_guessed(check):
    # an estimated weight or thickness says nothing about the length and width drawn
    if GUESSED.search(str(check or "")):
        return True
    apart = ("weight", "thickness", "volume", "litre", "depth", "capacity")
    return any("estimat" in part and not any(w in part for w in apart) for part in re.split(r"[;.](?!\d)", str(check or "").lower()))


def ruled_sheets(photos, folder, per=9, tile=520):
    # the usable photos big enough to judge, with tenths marked on the edges so a crop can be read off: 9 photos for one image's tokens
    out = []
    for start in range(0, min(len(photos), 45), per):
        part = photos[start:start + per]
        page = Image.new("RGB", (3 * tile, (len(part) + 2) // 3 * tile), "white")
        draw = ImageDraw.Draw(page)
        for n, p in enumerate(part):
            x, y = n % 3 * tile, n // 3 * tile
            im = Image.open(p).convert("RGB")
            cut = images.touches_edge(im)
            im.thumbnail((tile - 34, tile - 34))
            page.paste(im, (x + 26, y + 26))
            draw.text((x + 26, y + 1), Path(p).name + ("  TOUCHES THE EDGE: not for a main" if cut else ""), fill="red")
            for k in range(11):
                draw.text((x + 22 + k * im.width // 10, y + 13), str(k), fill="blue")
                draw.text((x + 10, y + 20 + k * im.height // 10), str(k), fill="blue")
        out.append(str(folder / f"photos{start // per + 1}.jpg"))
        page.save(out[-1], quality=88)
    return out


def full_paths(x, names):
    if isinstance(x, dict):
        return {k: full_paths(v, names) for k, v in x.items()}
    return [full_paths(v, names) for v in x] if isinstance(x, list) else names.get(x, x) if isinstance(x, str) else x


def merged(spec, photos=()):
    """Values several variants share are written once under `shared` and named in a variant's `use`; photos may go by file name."""
    spec = full_paths(spec, {Path(p).name: p for p in photos})
    shared = (spec or {}).get("shared") or {}
    plain = {k: x for k, x in shared.items() if not isinstance(x, dict)}  # written straight under `shared`: meant for every variant
    for vid, v in ((spec or {}).get("variants") or {}).items():
        names = v.pop("use", [])
        base = {k: x for name in ([names] if isinstance(names, str) else names) for k, x in (shared.get(name) if isinstance(shared.get(name), dict) else {}).items()}
        spec["variants"][vid] = plain | base | v
    return spread(spec)


def spread(spec):
    """A reviewer may give each design its own images ("images": "{imgs}" or ["{size_img}", ...]): written out as one template
    whose differing values are the variants' own."""
    images, variants = ((spec or {}).get("template") or {}).get("images"), list(((spec or {}).get("variants") or {}).values())
    name = lambda x: x.strip("{}") if isinstance(x, str) else None
    if not variants or not (name(images) or isinstance(images, list) and any(map(name, images))):
        return spec
    if name(images):
        lists = [v.pop(name(images), None) or [] for v in variants]
        images = [[one[n] for one in lists] for n in range(min(map(len, lists)))]
    else:
        images = [[v.pop(name(i), None) for v in variants] if name(i) else i for i in images]
    out = []
    for n, each in enumerate(images):
        if isinstance(each, dict):
            out.append(each)
        elif all(isinstance(i, dict) and i.get("kind") == each[0].get("kind") for i in each):
            one = {}
            for k in {k: 1 for i in each for k in i}:
                values = [i.get(k) for i in each]
                same = all(x == values[0] for x in values)
                one[k] = values[0] if same else f"{{img{n}_{k}}}"
                for v, x in zip(variants, values):
                    v.update({} if same else {f"img{n}_{k}": x})
            out.append(one)
    spec["template"]["images"] = out
    return spec


def short_list(variants, ids, facts=()):
    """photos.json without its repeats: what all variants share is written once. facts: the packet's variants, for weight and price."""
    facts = {v["id"]: {k: v[k] for k in ("weight_g", "asp", "dimensions") if v.get(k) is not None} for v in facts}
    variants = [v for v in variants if v["id"] in ids]
    shared = {}
    for k in ("photos", "text"):
        lists = [v.get(k) or [] for v in variants]
        shared[k] = [x for x in dict.fromkeys(lists[0] if lists else []) if len(lists) > 1 and all(x in l for l in lists)]
    name = lambda paths: [Path(p).name for p in paths]
    used = {p for v in variants for p in v["photos"]}
    marked = lambda k: sorted(name({str(p) for v in variants for p in v.get(k) or []} & used))
    # its first photo is its own even when the gallery holds it too, unless 01.jpg was dropped and the list starts with the gallery
    own = lambda v: v["photos"][0] if len(variants) > 1 and v["photos"] and not any(Path(d["photo"]).name == "01.jpg" for d in v.get("dropped") or []) else None
    logos = sorted({v["check_logo"] for v in variants if v.get("check_logo")})  # the supplier's name: a photo showing it can't be used
    return {"photos_every_variant_has": name(shared["photos"]), "text_on_every_variant": shared["text"], "check_logo": logos,
            "already_white": marked("already_white"), "translated": marked("translated"), "recoloured": marked("recoloured"),
            "variants": [{k: x for k, x in ({
                "id": v["id"], "options": v.get("options"), "own_photos": name(p for p in dict.fromkeys(v["photos"]) if p not in shared["photos"] or p == own(v)),
                "own_text": [t for t in v.get("text") or [] if t not in shared["text"]],
                "own_photo_dropped": next((d["why"] for d in v.get("dropped") or [] if Path(d["photo"]).name == "01.jpg"), None)}
                | facts.get(v["id"], {})).items() if x or k == "options"} for v in variants]}


def ticket(s, kind, **more):
    # for the claude reviewer; `queue` hands these out
    m = meta(s["batch"])
    folder = WORK / s["pid"]
    if kind == "spec":
        packet = read(folder / "packet.json")
        short = short_list(read(folder / "photos.json"), left(s), packet["variants"])
        write(folder / "product.json", {k: packet.get(k) for k in ("title", "category", "attributes", "bullet_points")} | short)
        path = {Path(p).name: p for v in read(folder / "photos.json") for p in v["photos"]}
        usable = dict.fromkeys([*[p for v in short["variants"] for p in v.get("own_photos", [])], *short["photos_every_variant_has"]])
        sheets = ruled_sheets([path[p] for p in usable if Path(path[p]).exists()], folder)
        write(folder / "hints.json", {
            "batch": s["batch"], "theme": THEMES[s["batch"]], "term": s["term"], "variants_to_list": left(s),
            "theme_leaves_out": config(s["batch"])["skip"],
            "we_already_sell": already_sold((packet.get("title") or "") + " " + s["term"]),
            "sheets": [*sheets, *[x for x in [packet["sheets"].get("description")] if x]],
            "product_types": with_needed(product_types(s["batch"], s["term"], packet.get("title", "")), m["examples"]), "attributes_that_passed": m["examples"],
            "amazon_fixes": [{"code": k.split(" ")[0], "product_type": k.split(" ")[-1], "message": c["message"]}
                             for k, c in m["codes"].items() if not k.startswith(HOLD)]})
    write(QUEUE / f"{kind}-{s['pid']}.json", {"kind": kind, "pid": s["pid"], "batch": s["batch"], "brief": str(BRIEF), "folder": str(folder),
                                               "write": str(folder / f"{kind}.json"), "model": "sonnet" if more.get("doubt") else "haiku"} | more)


def answer(s, kind, reviewer):
    """The reviewer's spec or verdict, or None while it is still to come."""
    folder, task = WORK / s["pid"], QUEUE / f"{kind}-{s['pid']}.json"
    mended(folder / f"{kind}.json")
    got = read(folder / f"{kind}.json")
    waiting = read(task)
    alone = reviewer == "both" and not (waiting or {}).get("doubt") and time.time() - asked() > NOBODY and time.time() - s["at"][s["stage"]] > NOBODY
    if got is None and (alone or (reviewer == "openrouter" and not (waiting or {}).get("doubt"))):  # a doubt waits for Claude
        try:
            from harness import review
        except ImportError:  # no OpenRouter reviewer here: Claude's queue is all there is
            if not waiting:
                ticket(s, kind)
            return None
        ticket(s, kind, via="openrouter")  # writes the hints the reviewer reads; `queue` leaves these alone
        got = getattr(review, kind)(s["pid"]) or read(folder / f"{kind}.json")
        if not isinstance(got, dict):
            raise RuntimeError(f"review.{kind} gave nothing")
        s["usd"] = round(s.get("usd", 0) + (got.get("usd") or 0), 5)
        write(folder / f"{kind}.json", got)
    elif got is None and not waiting:
        ticket(s, kind)
    if got is None:
        return None
    if got.get("doubt") and not (read(task) or {}).get("doubt"):  # the first reviewer is unsure: Sonnet looks, with its draft to start from
        (folder / f"{kind}.json").replace(folder / f"{kind}.draft.json")
        ticket(s, kind, doubt=str(got["doubt"]), draft=str(folder / f"{kind}.draft.json"))
        save(s)
        return None
    task.unlink(missing_ok=True)
    return got


def asked():
    return ASKED if ASKED is not None else (read(QUEUE / "_asked.json") or {}).get("at", 0)


def again(s, problems):
    """Back to the reviewer with what was wrong; False when it has been back often enough."""
    if s["fixes"] >= FIXES:
        return False
    folder = WORK / s["pid"]
    s["fixes"] += 1
    old = folder / f"spec.{s['fixes']}.json"
    learn_needed((((read(folder / "spec.json") or {}).get("template") or {}).get("draft") or {}).get("product_type"), problems)
    if (folder / "spec.json").exists():
        (folder / "spec.json").replace(old)
    for name in ("verdict.json", "drafts.json"):
        (folder / name).unlink(missing_ok=True)
    write(folder / "fix.json", {"problems": problems, "previous_spec": str(old), "only_variants": left(s),
                                "do": "copy the previous spec, change only what these problems need, write spec.json"})
    for vid in left(s):
        s["variants"][vid] = {"s": "new"}
    move(s, "photographed", why=f"fix {s['fixes']}: {json.dumps(problems, ensure_ascii=False)[:300]}")
    return True


# ---- one product, up to ready

def corrected(s):
    """mine.json is a spec put right by hand: used between two steps, so a step already running can't write over it."""
    folder = WORK / s["pid"]
    if s["stage"] not in ("photographed", "specced", "checked") or not (mine := read(folder / "mine.json")):
        return
    revive = mine.pop("revive", [])  # dropped by mistake: only ids named here come back
    mine = merged(mine, {p for v in read(folder / "photos.json") or [] for p in v["photos"]})
    if lacking := [vid for vid, v in mine["variants"].items() if not v.get("photo")]:  # e.g. `shared` taken out before it was merged
        (folder / "mine.json").rename(folder / "mine.bad.json")
        return log(s["batch"], s["pid"], "mine.json ignored, variants without a photo:", lacking[:3])
    mine["template"] = {"photo_notes": "built by the factory from the supplier's own photos", "notes": f"Batch {s['batch']} {THEMES.get(s['batch'])}"} | mine["template"]
    if mine["template"].get("draft", {}).get("title"):
        complete(s, mine)
    write(folder / "spec.json", mine)
    for name in ("mine.json", "fix.json", "verdict.json"):
        (folder / name).unlink(missing_ok=True)
    for vid in mine["variants"]:  # what only failed to build gets another try; what a reviewer dropped stays out
        if vid in revive or str((s["variants"].get(vid) or {}).get("why", "")).startswith("build"):
            s["variants"][vid] = {"s": "new"}
    for vid in [v for v in left(s) if v not in mine["variants"]]:
        drop(s, [vid], str((mine.get("dropped") or {}).get(vid, "left out by hand"))[:150])
    move(s, "specced", why="spec corrected by hand")


def advance(pid, reviewer):
    s = state(pid)
    try:
        while s["stage"] in OPEN and (corrected(s) or True) and STEP[s["stage"]](s, reviewer):
            pass
    except remote.OverLimit as e:
        stop(s["batch"], f"photo spend limit: {e}")
    except Exception as e:
        if "Bets store failed" in str(e) or "review spend cap" in str(e):
            return stop(s["batch"], str(e)[:300])
        s["errors"] = s.get("errors", 0) + 1
        log(s["batch"], pid, s["stage"], "failed:", repr(e)[:300])
        if s["errors"] >= 3:
            move(s, "dropped", why=f"{s['stage']} step failed 3 times: {repr(e)[:150]}")
        else:
            save(s)
    finally:
        if len(images._masks) > 150 or len(chinese._raw) > 3000:  # these only grow: 2.5 MB a mask
            images._masks.clear()
            chinese._raw.clear()


def shorter(title):
    # a few characters over 150 is not worth another review: words go from the end of the longest part between the bars
    parts = title.split(" | ")
    while 150 < len(" | ".join(parts)) <= 165 and len(parts) > 2:
        n = max(range(1, len(parts)), key=lambda i: len(parts[i]))
        words = parts[n].split(" ")[:-1]
        while words and words[-1].lower() in ("for", "and", "with", "of", "in", "to", "the", "a", "&"):
            words.pop()
        if len(words) < 2:
            break
        parts[n] = " ".join(words)
    return " | ".join(parts)


def photograph(s, reviewer):
    folder = WORK / s["pid"]
    # makers known to print their logo on the product: dropped before any photo work or review
    plain = lambda x: re.sub(r"[^a-z0-9]", "", str(x or "").lower())
    brand = plain((read(folder / "packet.json") or {}).get("brand_field"))
    if brand and brand in map(plain, (read(CONFIG) or {}).get("logo_brands", [])):
        return move(s, "dropped", why=f"maker prints its logo on the product: {brand}")
    # the theme's skip words may have grown since it was sourced: cleaning is the slow step
    if hit := re.search(config(s["batch"])["skip"], (read(folder / "packet.json") or {}).get("title") or "", re.I):
        return move(s, "dropped", why=f"theme leaves out: {hit.group()}")
    if (cover := read(folder / "cover.json") or {}).get("drop"):  # scripts/covers.py: seen on the cover sheet
        return move(s, "dropped", why=f"cover photos: {cover['drop']}")
    steps.photos(s["pid"])
    short = [v["id"] for v in read(folder / "photos.json") if not v["photos"]]  # 1 or 2 list with our drawn images
    drop(s, short, "no photo left after cleaning")
    # no option name and its own photo (the first) gone: nothing says which design it is, so no review is spent on it
    nameless = [v["id"] for v in read(folder / "photos.json") if not any((v.get("options") or {}).values())
                and any(Path(d["photo"]).name == "01.jpg" for d in v.get("dropped") or [])]
    drop(s, nameless, "no option name and its own photo was dropped")
    # variants the supplier's data can't tell apart (same options, other price): what ships is unknown, so none is listed
    options = Counter(json.dumps(v.get("options"), sort_keys=True) for v in read(folder / "photos.json"))
    drop(s, [v["id"] for v in read(folder / "photos.json") if v.get("options") and options[json.dumps(v["options"], sort_keys=True)] > 1],
         "same options as another variant: Nayaglobal does not say how they differ")
    if not left(s):
        return move(s, "dropped", why="no variant with a clean photo")
    move(s, "photographed")
    return True


def inside(box, crop):
    # figures the crop leaves out need no painting; a sliver at its edge is not on the product
    if not crop:
        return True
    w, h = min(box[2], crop[2]) - max(box[0], crop[0]), min(box[3], crop[3]) - max(box[1], crop[1])
    return w > 0 and h > 0 and w * h > 0.3 * (box[2] - box[0]) * (box[3] - box[1])


# sentences that tell a shopper nothing; reviewers add them to reach the length
FILLER = re.compile(r"^(pick|choose|select) the colou?r|check the photos|(ships|sold) as one (unit|piece)|available in (several|many|multiple) colou?rs|^the photos show|before (you )?order(ing)?\b", re.I)


# a listing's text speaks of the product, not of its photos: reviewers send these back every time
SEEN_IN = re.compile(r"(?:,? (?:and|or)(?: is)?)?(?:,? (?:in )?the (?:colou?r|design|style|print|pattern))?,? (?:as )?(?:shown|seen|pictured) in (?:the |its )?(?:main |own )?(?:photos?|images?|pictures?)\b|,? as pictured\b", re.I)


DANGLING = re.compile(r"\b(?:is|are|be|and|or|as|the|a|in|of|with|comes?|the one)\s*[,.;]", re.I)


def unseen(sentence):
    cut = SEEN_IN.sub("", sentence)
    return "" if cut != sentence and DANGLING.search(cut) else cut  # a cut that leaves half a sentence takes it all


# Amazon flagged wallets for card-protection claims (99300): never say them, whatever the supplier writes
RFID = re.compile(r"(?i)rfid|anti[- ]?(theft|skimming|magnetic)")
RFID_WORDS = re.compile(r"(?i)\b(rfid|anti[- ]?(theft|skimming|magnetic))([- ]?(blocking|protect\w*|shield\w*|card))?\b")


def no_rfid(d):
    if d.get("title"):
        d["title"] = " ".join(RFID_WORDS.sub(" ", d["title"]).split()).replace(" ,", ",")
    if d.get("keywords"):
        d["keywords"] = " ".join(RFID_WORDS.sub(" ", d["keywords"]).split())
    if d.get("bullets"):
        d["bullets"] = [b for b in d["bullets"] if not RFID.search(b)]
    if d.get("description"):
        d["description"] = " ".join(x for x in re.split(r"(?<=[.!?])\s+", d["description"]) if not RFID.search(x))
    return d


def complete(s, got):
    # what Amazon asks for and reviewers forget; a spec put right by hand needs it too
    t = got["template"]
    t["draft"]["batch"] = s["batch"]
    if text := t["draft"].get("description"):
        t["draft"]["description"] = " ".join(u for x in re.split(r"(?<=[.!?])\s+", text) if not FILLER.search(x) and (u := unseen(x)))
    if bullets := t["draft"].get("bullets"):
        t["draft"]["bullets"] = [unseen(b) or b for b in bullets]
    no_rfid(t["draft"])
    if t["draft"].get("product_type"):
        t["draft"]["product_type"] = amazon.real_type(t["draft"]["product_type"])
    for v in got["variants"].values():  # Amazon refuses a colour over 50 characters (90225)
        if len(v.get("color") or "") > 50:
            v["color"] = v["color"][:51].rsplit(" ", 1)[0].rstrip(" ,") if " " in v["color"][:51] else v["color"][:50]
    t["draft"].setdefault("extra", {})["model_name"] = [{"value": "Not Applicable", "language_tag": "en_IN"}]  # R66
    extra = t["draft"]["extra"]  # some product types ask for the same figures under another name
    if (size := extra.get("item_length_width_height")) and "item_dimensions" not in extra and "item_dimensions" in amazon.missing(t["draft"]["product_type"], extra):
        extra["item_dimensions"] = size
    if t["draft"].get("weight_g") and not t["draft"].get("weight_source"):  # the supplier's own weight copied over: it is used anyway
        t["draft"].pop("weight_g")
    # clothes sizes in Amazon.in's codes (90004205 for any other, 90248 for a range)
    code = lambda z: SIZES.get(re.sub(r"\W|_", "", str(z)).lower(), z)
    for z in extra.get("apparel_size") or []:
        z.pop("size_to", None)
        z["size"] = code(z.get("size"))
        if key := re.fullmatch(r"{(\w+)}", str(z["size"])):
            for v in got["variants"].values():
                v[key[1]] = code(v.get(key[1]))
    for c in extra.get("closure") or []:  # reviewers write it flat; Amazon wants the words inside "type" (90220)
        word = c.pop("value", None) or c.get("type")
        if isinstance(word, str):
            c["type"] = [{"value": word, "language_tag": c.pop("language_tag", "en_IN")}]
    if t["draft"].get("product_type") and '"Standard"' in json.dumps(amazon._schema(t["draft"]["product_type"])["properties"].get("special_size_type")):
        # hats and clothes: Amazon asks for it depending on the other fields
        extra.setdefault("special_size_type", [{"value": "Standard", "language_tag": "en_IN"}])
        if t["draft"]["product_type"] == "HAT":
            sizes = extra.setdefault("headwear_size", [{"size_system": "as5", "size_class": "alpha", "size": "free_size"}])
            for z in sizes:
                if re.sub(r"\W|_", " ", str(z.get("size"))).lower() == "one size":
                    z["size"] = "free_size"  # Amazon.in takes only this one (90004205), and no range (90248)
                    z.pop("size_to", None)
            title = t["draft"].get("title", "").lower()  # Amazon warns when it is missing (18448)
            form = next((v for w, v in [*HAT_FORMS.items(), *HATS] if w in title), "beanie" if re.search(r"winter|knit|fleece|wool|warm", title) else "sun_hat")
            extra.setdefault("hat_form_type", [{"value": form}])
    for k, sub in (("outer", "material"), ("inner", "material"), ("closure", "type"), ("size_info", "display_name")):  # plain text here gets a bare "InvalidInput"
        for x in extra.get(k) or []:
            if isinstance(x.get(sub), str):
                x[sub] = [{"value": x[sub], "language_tag": "en_IN"}]
    if t["draft"].get("product_type") in ("WAIST_PACK", "HANDBAG"):  # the arrow would span the strap as well as the bag
        for im in t["images"]:
            if im["kind"] == "size":
                im.pop("width_cm", None)
                im.pop("height_cm", None)
    if t["draft"].get("product_type") == "STICKER_DECAL":  # without it Amazon warns 18448
        t["draft"]["extra"].setdefault("recommended_uses_for_product", [{"value": "Wall", "language_tag": "en_IN"}])
    if t["draft"].get("product_type") in images.LEAFY:  # Amazon asks for it, reviewers forget it
        t["draft"]["extra"].setdefault("included_components", [{"value": "Artificial Plant", "language_tag": "en_IN"}])
    if t["draft"].get("product_type") == "SPORT_ACTIVITY_GLOVE":  # Amazon asks for it, reviewers forget it
        t["draft"]["extra"].setdefault("included_components", [{"value": "1 Pair of Gloves", "language_tag": "en_IN"}])
    if t["draft"].get("product_type") == "GLOVES":
        text = lambda v: [{"value": v, "language_tag": "en_IN"}]
        for k, v in {"included_components": text("1 Pair of Gloves"), "hand_orientation": text("Left and Right"), "glove_type": text("Gloves"),
                     "water_resistance_level": [{"value": "not_water_resistant"}]}.items():
            t["draft"]["extra"].setdefault(k, v)
    if t["draft"].get("product_type") == "BODY_STRAP":  # the type bag hooks and D-rings pass under; its clothing fields are asked for all the same
        for k, v in {"fabric_type": "Not Applicable", "age_range_description": "Adult", "care_instructions": "Hand Wash Only", "department": "Unisex"}.items():
            extra.setdefault(k, [{"value": v, "language_tag": "en_IN"}])
        extra.setdefault("target_gender", [{"value": "unisex"}])
    if t["draft"].get("product_type") == "PET_APPAREL":  # asked for on some of them only; reviewers forget them
        fabric = (extra.get("material") or [{"value": "Fabric"}])[0]["value"]
        for k, v in {"fabric_type": fabric, "breed_recommendation": "All Breeds", "style": "Casual"}.items():
            extra.setdefault(k, [{"value": v, "language_tag": "en_IN"}])
    if t["draft"].get("product_type") == "ART_CRAFT_KIT":  # 90220 without it, 90244 for any other wording
        extra["ink"] = [{"base": [{"value": "no_ink"}]}]
    if t["draft"].get("product_type") == "HANDBAG":  # asked for on every one; reviewers forget it
        extra.setdefault("size_info", [{"display_name": [{"value": "One Size", "language_tag": "en_IN"}]}])
        extra.setdefault("style", [{"value": "Contemporary", "language_tag": "en_IN"}])
    if t["draft"].get("product_type") == "SHOES":
        t["draft"]["extra"].setdefault("age_range_description", [{"value": "Adult", "language_tag": "en_IN"}])
        t["draft"]["extra"].setdefault("water_resistance_level", [{"value": "not_water_resistant"}])
        for x in t["draft"]["extra"].get("footwear_size") or []:
            x.setdefault("width", "medium")  # 99022 without it, 90004205 for a plain letter size
        for x in [v for v in got["variants"].values() if "size_code" in v]:
            x["size_code"] = {"s": "small", "m": "medium", "l": "large", "xl": "x_l", "xxl": "xx_l"}.get(x["size_code"], x["size_code"])
    if t["draft"].get("product_type") == "WAIST_PACK":  # 18448 without it; we never claim resistance
        t["draft"]["extra"].setdefault("water_resistance_level", [{"value": "not_water_resistant"}])
        words = " ".join([t["draft"]["title"], *t["draft"].get("bullets", [])]).lower()
        if kind := "Zipper" if "zip" in words else "Flap" if "flap" in words else "":
            t["draft"]["extra"].setdefault("closure", [{"type": [{"value": kind, "language_tag": "en_IN"}]}])
    if t["draft"].get("product_type") == "BACKPACK":  # 90220 without them; storage_volume is the reviewer's
        said = lambda value: [{"value": value, "language_tag": "en_IN"}]
        none = said("Not applicable: the item has no warranty")
        for k, value in {"water_resistance_level": [{"value": "not_water_resistant"}], "lining_description": said("Not Applicable"),
                         "base_product_mfg_warranty_period": [{"value": 0, "unit": "months"}], "base_product_mfg_warranty_tnc_description": said("No warranty"),
                         "steps_to_avail_mfg_warranty_description": none, "warranty_provider_contact_information": none}.items():
            t["draft"]["extra"].setdefault(k, value)
    if t["draft"].get("product_type") == "HAT":
        form = next((v for k, v in HAT_FORMS.items() if k in t["draft"]["title"].lower()), None)
        if form:
            t["draft"]["extra"].setdefault("hat_form_type", [{"value": form}])
    if t["draft"].get("product_type") == "PET_APPAREL":  # without it Amazon warns 18448
        kind = re.search(r"dress|raincoat|hat|scarf|bandana|sweater|costume", t["draft"]["title"].lower())
        t["draft"]["extra"].setdefault("pet_apparel_type", [{"type": kind.group() if kind else "shirt"}])
        t["draft"]["extra"].setdefault("specific_uses_for_product", [{"value": "Outdoor", "language_tag": "en_IN"}])


def spec(s, reviewer):
    folder = WORK / s["pid"]
    seen = read(folder / "spec.json")
    got = answer(s, "spec", reviewer)
    if got is None:
        return False
    if got.get("drop"):
        return move(s, "dropped", why="reviewer: " + str(got["drop"])[:200])
    for key in ("variants", "dropped"):  # written inside the template by mistake: moved, not sent back
        if isinstance(got.get("template"), dict) and key in got["template"] and key not in got:
            got[key] = got["template"].pop(key)
    if got.get("variants") == {} and got.get("dropped"):  # each variant dropped by itself: the product is dropped, not sent back
        return move(s, "dropped", why="reviewer: " + json.dumps(got["dropped"], ensure_ascii=False)[:200])
    photos = {p for v in read(folder / "photos.json") for p in v["photos"]}
    got = merged(got, photos)
    wrong = shape(got, left(s), photos)
    if wrong:
        if not again(s, {"spec": [wrong]}):
            move(s, "dropped", why="spec not usable: " + wrong)
        return s["stage"] in OPEN
    for vid in [v for v in left(s) if v not in got["variants"]]:
        drop(s, [vid], "reviewer: " + str((got.get("dropped") or {}).get(vid, "left out of the spec"))[:150])
    got["variants"] = {vid: v for vid, v in got["variants"].items() if vid in left(s)}
    t = got["template"]
    # the supplier's name can hide what it is (a "garland" that is a wreath): the theme's skip words apply to our own words too
    skip = re.compile(config(s["batch"])["skip"], re.I)
    for vid, v in list(got["variants"].items()):
        words = " ".join([t["draft"]["title"], *[x for k, x in v.items() if isinstance(x, str) and k not in ("photo", "check", "weight_source", "caption")]])
        if hit := skip.search(words):
            drop(s, [vid], f"theme leaves out: {hit.group()}")
            del got["variants"][vid]
    if not got["variants"]:
        return move(s, "dropped", why="theme leaves it out")
    # the small model writes a features image as one flat close-up: wrap it; fewer than 2 close-ups is not an image
    for i in t["images"]:
        if i.get("kind") == "features" and "items" not in i:
            i["items"] = [{k: i.pop(k) for k in list(i) if k != "kind"}]
    t["images"] = [i for i in t["images"] if i.get("kind") != "features" or len(i["items"]) > 1]
    # the image ladder: clean photos and our own drawn images first; a translated photo only while there are fewer than 3; 4 at most
    translated = {p for v in read(folder / "photos.json") for p in v.get("translated") or []}
    # an in-use photo cropped clear of its text is a clean lifestyle image
    uses = lambda image: not (image.get("kind") == "inuse" and image.get("crop")) and bool(translated & set(re.findall(r'"photo": "([^"]+)"', json.dumps(image))))
    clean_ones = [i for i in t["images"] if not uses(i)]
    t["images"] = (clean_ones + [i for i in t["images"] if uses(i)][:max(0, 2 - len(clean_ones))])[:3]
    # size figures printed on a main are painted out from the text reading: a reviewer's guessed boxes smear the product
    for v in got["variants"].values():
        main = {**(t.get("main") or {}), **(v.get("main") or {})}
        if main.get("mode") == "crop":
            continue
        if not t["draft"].get("busy_texture") and (printed := [b for b in figures(v["photo"]) if inside(b, main.get("crop"))]):  # a reviewer's small boxes (a watermark, a mark) stay; the big ones go
            small = [b for b in main.get("inpaint") or [] if len(b) == 4 and (b[2] - b[0]) * (b[3] - b[1]) < .02]
            both = [*small, *printed]
            # dimension lines come with the figures: only a cutout takes them off (pad keeps the whole photo)
            keep = main.get("mode") == "key" or main.get("mode") == "pad" and (folder / "fix.json").exists()  # pad asked for again after a bad cutout
            v["main"] = {**main, "mode": main["mode"] if keep else "cutout", "inpaint": [b for i, b in enumerate(both) if b not in both[:i]]}
    complete(s, got)
    t.setdefault("notes", f"Batch {s['batch']} {THEMES[s['batch']]}: {s['term']}")
    t.setdefault("photo_notes", "built by the factory from the supplier's own photos")
    if seen is not None and read(folder / "spec.json") != seen:
        return False  # corrected or taken away by hand while this step ran: the next round reads it afresh
    write(folder / "spec.json", got)
    move(s, "specced")
    return True


HAT_FORMS = {"baseball": "baseball_cap", "bucket": "bucket_hat", "trapper": "trapper_hat", "sun hat": "sun_hat", "beanie": "beanie",
             "cycling cap": "biker_cap", "helmet liner": "biker_cap",
             "beret": "newsboy_cap", "flat cap": "newsboy_cap", "newsboy": "newsboy_cap",
             "visor cap": "newsboy_cap", "peaked": "newsboy_cap", "ear flap": "trapper_hat", "ear-flap": "trapper_hat", "earflap": "trapper_hat"}
CLAIMS = re.compile(r"water[- ]?proof|water[- ]resistan\w+|water[- ]repellen\w+|dust[- ]?proof|moisture[- ]?proof|mou?ld[- ]?proof|mildew\w*|anti[- ]?bacterial"
                    r"|anti[- ]?microbial|fire[- ]?proof|flame[- ]retardan\w+|non[- ]?toxic|bpa[- ]free|food[- ]grade|eco[- ]friendly|odou?r[- ]?(?:less|free|proof)"
                    r"|moth[- ]?proof|insect[- ]?proof|uv[- ]?(?:proof|resistan\w+|protection)|hypo[- ]?allergenic|tear[- ]?proof|scratch[- ]?proof")


def items(main):
    # separate things on a white main, each at least a third of the biggest
    try:
        a = (np.asarray(Image.open(main).convert("L").resize((400, 400))) < 245).astype(np.uint8)
    except OSError:
        return 0
    n, _, stats, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
    areas = sorted((int(s[cv2.CC_STAT_AREA]) for s in stats[1:]), reverse=True)
    return sum(x >= areas[0] / 3 for x in areas) if areas else 0


def is_figure(text):  # a hook or a zip is read as a lone digit, a mesh or knit as 0000000
    return bool(re.search(r"\d", text)) and len(text.strip()) > 1 and not re.search(r"000", text)


def figures(photo):
    try:
        found = chinese.read(photo)
    except Exception as e:
        print("no text read from", photo, e, flush=True)
        return []
    return [[round(max(0, b[0] - .015), 3), round(max(0, b[1] - .015), 3), round(min(1, b[2] + .015), 3), round(min(1, b[3] + .015), 3)]
            for b in (p["box"] for p in found if is_figure(p["text"]) and p.get("score", 1) >= .6 and (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]) < .045)]  # a hook or a zip is read as a lone digit; big digits are the product's own print


def shape(got, vids, clean=()):
    t = got.get("template")
    if not isinstance(t, dict) or not isinstance(got.get("variants"), dict) or not isinstance(t.get("draft"), dict) or not isinstance(t.get("images"), list):
        return "needs template {images, draft} and variants"
    if gaps := [k for k in ("title", "bullets", "description", "keywords", "hsn", "product_type", "brand") if not t["draft"].get(k)]:
        return f"draft lacks {gaps}"
    if t["draft"]["brand"] not in ("BlueSailor", "BLUETAILS", "BLUEGEARS"):
        return "brand must be BlueSailor, BLUETAILS or BLUEGEARS"
    if t["draft"]["brand"] == "BLUETAILS" and t["draft"].get("product_type") == "PET_APPAREL" and re.search(r"\b(bibs?|saliva|towel)\b", t["draft"]["title"], re.I):
        return "call it a dog bandana or scarf in the title, not a bib or towel: Amazon reads those as not for pets and refuses BLUETAILS (8560)"
    if not set(got["variants"]) & set(vids):
        return "no variant id of this product in variants"
    if lacking := [vid for vid, v in got["variants"].items() if not isinstance(v, dict) or not v.get("photo")]:
        return f"each variant needs photo: {lacking[:3]}"
    used = {x for x in re.findall(r'"photo": "([^"{]+)"', json.dumps(got))}
    if bad := sorted(used - set(clean or used)) or [p for p in used if not Path(p).exists()]:
        return f"use only photos listed under `photos` in photos.json (cleaned ones), not {bad[:3]}"


def text_problems(d):
    # said exactly, so the reviewer's one fix round is enough
    out = [f"title is {len(d['title'])} characters, at most 150"] if len(d["title"]) > 150 else []
    if len(d["bullets"]) != 5:
        out.append(f"{len(d['bullets'])} bullets, exactly 5 are needed")
    out += [f"bullet {i} is {len(b)} characters, at most 150" for i, b in enumerate(d["bullets"], 1) if len(b) > 150]
    if left := sorted(set(re.findall(r"\{\w+\}", json.dumps([d["title"], d["bullets"], d["description"], d.get("keywords", ""), d.get("extra", {})])))):
        out.append(f"unfilled fields left in the text: {left}")
    if len(d["description"]) < 900:
        out.append(f"description is {len(d['description'])} characters, add about {(1000 - len(d['description'])) // 6} words to reach 900 to 1,100")
    if "supplier" in " ".join([d["title"], *d["bullets"], d["description"]]).lower():
        out.append("the text mentions the supplier: state the fact plainly or leave it out")
    return out


TOP_UP = ["Colours can look slightly different from one screen to another."]


def topped_up(text):
    for more in TOP_UP:
        if 750 <= len(text) < 900:
            text = text.rstrip() + " " + more
    return text


SMALL = set("a an and at by cm for from g in kg ml mm of on or pcs the to with x".split())


def no_thrice(title):
    # Amazon refuses a title with one word more than twice (100470): the later repeats go
    seen = Counter()

    def keep(m):
        word = m[0].lower()
        if word in SMALL or not word.isalpha():
            return m[0]
        seen[word] += 1
        return m[0] if seen[word] <= 2 else ""
    parts = [re.sub(r"\s+", " ", re.sub(r"\w+", keep, p)).strip(" -,") for p in title.split("|")]
    return " | ".join(p for p in parts if p)


def no_kitty(d):
    # the brand check reads "kitty" as Hello Kitty and refuses the listing
    swap = lambda text: re.sub(r"\bkitty\b", lambda m: "Kitten" if m[0][0] == "K" else "kitten", text, flags=re.I)
    d.update(title=swap(d["title"]), description=swap(d["description"]), bullets=[swap(b) for b in d["bullets"]],
             keywords=" ".join(dict.fromkeys(swap(d["keywords"]).split())))


SOFT = {"HAT", "SCARF", "GLOVES", "PET_APPAREL", "SHIRT", "FACE_MASK"}  # one never weighs 300 g


def print_of(path):
    kept = Path(path).with_suffix(".print.json")  # a new main is a new print; reading all of them took over a minute
    if kept.exists() and kept.stat().st_mtime >= Path(path).stat().st_mtime:
        return (got := read(kept)) and (got[0], np.asarray(got[1]))
    got = _print(path)
    write(kept, got and [got[0], got[1].tolist()])
    return got


def _print(path):
    # shape and colours of the product on white; the same product from two suppliers differs by about 3, others by 19 or more
    im = Image.open(path).convert("RGB")
    im.thumbnail((400, 400))
    a = np.asarray(im).astype(int)
    ys, xs = np.where(a.min(2) < 245)
    if len(ys) < 50:
        return None
    c = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    return c.width / c.height, np.asarray(c.resize((24, 24))).astype(int)


def same_mains(pid):
    # {variant: variant of another product with the same main}: other suppliers sell the same product
    def mains(p):
        s = read(WORK / p / "state.json") or {"variants": {}}
        return {vid: (*got, (d.get("extra") or {}).get("size")) for vid, d in (read(WORK / p / "drafts.json") or {}).items()
                if s["variants"].get(vid, {}).get("s") in ("ok", "sent", "live") and Path(d["photos"][0]).exists() and (got := print_of(d["photos"][0]))}
    others = {vid: x for f in WORK.glob("[0-9]*/drafts.json") if f.parent.name != pid for vid, x in mains(f.parent.name).items()}
    return {vid: other for vid, (r, a, size) in mains(pid).items()  # another size of the same garment is a new listing
            for other, (q, b, theirs) in others.items() if size == theirs and abs(r / q - 1) < .06 and abs(a - b).mean() < 6}


def twins(drafts):
    # Amazon refuses the second of two listings with the same title, colour and size (100730)
    key = lambda d: json.dumps([d["title"].lower(), *[(d.get("extra") or {}).get(k) for k in ("color", "size")]], sort_keys=True)
    seen = Counter(map(key, drafts.values()))
    return [vid for vid, d in drafts.items() if seen[key(d)] > 1]


def clean_size_photo(made):
    # the supplier's photo keeps its banners and dimension lines, which the arrows then measure: draw on the finished main
    for i in made["template"]["images"]:
        own = i.get("photo") == "{photo}" or {i.get("photo")} == {v["photo"] for v in made["variants"].values()}
        if i.get("kind") == "size" and own:
            i["photo"] = "{built_main}"
            i.pop("crop", None)
    return made


def no_exemption(made, codes):
    d = made["template"]["draft"]
    ptype, brand = d.get("product_type"), d.get("brand")
    # BLUETAILS is refused by wording too (see shape), so only the type known to fail whatever the wording counts
    return ptype if (brand, ptype) == ("BLUETAILS", "WAIST_PACK") or brand == "BLUEGEARS" and f"8560 {ptype}" in codes else None


def build(s, reviewer):
    folder = WORK / s["pid"]
    made = clean_size_photo(read(folder / "spec.json"))
    if ptype := no_exemption(made, meta(s["batch"])["codes"]):  # the spec stays: it can go once Amazon grants the exemption
        move(s, "dropped", why=f"{made['template']['draft']['brand']} has no barcode exemption for {ptype} (8560); spec kept")
        return False
    gone = [vid for vid in made["variants"] if (s["variants"].get(vid) or {}).get("s") == "dropped"]  # an earlier spec put back brings no dropped one back
    write(folder / "spec.json", made | {"variants": {vid: v for vid, v in made["variants"].items() if vid not in gone}})
    for vid in read(folder / "spec.json")["variants"]:  # a rebuild starts clean, so inuse1.jpg is always the first in-use image
        for old in [*(images.WORK / vid).glob("inuse*.jpg"), *[images.WORK / vid / f"{n}.jpg" for n in ("main", "size", "size_chart", "box", "features", "steps")]]:
            old.unlink(missing_ok=True)
    (folder / "seen").unlink(missing_ok=True)  # new images: to be looked at again
    with _build:
        drafts, failed = steps.build(s["pid"], folder / "spec.json")
    for d in drafts.values():  # too long is cut at a sentence or a word; a little short gets a line that holds for any listing, shorter goes back
        no_kitty(d)
        no_rfid(d)
        d["title"] = no_thrice(d["title"])
        d["description"] = topped_up(d["description"])
        if len(d["description"]) > 1100:
            d["description"] = d["description"][:1100].rsplit(". ", 1)[0] + "."
        d["title"] = shorter(d["title"])
        said = set(re.findall(r"\w+", d["title"].lower()))  # search words the title has add nothing
        d["keywords"] = " ".join(w for w in d["keywords"].split() if w.lower().strip(",.;") not in said) or d["keywords"]
        while len(d["keywords"].encode()) >= 250:
            d["keywords"] = d["keywords"].rsplit(" ", 1)[0]
    write(folder / "drafts.json", drafts)
    exact = {vid: ps for vid, d in drafts.items() if (ps := text_problems(d))}
    for vid in twins(drafts):
        exact.setdefault(vid, []).append("another variant has the same title, colour and size: name what differs (the design) in the title")
    # what a quick reviewer misses, checked here: unbacked claims, an in-use photo of another variant unlabelled, a group photo as main
    made = read(folder / "spec.json")
    backed = json.dumps([read(folder / "packet.json"), [v.get("text") for v in read(folder / "photos.json")]], ensure_ascii=False).lower()
    unlabelled = [i.get("caption", "in-use image") for i in made["template"]["images"] if i.get("kind") == "inuse" and "{" not in str(i.get("photo"))
                  and not i.get("shown_in") and len({v["photo"] for v in made["variants"].values()}) > 1]
    options = {v["id"]: " ".join(map(str, (v.get("options") or {}).values())) for v in read(folder / "packet.json")["variants"]}
    for vid, d in drafts.items():
        if part_only(options.get(vid, "")) and not PART.search(d["title"]):
            exact.setdefault(vid, []).append(f'the option sold is a part only ("{options[vid][:80]}"): title, text and main must show that part, not the whole product; no photo of the part alone: drop it')
        words = " ".join([d["title"], *d["bullets"], d["description"], json.dumps(made["template"]["images"])]).lower()
        if claims := sorted({m for m in CLAIMS.findall(words) if re.sub(r"[- ]", "", m) not in re.sub(r"[- ]", "", backed)}):
            exact.setdefault(vid, []).append(f"claims the supplier's data does not state, remove them from the text and captions: {claims}")
        if unlabelled:
            exact.setdefault(vid, []).append(f'in-use image {unlabelled} is one fixed photo for every variant: add "shown_in": "<the colour or design it shows>"')
        if not re.search(r"\b(set|pack|pcs|pieces?|pair)\b", d["title"].lower()) and items(d["photos"][0]) >= 3:
            failed[vid] = "main image: several separate items for a listing of one"
    for vid, d in drafts.items():
        v = server._variant(vid)
        guessed = str(d.get("weight_source", "")).startswith("estimate")
        if d.get("weight_g") and not d.get("weight_source"):  # refused at the send otherwise
            if d["weight_g"] == round((v["kg"] or 0) * 1000):
                del d["weight_g"]  # the supplier's own figure repeated
            else:
                exact.setdefault(vid, []).append('"weight_g" needs "weight_source": the photo it was read from, or "estimate: <how>"')
        if d.get("product_type") in SOFT and (v["kg"] or 0) >= .3 and not d.get("weight_g"):
            exact.setdefault(vid, []).append(f'the supplier\'s {v["kg"]} kg is a package volume, not the weight of a soft item: put "weight_g" and "weight_source": "estimate: <how>" in the draft, and a `check`')
        if (v["kg"] or 0) <= .01 and not (d.get("weight_g") and d.get("weight_source")):
            exact.setdefault(vid, []).append('the supplier gives no weight, or 10 g or less, a placeholder: put "weight_g" and "weight_source": "estimate: <how>" in the draft, and a `check`')
        elif d.get("weight_g") and d.get("weight_source"):
            kg = d["weight_g"] / 1000
            if kg >= price.MAX_KG or price.asp(v["price"]["amount"], kg) >= price.MAX_ASP:
                failed[vid] = f"over the caps at {kg} kg"
            elif price.asp(v["price"]["amount"], kg) > line(s["batch"], s["term"]):
                failed[vid] = f"over the term's price line at {kg} kg"
            if guessed:
                s["est"] = sorted({*s.get("est", []), vid})
    for vid in [v for v in failed if v in drafts]:
        drafts.pop(vid)
        exact.pop(vid, None)
    write(folder / "drafts.json", drafts)
    if exact and again(s, exact):
        return True
    if not drafts:
        if not again(s, {"build": failed}):
            move(s, "dropped", why="build failed: " + json.dumps(failed, ensure_ascii=False)[:200])
        return s["stage"] in OPEN
    drop(s, failed, "")
    for vid, why in failed.items():
        s["variants"][vid]["why"] = "build: " + why[:150]
    problems = steps.check(s["pid"], meta(s["batch"])["previewed"])
    amazon_says = {vid: [p for p in ps if p[:3].isdigit()] for vid, ps in problems.items()}
    if any(amazon_says.values()):
        ptype = next(iter(drafts.values()))["product_type"]
        record(s, {vid: [{"code": p.split(" ")[0], "message": p.partition(" ")[2]} for p in ps] for vid, ps in amazon_says.items() if ps}, ptype, "preview")
        if meta(s["batch"])["stopped"]:
            return False
    for_all = len(problems) == len(drafts) or any(TEXT_PROBLEM.match(p) for ps in problems.values() for p in ps)
    # with the fixes used up only the variants still wrong go, unless Amazon refused: it previews one variant for all
    if problems and for_all and (s["fixes"] < FIXES or len(problems) == len(drafts) or any(amazon_says.values())):
        if not again(s, problems):
            move(s, "dropped", why="still wrong after fixes: " + json.dumps(problems, ensure_ascii=False)[:200])
        return s["stage"] in OPEN
    for vid, ps in problems.items():  # this variant's own images
        drop(s, [vid], "gate: " + "; ".join(ps)[:150])
        drafts.pop(vid)
    write(folder / "drafts.json", drafts)
    first = next(iter(drafts.values()))
    edit_meta(s["batch"], lambda m: (m["previewed"].append(first["product_type"]) if first["product_type"] not in m["previewed"] else None,
                                     m["examples"].setdefault(first["product_type"], first.get("extra") or {})))
    for vid in drafts:
        s["variants"][vid] = {"s": "ok"}
    s["kind"], s["unsure"] = kind_of(s), unsure(s)
    move(s, "checked")
    return True


def kind_of(s):
    draft = ((read(WORK / s["pid"] / "spec.json") or {}).get("template") or {}).get("draft") or {}
    return s.get("kind") or f"{s.get('term')}|{draft.get('product_type')}"


def unsure(s):
    folder = WORK / s["pid"]
    spec, product = read(folder / "spec.json") or {}, read(folder / "product.json") or {}
    template, variants = spec.get("template") or {}, (spec.get("variants") or {}).values()
    mains = [v.get("main") or template.get("main") or {} for v in variants]
    why = {"reviewer doubt": spec.get("doubt"), "fix round": s.get("fixes"), "maker's name seen": any(v.get("check_logo") for v in [product, *product.get("variants", [])]),
           "main is a cutout": any(m.get("mode") != "pad" for m in mains), "in-use photo": any(i.get("kind") == "inuse" for i in template.get("images") or []),
           "photo cuts the product off": any(images.touches_edge(Image.open(v["photo"])) for v in variants if Path(str(v.get("photo"))).is_file())}
    return [k for k, x in why.items() if x]


def verdict(s, reviewer):
    folder = WORK / s["pid"]
    got = answer(s, "verdict", reviewer)
    if got is None:
        return False
    drafts = read(folder / "drafts.json")
    if got.get("usd") is not None:  # the OpenRouter reviewer is shown 300 characters of the description: "it ends mid-sentence" is not a fault
        cut = {vid for vid, why in (got.get("redo") or {}).items() if re.search(r"description.{0,80}(mid-sentence|cut off|truncat|incomplete|unfinished)", str(why), re.I | re.S)}
        got = {**got, "redo": {v: w for v, w in (got.get("redo") or {}).items() if v not in cut}, "ok": [*(got.get("ok") or []), *cut]}
    for part in ("redo", "drop"):  # "*": one fault all share, written once
        if why := (got.get(part) or {}).pop("*", None):
            got[part] |= {vid: "; ".join(filter(None, [why, got[part].get(vid)])) for vid in drafts if vid not in (got.get("ok") or [])}
    redo = {vid: why for vid, why in (got.get("redo") or {}).items() if vid in drafts} if s["fixes"] < FIXES else {}
    for vid, why in {**(got.get("redo") or {}), **(got.get("drop") or {})}.items():
        if vid not in redo and drafts.pop(vid, None):
            drop(s, [vid], "reviewer: " + str(why)[:150])
    for vid in [v for v in drafts if v not in (got.get("ok") or []) and v not in redo]:
        drafts.pop(vid)
        drop(s, [vid], "reviewer: not passed")
    bad = dict(got.get("drop_images") or {})
    # a drawn image states only what the supplier's data says: an estimated size is listed and flagged, never drawn
    made = read(folder / "spec.json") or {}
    stated = any(i.get("kind") == "size" and i.get("height_cm") and not i.get("width_cm") for i in (made.get("template") or {}).get("images") or [])  # its length alone
    for vid, v in (made.get("variants") or {}).items():
        if not stated and size_guessed(v.get("check")):
            bad[vid] = [*bad.get(vid, []), *[Path(p).name for p in (drafts.get(vid) or {}).get("photos", [])[1:] if Path(p).name == "size.jpg"]]  # a size chart is the supplier's own table
    for vid, names in {v: [*bad.get("*", []), *bad.get(v, [])] for v in drafts if v not in redo}.items():
        if names:
            keep = [p for p in drafts[vid]["photos"] if Path(p).name not in names]
            if len(keep) < server.MIN_LIST_PHOTOS or Path(drafts[vid]["photos"][0]).name in names:
                drafts.pop(vid)
                drop(s, [vid], "reviewer: fewer than 3 good images, or the main is bad")
            else:
                drafts[vid]["photos"] = keep
    passed = (read(folder / "passed.json") or {}) | {vid: d for vid, d in drafts.items() if vid not in redo}
    if redo:  # a main that another mode or photo would put right is rebuilt, not lost; the passed ones are kept as they are
        write(folder / "passed.json", passed)
        for vid in passed:
            s["variants"][vid] = {"s": "passed"}
        return again(s, {"reviewer of the built images": redo})
    if not passed:
        return move(s, "dropped", why="reviewer passed no variant: " + json.dumps(got.get("drop") or got, ensure_ascii=False)[:200])
    for vid in passed:
        s["variants"][vid] = {"s": "ok"}
    write(folder / "drafts.json", passed)
    (folder / "passed.json").unlink(missing_ok=True)
    move(s, "ready")
    return True


STEP = {"sourced": photograph, "photographed": spec, "specced": build, "checked": verdict}


# ---- sourcing

def has_supply(batch):
    # "exhausted" holds only for the terms searched so far: ones added to rules/factory.json since then start it again
    c, m = config(batch), meta(batch)
    return not m["supply"].startswith("exhausted") or any(t not in m["terms"] for t in [*c["terms"], *c["wide"]])


def source(batch):
    c, m = config(batch), meta(batch)
    held = held_terms(batch)
    want, skip = re.compile(c["want"], re.I), re.compile(c["skip"], re.I)
    if back := {p: t for p, t in (m.get("retry") or {}).items() if t not in held}:  # unparked products first
        term = next(iter(back.values()))
        return take(batch, c, [p for p, t in back.items() if t == term][:TAKE], term, False)
    for wide, term in [(False, t) for t in c["terms"]] + [(True, t) for t in c["wide"]]:
        t = m["terms"].get(term, {"page": 1, "done": False})
        if t["done"] or term in held:
            continue
        rows, more = nayaglobal.search(term, t["page"], steps.run.platform())
        known = set(m["skip"])
        fresh = [r for r in rows if r["id"] not in known and not (WORK / r["id"]).exists() and want.search(r["title"]) and not skip.search(r["title"])
                 and (r.get("variant_count") != 1 or m.get("singles"))]
        others = claims.taken([r["id"] for r in fresh]) if fresh else {}  # another computer's: no request spent on them
        fresh = [r for r in fresh if r["id"] not in others]
        fresh.sort(key=lambda r: -(r.get("variant_count") or 1))  # more variants for each read of Nayaglobal
        if not fresh:
            t = {"page": t["page"] + 1, "done": not more or t["page"] >= c["pages"]}
            edit_meta(batch, lambda m: m["terms"].update({term: t}))
            m = meta(batch)
            if not t["done"]:
                return True  # the next page, next round
            continue
        return take(batch, c, [r["id"] for r in fresh[:TAKE]], term, wide)
    if not m.get("singles") and not held:
        # one-variant products come last: 9 of 214 were usable in batch 29 (one photo, no weight), each a Nayaglobal request
        edit_meta(batch, lambda m: m.update(singles=True, terms={}))
        return True
    edit_meta(batch, lambda m: m.update(supply="exhausted: add terms to rules/factory.json" if not held else "waiting for holds to clear"))
    return False


def line(batch, term):
    # "median_times" in the batch's config: nothing priced above that many times what the term's products sell for
    times = config(batch).get("median_times")
    if not times:
        return price.MAX_ASP
    known = meta(batch).get("medians", {}).get(term)
    if known is None:
        prices = server.demand(term)["prices"]
        known = statistics.median(prices) if prices else 0
        edit_meta(batch, lambda m: m.setdefault("medians", {}).update({term: known}))
    return min(times * known, price.MAX_ASP) if known else price.MAX_ASP


def take(batch, c, ids, term, wide):
    path = META / f"source-{batch}.json"
    write(path, {"ids": ids, "term": term, "variants": 10 ** 6, "per_product": c["per_product"], "max_asp": line(batch, term)})
    steps.source(path)
    made = []
    for pid in ids:
        packet = read(WORK / pid / "packet.json")
        if packet:
            made.append(pid)
            save({"pid": pid, "batch": batch, "term": term, "stage": "sourced", "fixes": 0, "usd": 0, "at": {},
                  "variants": {v["id"]: {"s": "new"} for v in packet["variants"]}})

    def change(m):
        m["skip"].extend(i for i in ids if i not in made and i not in m["skip"])
        m.update(supply="widened" if wide else m["supply"], retry={p: t for p, t in (m.get("retry") or {}).items() if p not in ids})
    edit_meta(batch, change)
    log(batch, "sourced", term, f"{len(made)} of {len(ids)} products")
    return True


def unpark(batch, log_file):
    # products an earlier run passed over only for no weight (estimated now) or no option names (their own photos tell them apart)
    back, waiting = {}, []
    for line in Path(log_file).open(errors="replace"):
        if (m := re.match(r"(\d{10,}) nothing (\{.*?\}) taken", line)) and re.fullmatch(r"\{\}|\{'no weight': \d+(, 'tried': \d+)?\}", m[2]):
            waiting.append(m[1])
        elif m := re.search(rf" {batch} sourced (.+?) \d+ of \d+ products", line):
            back |= {pid: m[1] for pid in waiting}
            waiting = []
    # batches log side by side: only what this batch itself passed over
    mine = set(meta(batch)["skip"])
    back = {p: t for p, t in back.items() if p in mine and not (WORK / p / "state.json").exists()}
    edit_meta(batch, lambda m: m.update(skip=[p for p in m["skip"] if p not in back], retry=(m.get("retry") or {}) | back,
                                        supply="" if back else m["supply"]))
    print(json.dumps({"batch": batch, "unparked": len(back)}))


PART = re.compile(r"\b(replacement|refill|spare)\b", re.I)


def part_only(option):
    # "arched replacement board", not "wand + 5 replacement heads"
    return bool(PART.search(option)) and not re.search(r"\+|\b(set|with|and|including)\b", option, re.I)


def held_terms(batch):
    return {s["term"] for s in products(batch) if s["stage"] == "held"}


# ---- sending, reading back, the ledger and the stops

_sending, _choosing = set(), threading.Lock()


def send(batch, group=100, force=False):
    # several sends run side by side (Amazon's feed report can take half an hour): each takes its own products
    with _choosing:
        ready, drafts = to_send(batch, group, force)
        _sending.update(s["pid"] for s in ready)
    try:
        return deliver(batch, ready, drafts) if drafts else 0
    finally:
        _sending.difference_update(s["pid"] for s in ready)


def first_of_kind(batch, ready):
    # a kind with nothing buyable yet goes out as one product; the rest once that one is live without a hold
    all_ = products(batch)
    cleared = {kind_of(s) for s in all_ if count(s, "live")}
    trying = {kind_of(s) for s in all_ if s["stage"] in ("sent", "sending", "held")}
    out = []
    for s in ready:
        k = kind_of(s)
        if s["stage"] == "sending" or k in cleared:
            out.append(s)
        elif k not in trying:
            trying.add(k)
            out.append(s)
    return out


def to_send(batch, group, force):
    if HOLD_SENDS.exists():  # a person looks first: everything up to sending goes on
        return [], {}
    held = held_terms(batch)
    ready = [s for s in products(batch) if s["stage"] in ("ready", "sending") and s["term"] not in held and s["pid"] not in _sending]
    if (WORK / "_drain").exists():  # touch it before a restart: open sends finish, no new one starts
        ready = [s for s in ready if s["stage"] == "sending"]
    if (read(CONFIG) or {}).get("look"):  # the supervisor looks at each built set first: `factory.py seen <product>...`
        ready = [s for s in ready if s["stage"] == "sending" or (WORK / s["pid"] / "seen").exists()]
    if (read(CONFIG) or {}).get("one_first"):
        ready = first_of_kind(batch, ready)
    drafts = {}
    for s in ready:
        mine = {vid: d for vid, d in (read(WORK / s["pid"] / "drafts.json") or {}).items() if s["variants"][vid]["s"] == "ok"}
        if s["stage"] == "sending":  # killed in the middle of a send: what went is in the bets store
            live = {b["variant_id"] for b in bets.load() if b["variant_id"] in mine and b.get("state") == "live" and b.get("sku")}
            for vid in live:
                s["variants"][vid] = {"s": "sent", "at": int(time.time())}
                mine.pop(vid)
            to_check(s, list(live))
            move(s, "ready" if mine else "sent", sent_at=int(time.time()))
        drafts |= mine
    ready = [s for s in ready if s["stage"] == "ready"]
    waited = time.time() - min([s["at"].get("ready", time.time()) for s in ready] or [time.time()])
    if not drafts or (len(drafts) < group and waited < MAX_WAIT and not force):
        return [], {}
    for s in ready:
        move(s, "sending")
    return ready, drafts


def to_check(s, went):
    spec = read(WORK / s["pid"] / "spec.json") or {}
    shared = spec.get("check") or (spec.get("template") or {}).get("check") or ((spec.get("template") or {}).get("draft") or {}).get("check")
    notes = {}
    for vid in went:
        if note := ((spec.get("variants") or {}).get(vid) or {}).get("check") or shared:
            notes.setdefault(str(note)[:200], []).append(vid)
    for note, vids in notes.items():
        server.check_bet(vids, note)


def priced(pid):
    """Prints what each size is priced on, for the look before sending; returns the variants whose spec weight is not in the draft."""
    spec, drafts, sizes, lost = read(WORK / pid / "spec.json") or {}, read(WORK / pid / "drafts.json") or {}, {}, []
    for vid, d in drafts.items():
        v, x = server._variant(vid), (spec.get("variants") or {}).get(vid) or {}
        grams = d.get("weight_g") or round((v["kg"] or 0) * 1000)
        if x.get("weight_g") and x["weight_g"] != grams:
            lost.append(vid)
        sizes.setdefault((x.get("size_text"), grams, round(price.asp(v["price"]["amount"], grams / 1000)), str(d.get("weight_source") or "Nayaglobal")[:60]), []).append(vid[-3:])
    for (size, grams, asp, source), ids in sizes.items():
        print(pid, size, f"{grams} g ({source}) Rs {asp}", ids)
    return lost


def deliver(batch, ready, drafts):
    out = server.list_feed(drafts, run_name=f"batch {batch}")
    if "refused" in out:
        stop(batch, "list_feed refused: " + out["refused"])
        return 0
    results = out["results"]
    for s in ready:
        problems, codes, failed = {}, {}, False
        if not set(s["variants"]) & set(drafts):
            continue
        for vid in [v for v in s["variants"] if v in drafts]:
            r = results.get(vid) or {"error": "no result"}
            refused = r.get("refused", "")
            if r.get("state") == "live" or "already live" in refused:
                s["variants"][vid] = {"s": "sent", "at": int(time.time())}
            elif r.get("errors"):
                failed = failed or r.get("state") == "failed"
                codes[vid] = r["errors"]
                problems[vid] = [f"{e.get('code')} {e.get('message')}" for e in r["errors"]]
            elif r.get("held"):
                pass  # waits for the variant Amazon refused
            elif "AUTH_FAILED" in f"{refused} {r.get('error')}":
                pass  # the supplier is rejecting our key: nothing wrong with the listing, keep it for later
            elif "another laptop" in refused or r.get("error"):
                s["send_errors"] = s.get("send_errors", 0) + 1
                if s["send_errors"] >= 3:
                    drop(s, [vid], "send: " + (refused or r["error"])[:150])
            elif "SKU already on Amazon" in refused or r.get("reason"):
                drop(s, [vid], refused or r["reason"])
            else:
                problems[vid] = [refused or json.dumps(r)[:200]]
        ptype = next(iter(drafts[v]["product_type"] for v in s["variants"] if v in drafts))
        if codes:
            record(s, codes, ptype, "feed" if failed else "preview")
        if problems and not again(s, problems):
            drop(s, problems, "send: " + json.dumps(problems, ensure_ascii=False)[:150])
        if s["stage"] == "sending":
            if left(s):
                move(s, "ready")  # some could not go this time
            elif count(s, "sent"):
                move(s, "sent", sent_at=int(time.time()))
            else:
                move(s, "dropped", why="nothing could be sent")
    for s in ready:  # estimated dimensions and the like: under "To check" on the tracker
        went = [vid for vid, v in s["variants"].items() if v["s"] == "sent" and vid in drafts]
        to_check(s, went)
    log(batch, "sent", sum(r.get("state") == "live" for r in results.values()), "of", len(drafts), "codes", out.get("codes"))
    return len(drafts)


def record(s, codes, ptype, where):
    """Every Amazon code goes in the ledger once. A code that comes back for a product specced after its fix stops the batch."""
    batch, back = s["batch"], []

    def change(m):
        for vid, errors in codes.items():
            for e in errors:
                key = f"{e.get('code')} {ptype}"
                row = m["codes"].setdefault(key, {"message": str(e.get("message"))[:300], "first": f"{vid} ({where}, {time.strftime('%d %b %H:%M')})",
                                                  "at": int(time.time()), "count": 0})
                row["count"] += 1
                if str(e.get("code")) != HOLD and s["at"].get("specced", 0) > row["at"] + 60:
                    row["back"] = sorted({*row.get("back", []), s["pid"]})
                    # a preview sends nothing, so one product's reviewer failing twice is that product's loss; three is the fix not working
                    if where != "preview" or len(row["back"]) >= 3:
                        back.append(key)
    edit_meta(batch, change)
    ledger(batch)
    if back:
        stop(batch, f"Amazon code {back[0]} came back ({where}, {s['pid']}) after its fix was in the reviewer's hints")
    if any("account" in str(e.get("message")).lower() and "warn" in str(e.get("message")).lower() for es in codes.values() for e in es):
        stop(batch, "Amazon message reads like an account warning: " + json.dumps(codes)[:300])


def ledger(batch):
    m = meta(batch)
    path = LEDGERS / f"amazon-errors-{batch}.md"
    old = path.read_text() if path.exists() else f"# Amazon error codes, batch {batch} ({THEMES[batch]})\n"
    fix = lambda key: ("held for review: no more of this product or its search term until it clears" if key.startswith(HOLD) else
                       "Amazon's message went back to the reviewer for this product and into every later product's hints")
    rows = ["| code | message | product type | cause | fix | count |", "|---|---|---|---|---|---|"] + [
        f"| {k.split(' ')[0]} | {c['message'].replace('|', '/')} | {k.split(' ')[-1]} | first on {c['first']} | {fix(k)} | {c['count']} |"
        for k, c in m["codes"].items()]
    block = "<!-- factory -->\n" + "\n".join(rows) + "\n<!-- /factory -->"
    new = re.sub(r"<!-- factory -->.*<!-- /factory -->", lambda _: block, old, flags=re.S) if "<!-- factory -->" in old else old.rstrip("\n") + "\n\n" + block + "\n"
    path.write_text(new)


def readback(batch):
    now = time.time()
    due = [s for s in products(batch) if (s["stage"] == "sent" and now - s.get("sent_at", 0) > READBACK_AFTER
            and now - s.get("read_at", 0) > (READBACK_EVERY if now - s.get("sent_at", 0) < 3600 else HELD_EVERY))
           or (s["stage"] == "held" and now - s.get("read_at", 0) > HELD_EVERY)]
    if late := [s for s in products(batch) if s["stage"] == "done" and "families" not in s and count(s, "live") > 1]:
        asp = {b["variant_id"]: b.get("asp") for b in bets.load()}  # products finished before families were made here
        for s in late:
            if family(s, asp) != "later":
                s.setdefault("families", {})
            save(s)
    if not due:
        return
    vids = [vid for s in due for vid, v in s["variants"].items() if v["s"] in ("sent", "held")]
    asp = {b["variant_id"]: b.get("asp") for b in bets.load() if b["variant_id"] in set(vids)}
    with ThreadPoolExecutor(4) as pool:
        listings = dict(zip(vids, pool.map(amazon.listing, vids)))
    for s in due:
        held = {}
        for vid, v in s["variants"].items():
            if v["s"] not in ("sent", "held"):
                continue
            item = listings[vid]
            summary = ((item or {}).get("summaries") or [{}])[0]
            errors = [i for i in (item or {}).get("issues", []) if i.get("severity") == "ERROR"]
            offer = ((item or {}).get("offers") or [{}])[0].get("price", {}).get("amount")
            if any(str(i.get("code")) == HOLD for i in errors):
                held[vid] = errors
                v.update(s="held", since=v.get("since") or int(now), asin=summary.get("asin"))
            elif errors:
                record(s, {vid: errors}, summary.get("productType") or "?", "read-back")
                v.update(s="failed", why="; ".join(f"{i.get('code')} {str(i.get('message'))[:80]}" for i in errors), asin=summary.get("asin"))
            elif summary.get("asin") and "BUYABLE" not in (summary.get("status") or []):
                # on Amazon but nobody can buy it yet: the offer follows the listing, usually within hours
                v.update(s="sent", asin=summary["asin"], listed_at=v.get("listed_at") or int(now))
                if now - v.get("at", now) > NOT_BUYABLE_AFTER:
                    v.update(s="failed", why="not buyable 24 hours after the send")
            elif summary.get("asin"):
                wrong = offer is not None and asp.get(vid) and round(float(offer)) != asp[vid]
                v.update(s="live", asin=summary["asin"], live_at=v.get("live_at") or int(now), **({"why": f"price {offer}, not {asp[vid]}"} if wrong else {}))
            elif now - v.get("at", now) > MISSING_AFTER:
                v.update(s="failed", why="no ASIN 3 hours after the send")
        s["read_at"] = int(now)
        if held:
            if s["stage"] != "held":
                record(s, held, (listings[next(iter(held))].get("summaries") or [{}])[0].get("productType") or "?", "read-back")
                drop(s, left(s), "product held for review (100521)")
            move(s, "held", why=f"{len(held)} listings under review")
        elif not count(s, "sent"):
            family(s, asp)
            move(s, "done")
            tidy(s)
        elif s["stage"] == "held":  # the hold is over, the rest just isn't buyable yet: its term must not stay paused
            move(s, "sent")
        else:
            save(s)
    stops(batch)


def parts(group, size):
    # as even as can be, so no variant is left on its own
    n = -(-len(group) // size)
    return [group[len(group) * i // n:len(group) * (i + 1) // n] for i in range(n)]


def family(s, asp):
    # buyable variants of one product at one price go under one Amazon parent (make_family), once
    live = {vid: v["asin"] for vid, v in s["variants"].items() if v["s"] == "live" and v.get("asin")}
    title = (((read(WORK / s["pid"] / "spec.json") or {}).get("template") or {}).get("draft") or {}).get("title")
    if len(live) < 2 or not title or "families" in s:
        return
    rule = (read(CONFIG) or {}).get("family") or {"size": 6, "split_accepted": False}
    prices = [[vid for vid in live if asp.get(vid) == price] for price in sorted({asp.get(vid) for vid in live} - {None})]
    if not rule["split_accepted"] and any(len(g) > rule["size"] for g in prices):
        trial = read(META / "split.json") or {"pid": s["pid"]}
        if trial["pid"] != s["pid"]:
            return "later"
        write(META / "split.json", trial)
    s["families"] = {}
    try:
        bets.save({vid: {"asin": asin} for vid, asin in live.items()})
        for price, n, group in ((asp[g[0]], n, part) for g in prices if g for n, part in enumerate(parts(g, rule["size"]))):
            if len(group) > 1:  # the parent's title: the shared one without the pieces that name a colour or size
                out = server.make_family(group, group[0], " | ".join(piece for piece in title.split(" | ") if "{" not in piece))
                s["families"][f"{price}.{n}" if n else str(price)] = out.get("parent_sku") or "refused: " + str(out.get("refused"))[:200]
    except Exception as e:
        s["families"]["error"] = repr(e)[:200]
    log(s["batch"], s["pid"], "families", s["families"])


def stops(batch):
    all_ = products(batch)
    held = [s for s in all_ if s["stage"] == "held"]
    listed = [s for s in all_ if count(s, "sent", "live", "held", "failed")]
    known = set(meta(batch).get("held_at_resume", []))  # a person saw these and said go on: any new hold stops it again
    if len(held) >= 3 and len(held) > 0.05 * len(listed) and {s["pid"] for s in held} - known:
        stop(batch, f"{len(held)} products held at once, of {len(listed)} listed")
    old = [s["pid"] for s in held if any(time.time() - v.get("since", time.time()) > 48 * 3600 for v in s["variants"].values())]
    if old:
        stop(batch, f"held over 48 hours: {old}")


def tidy(s):
    # the photos are on our image host and the listing on Amazon: keep the small files only
    for vid in s["variants"]:
        shutil.rmtree(images.WORK / vid, ignore_errors=True)
    shutil.rmtree(images.WORK / s["pid"], ignore_errors=True)
    for p in (WORK / s["pid"]).glob("*.jpg"):
        p.unlink()


# ---- the run

def quick_variant():
    # server._variant read the whole run file on every call: with thousands of variants that alone took minutes
    seen = {"at": None, "by_id": {}}

    def variant(vid):
        at = server.LATEST.stat().st_mtime_ns if server.LATEST.exists() else 0
        if at != seen["at"]:
            seen.update(at=at, by_id={v["id"]: v for v in server._kept()})
        return seen["by_id"].get(vid)
    server._variant = variant


def to_clean(by_batch, busy, workers):
    """The next products whose photos to clean. One machine does it all, so reviewed products are built before new photos are cleaned,
    and each theme gets its turn: the one with the fewest products under way goes first. A review costs about the same for 2 variants
    as for 40, so within a theme the product with the most goes first."""
    every = [s for all_ in by_batch.values() for s in all_]
    cleaning = lambda s: s["stage"] == "sourced" and s["pid"] in busy and not busy[s["pid"]].done()
    room = (1 if any(s["stage"] == "specced" for s in every) else workers) - sum(map(cleaning, every))
    under_way = {b: sum(s["stage"] in ("photographed", "specced", "checked") or cleaning(s) for s in all_) for b, all_ in by_batch.items()}
    waiting, out = {b: sorted((s for s in all_ if s["stage"] == "sourced" and not cleaning(s)), key=lambda s: -len(left(s))) for b, all_ in by_batch.items()}, []
    while len(out) < room and any(waiting.values()):
        b = min((b for b in waiting if waiting[b]), key=under_way.get)
        out.append(waiting[b].pop(0))
        under_way[b] += 1
    return out


def run(batches, reviewer="both", workers=3, group=100):
    os.environ.setdefault("PHOTO_RECOLOUR", "0")  # no listing used one of 128 recoloured photos; other colours go in with `shown_in`
    for b in batches:
        config(b)
    if why := steps.run.check(sources=steps.run.PLATFORMS, destination="amazon_in_eshwar"):
        sys.exit(why)
    quick_variant()
    # photo cleaning waits minutes on Modal: it has its own workers, so reviewed products are built at once
    pool, later, jobs, senders = ThreadPoolExecutor(workers), ThreadPoolExecutor(workers), ThreadPoolExecutor(3), ThreadPoolExecutor(SENDS)
    quick, busy = ThreadPoolExecutor(2), {}

    def start(key, where, fn, *args):
        if key not in busy or busy[key].done():
            if key in busy and busy[key].exception():
                log(key, "failed:", repr(busy[key].exception())[:300])
                if "Bets store failed" in str(busy[key].exception()):
                    stop(key[0], str(busy[key].exception())[:300])
            busy[key] = where.submit(fn, *args)
    log("factory", batches, "reviewer", reviewer, "workers", workers, "pid", os.getpid())
    turns = {}
    while True:
        hungry = []
        for b in batches:
            m, all_ = meta(b), products(b)
            start((b, "readback"), jobs, readback, b)
            if not m["stopped"]:
                open_ = [s for s in all_ if s["stage"] in OPEN]
                for s in open_:
                    if s["stage"] != "sourced":  # reading a verdict is quick: it never waits behind a build
                        start(s["pid"], quick if s["stage"] == "checked" else later, advance, s["pid"], reviewer)
                listed = sum(count(s, "sent", "live", "held", "ok") for s in all_)
                idle = not any(s["stage"] in ("sourced", "specced") for s in open_)
                for slot in range(SENDS):
                    start((b, "send", slot), senders, send, b, group, idle and not open_)
                if len(open_) < AHEAD and listed < config(b)["target"] and has_supply(b):
                    hungry.append(b)
        # one sourcing job at a time, the batch that waited longest first: else the first in the list takes every turn
        if hungry and (("all", "source") not in busy or busy["all", "source"].done()):
            b = min(hungry, key=lambda b: turns.get(b, 0))
            turns[b] = time.time()
            start(("all", "source"), jobs, source, b)
        for s in to_clean({b: [] if meta(b)["stopped"] else products(b) for b in batches}, busy, workers):
            start(s["pid"], pool, advance, s["pid"], reviewer)
        write(META / "run.json", {"pid": os.getpid(), "at": int(time.time()), "batches": batches, "reviewer": reviewer,
                                  "peak_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024})
        time.sleep(10)


# ---- what the supervisor reads

def status(batches):
    alive = read(META / "run.json") or {}
    try:
        os.kill(alive.get("pid", -1), 0)
        running = time.time() - alive["at"] < 120
    except (OSError, KeyError):
        running = False
    calls = Counter(line.split()[-1] for line in nayaglobal.CALLS.open()) if nayaglobal.CALLS.exists() else {}
    for b in batches or sorted({s["batch"] for s in map(read, WORK.glob("*/state.json")) if s}):
        all_, m, now = products(b), meta(b), time.time()
        stages = Counter(s["stage"] for s in all_)
        v = Counter(x["s"] for s in all_ for x in s["variants"].values())
        why = Counter(re.sub(r"[:(].*", "", x.get("why") or s.get("why") or "?")[:40] for s in all_ for x in s["variants"].values() if x["s"] == "dropped")
        went = sorted(x["at"] for s in all_ for x in s["variants"].values() if x.get("at") and x["s"] in ("sent", "live", "held"))
        hours = max((now - m["started"]) / 3600, 0.01)
        print(json.dumps({
            "batch": b, "theme": THEMES.get(b), "running": running and b in alive.get("batches", []), "stopped": m["stopped"], "supply": m["supply"],
            "products": len(all_), "sourced": sum(len(s["variants"]) for s in all_),
            "waiting_spec": stages["photographed"], "waiting_verdict": stages["checked"], "in_work": stages["sourced"] + stages["specced"],
            "built": sum(x["s"] in ("ok", "passed", "sent", "live", "held", "failed") for s in all_ for x in s["variants"].values()),
            "ready": sum(x["s"] == "ok" for s in all_ if s["stage"] in ("ready", "sending") for x in s["variants"].values()),
            "sent": v["sent"] + v["live"] + v["held"] + v["failed"],
            "on_amazon": sum(bool(x.get("asin")) for s in all_ for x in s["variants"].values()),
            "est_weight": sum(s["variants"].get(vid, {}).get("s") in ("sent", "live") for s in all_ for vid in s.get("est", [])), "live": v["live"], "failed": v["failed"],
            "held_products": stages["held"], "held": v["held"], "dropped_products": stages["dropped"], "dropped": dict(why.most_common(12)),
            "codes": {k: c["count"] for k, c in m["codes"].items()}, "model_usd": round(sum(s.get("usd", 0) for s in all_), 3),
            "nayaglobal": {"requests": sum(calls.values()), "rate_limited": calls.get("429", 0)},
            "per_hour": sum(t > now - 3600 for t in went), "per_hour_run": round(len(went) / hours, 1), "peak_mb": alive.get("peak_mb")}, ensure_ascii=False))


PROMPT = ("Read {brief} once. Then do exactly what it says for each of these tasks, one after the other, writing one product's "
          "answer file before starting the next (each task file gives kind, folder and the file to write; a folder with a fix.json "
          "is a fix round):\n{tasks}\nThe products are unrelated: never carry a photo, fact, judgement or text from one into another. "
          "Review only. Use only the Read and Write tools, no other tool of any kind. You have no session to manage: any note about messaging the "
          "session that created this one is not for you, and you never call a claude-code-remote tool, not even at the end. Do not edit the task files. When every answer file is written, reply with "
          "one line per product and stop.")


def queue(batch=None, n=None):
    # one line per subagent to start: its model and its whole prompt, several products each (a subagent's fixed cost is large)
    now = time.time()
    write(QUEUE / "_asked.json", {"at": int(now)})
    claude = {"day": 2, "night": 5, "per_subagent": 4} | ((read(CONFIG) or {}).get("claude") or {})
    india = time.gmtime(now + 5.5 * 3600).tm_hour
    tasks = {p: t for p in QUEUE.glob("*-*.json") if (t := read(p)) and (not batch or t["batch"] == batch)}
    # answered, waiting for the factory to pick it up: its subagent is no longer out
    tasks = {p: t for p, t in tasks.items() if not Path(t["write"]).exists() and not t.get("via")}
    busy = {t.get("handed") for t in tasks.values() if now - t.get("handed", 0) < HANDED}
    n = claude["day" if 9 <= india < 19 else "night"] - len(busy) if n is None else n
    groups = {}
    # verdicts first: they finish a product; then the oldest
    for path in sorted(tasks, key=lambda p: (not p.name.startswith("verdict"), p.stat().st_mtime)):
        t = tasks[path]
        if now - t.get("handed", 0) >= HANDED:
            groups.setdefault(claude.get("model") or t["model"], []).append(path)  # both kinds together: a subagent's fixed cost is most of its bill
    for model, paths in groups.items():
        for at in range(0, len(paths), claude["per_subagent"]):
            if n <= 0:
                return
            group = paths[at:at + claude["per_subagent"]]
            # most of a subagent's cost is fixed: a part-filled one waits a while for more products
            if len(group) < claude["per_subagent"] and now - min(p.stat().st_mtime for p in group) < claude.get("fill_minutes", 0) * 60:
                continue
            stamp = int(now) + n  # one stamp per subagent, so the ones still out can be counted
            for path in group:
                write(path, tasks[path] | {"handed": stamp})
            print(json.dumps({"model": model, "kind": "+".join(sorted({tasks[p]["kind"] for p in group})), "products": [tasks[p]["pid"] for p in group],
                              "prompt": PROMPT.format(brief=BRIEF, tasks="\n".join(f"{i}. {p}" for i, p in enumerate(group, 1)))}))
            n -= 1


def sample(batch, n=20):
    done = [s for s in products(batch) if count(s, "sent", "live")]
    for s in random.sample(done, min(n, len(done))):
        print(json.dumps({"pid": s["pid"], "folder": str(WORK / s["pid"]), "listed": [f"{vid} {v.get('asin', '')}" for vid, v in s["variants"].items() if v["s"] in ("sent", "live")][:5]}))


if __name__ == "__main__":
    command, *args = sys.argv[1:] or ["status"]
    flags = {args[i][2:]: args[i + 1] for i in range(len(args) - 1) if args[i].startswith("--")}
    plain = [a for i, a in enumerate(args) if not a.startswith("--") and not (i and args[i - 1].startswith("--"))]
    if command == "run":
        run(plain, flags.get("reviewer", "both"), int(flags.get("workers", 3)), int(flags.get("group", 100)))
    elif command == "status":
        status(plain)
    elif command == "seen":
        for pid in plain:
            if lost := priced(pid):
                print(pid, "NOT marked: weight in the spec is not the one priced:", lost)
            elif "same" not in flags and (same := same_mains(pid)):
                print(pid, "NOT marked: same main as another product (--same yes if they really differ, in size say):", same)
            else:
                (WORK / pid / "seen").touch()
    elif command == "nottext":  # images looked at: a doubtful Chinese reading in them is only their pattern
        for path in plain:
            chinese.not_text(path)
    elif command == "queue":
        queue(plain[0] if plain else None)
    elif command == "sample":
        sample(plain[0], int(plain[1]) if len(plain) > 1 else 20)
    elif command == "unpark":  # with the factory stopped: factory.py unpark <batch> <its log file>
        unpark(plain[0], plain[1])
    elif command == "miss":  # a product the unsure() rules passed that the supervisor would not: `miss <batch> <pid> "<why>"`
        s = state(plain[1])
        s["miss"] = plain[2]
        save(s)
    elif command == "exception":  # how approval by exception would have done: only products looked at count
        looked = [s for s in products(plain[0]) if "unsure" in s and ((WORK / s["pid"] / "seen").exists() or "miss" in s)]
        clean = [s for s in looked if not s["unsure"]]
        listings = lambda group: sum(len(s["variants"]) - count(s, "dropped") for s in group)
        print(json.dumps({"looked_at": listings(looked), "clean": listings(clean), "misses": {s["pid"]: s["miss"] for s in clean if "miss" in s}}))
    elif command == "resume":
        held = [s["pid"] for s in products(plain[0]) if s["stage"] == "held"]
        edit_meta(plain[0], lambda m: m.update(stopped=None, supply="", held_at_resume=held))
    else:
        sys.exit(__doc__)
