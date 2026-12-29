import json
import re
import time
from datetime import datetime
from pathlib import Path

from . import funnel, onecall
from .config import ROOT

# The OpenRouter reviewer behind scripts/factory.py: the brief the Claude subagents get, one stateless call per step.
WORK = ROOT / "runs/batch"
BRIEF = ROOT / "scripts/factory_brief.md"
PER_SHEET, OWN_SHEETS, OTHERS, BUILT_SHEETS = 16, 6, 16, 6

ALONE = """
YOU WORK ALONE, IN ONE REPLY. You cannot read or write files: the files the brief names follow as JSON, and the photos are
on the attached sheets, every tile under a red label. Wherever the brief asks for a photo's path, write its label ("A3",
"B2"); code puts the path back. Reply with the JSON object only.
Nobody looks after you unless you write "doubt", so write one, and still give your best answer, when:
- a tag, patch, plate, badge, zip pull, label, card or print carries a mark or lettering you cannot read, or cannot tell
  from a brand name; or a pattern may copy a famous brand's;
- a drawing or figure may be a known character;
- you cannot tell what one unit is (a pair, a set, what comes with it);
- "brand_read_by_ocr" is not empty and you cannot see where that name is.
Prefer dropping a doubtful image to doubting the product while 3 images remain (drawn size, box and features images
count): don't pick a photo showing another colour without "shown_in", a group photo of several colours as a variant's
image, or a photo with a branded prop; write no claim in a caption or the text (waterproof, water-resistant, non-toxic,
load in kg, a material) that the supplier's data does not state.
Drop without a doubt what is plain to see: a readable brand name or a logo on the product or its pack on every variant, a
known character, Chinese on the product, a restricted kind. When only some variants carry it, leave those out under
"dropped" and list the rest."""
MARKS = """
Before anything else look at every A and B tile for what is ON the product or its pack: a sewn tag or patch, a plate, a
badge, embossing, a printed name, a logo, a drawn figure, Chinese. Start your reply with "marks", one entry for each (an
empty list when there is none):
"marks": [{"where": "A3", "what": "leather patch with small lettering, front", "kind": "brand", "variants": "all"}]
kind is "brand" (a name or logo of a maker or shop, also one you can't read: a patch or plate with lettering is a brand
unless it plainly says something else), "character" (a figure from a film, cartoon, game or toy line, or one that looks
like one), "chinese", "unreadable" (you can't tell which) or "plain" (ordinary words or a pattern, e.g. "Hello Weekend").
The keys the brief asks for ("template", "variants", "dropped", "drop", "doubt") follow "marks" at the top level of the
same object, not inside another key. variants is "all" or the ids that carry it. Text laid over a photo by the seller is not on the product: leave it out."""
SPEC_SHEETS = """
Sheets: A labels are each variant's own photo (its main), B labels the product's other cleaned photos, and the last sheet,
when its tiles are numbered without a letter, the supplier's description images: read them for sizes, weights and names,
never use them as photos."""


def _read(path):
    return json.loads(Path(path).read_text()) if Path(path).exists() else None


def _brief(kind):
    _, spec, verdict = re.split(r"^## kind: (?:spec|verdict).*$", BRIEF.read_text(), flags=re.M)
    return f"You review one product for Amazon.in. This step: {kind}.\n" + (spec if kind == "spec" else verdict) + ALONE


def _swap(x, names):
    # every "photo" value that is a key of names becomes its value: labels to paths on the way out, paths to labels on the way in
    if isinstance(x, dict):
        return {k: names.get(v, v) if k == "photo" and isinstance(v, str) else _swap(v, names) for k, v in x.items()}
    return [_swap(v, names) for v in x] if isinstance(x, list) else x


def _ask(pid, kind, text, sheets):
    for attempt in range(3):  # a reset connection or an unparsable reply is tried again; the spend cap is not
        try:
            result, usage = onecall.ask({"text": text, "sheets": sheets, "facts": {"variants": []}}, check=lambda r, facts: r)
            if isinstance(result, dict):
                break
            raise ValueError("the reply is not a JSON object")
        except Exception as e:
            if attempt == 2 or "spend cap" in str(e):
                raise
            time.sleep(5 * (attempt + 1))
    (WORK / pid / "review").mkdir(exist_ok=True)
    (WORK / pid / "review" / f"{kind}_reply.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    cost = WORK / pid / "review_cost.json"
    cost.write_text(json.dumps((_read(cost) or []) + [{"kind": kind, "at": datetime.now().isoformat(timespec="seconds")} | usage], indent=1))
    return result, usage["usd"] or 0


def _marks(marks, ids):
    # the model lists what it sees on the product; code decides: brand, character or Chinese drops, unreadable is a doubt
    marked, unsure = {}, []
    for m in marks if isinstance(marks, list) else []:
        if not isinstance(m, dict) or m.get("kind") in (None, "plain"):
            continue
        note = f"{m.get('kind')} on the product: {m.get('what')} ({m.get('where')})"
        if m["kind"] == "unreadable":
            unsure.append(note)
            continue
        on = m.get("variants")
        for vid in ids if not isinstance(on, list) else [str(v) for v in on]:
            if vid in ids:
                marked.setdefault(vid, note)
    return marked, "; ".join(unsure)[:300]


def spec(pid):
    """What `batch.py build` takes (template, variants), plus "dropped", "drop" (whole product), "doubt" and "usd"."""
    folder = WORK / pid
    packet, photos = _read(folder / "packet.json"), _read(folder / "photos.json")
    hints, fix = _read(folder / "hints.json") or {}, _read(folder / "fix.json")
    wanted = set((fix or {}).get("only_variants") or hints.get("variants_to_list") or [v["id"] for v in photos])
    photos = [v for v in photos if v["id"] in wanted]
    own = {v["id"]: v["photos"][0] if v["photos"] and not any(Path(d["photo"]).name == "01.jpg" for d in v["dropped"]) else None
           for v in photos}
    tiles = list(dict.fromkeys(p for p in own.values() if p))[:PER_SHEET * OWN_SHEETS]
    translated = {p for v in photos for p in v.get("translated") or []}
    rest = dict.fromkeys(p for v in photos for p in v["photos"] if p not in tiles)
    rest = sorted(rest, key=lambda p: p in translated)[:OTHERS]  # clean photos first (the image ladder)
    labels = {f"A{i + 1}": p for i, p in enumerate(tiles)} | {f"B{i + 1}": p for i, p in enumerate(rest)}
    back = {p: l for l, p in labels.items()}
    white = {back[p] for v in photos for p in v.get("already_white") or [] if p in back}
    sheets = [onecall.sheet(tiles[i:i + PER_SHEET], "A", folder / "review" / f"own{i // PER_SHEET + 1}.jpg", start=i)
              for i in range(0, len(tiles), PER_SHEET)]
    if rest:
        sheets.append(onecall.sheet(rest, "B", folder / "review" / "others.jpg"))
    if described := (packet.get("sheets") or {}).get("description"):
        sheets.append(described)
    text = list(dict.fromkeys(t for v in photos for t in v["text"]))
    brand = funnel._alnum(funnel.supplier_brand({"brand": packet.get("brand_field")}))
    files = {
        "packet.json": {k: v for k, v in packet.items() if k not in ("sheets", "variant_sheet_order", "description_photos", "variants")}
        | {"variants": [v for v in packet["variants"] if v["id"] in wanted]},
        "photos.json": {"variants": [{"id": v["id"], "options": v.get("options"), "photo": back.get(own[v["id"]]),
                                      "dropped": sorted({d["why"] for d in v["dropped"]})[:4]} for v in photos],
                        "already_white": sorted(white), "translated": sorted(back[p] for p in translated if p in back),
                        "text": text[:150], "brand_read_by_ocr": [t for t in text if len(brand) >= 4 and funnel._near(brand, funnel._alnum(t))][:6]},
        "hints.json": {k: v for k, v in hints.items() if k != "sheets"}}
    if fix:
        files["fix.json"] = fix | {"previous_spec": _swap(_read(fix["previous_spec"]), back)}
    got, usd = _ask(pid, "spec", _brief("spec") + MARKS + SPEC_SHEETS + "\n\n" + json.dumps(files, ensure_ascii=False), sheets)
    for inner in [v for v in got.values() if isinstance(v, dict) and "template" in v]:  # nested under "write" or "spec.json"
        got = {k: v for k, v in got.items() if v is not inner} | inner
    got = _swap(got, labels) | {"usd": usd}
    marked, unsure = _marks(got.get("marks"), list(own))
    if unsure and not got.get("doubt"):
        got["doubt"] = unsure
    if len(marked) == len(own) and not got.get("drop"):
        got["drop"] = next(iter(marked.values()))
    if got.get("drop"):
        return got
    if not isinstance(got.get("variants"), dict) or not isinstance(got.get("template"), dict):
        return {"doubt": got.get("doubt") or "the reviewer gave no template or variants", "usd": usd}
    lost = {vid: "no clean photo of this variant" for vid, p in own.items() if p not in tiles} | marked
    for vid, v in got["variants"].items():  # a main is the variant's own photo (or its _plain copy), never a guess
        if vid in own and vid not in lost and v.get("photo") not in next(x["photos"] for x in photos if x["id"] == vid):
            v["photo"] = own[vid]
    got["variants"] = {vid: v for vid, v in got["variants"].items() if vid in own and vid not in lost}
    got["dropped"] = lost | (got.get("dropped") or {})
    if not got["variants"]:
        return {"drop": "no variant passed: " + json.dumps(got["dropped"], ensure_ascii=False)[:150], "usd": usd}
    return got


def verdict(pid):
    """{"ok": [variant ids], "drop": {id: why}, "redo": {id: what}, "drop_images": {id or "*": [file names]}}, plus "doubt" and "usd"."""
    folder = WORK / pid
    drafts = _read(folder / "drafts.json")
    seen = {}
    for d in drafts.values():  # identical images are shown once, the mains first
        for p in d["photos"]:
            seen.setdefault(Path(p).read_bytes(), p)
    shown = sorted(seen.values(), key=lambda p: Path(p).name != "main.jpg")[:12 * BUILT_SHEETS]
    label = {Path(p).read_bytes(): f"T{i + 1}" for i, p in enumerate(shown)}
    sheets = [onecall.sheet(shown[i:i + 12], "T", folder / "review" / f"built{i // 12 + 1}.jpg", start=i) for i in range(0, len(shown), 12)]
    files = {"drafts.json": {vid: {"title": d["title"], "bullets": d["bullets"], "description": d["description"][:300],
                                   "images": {label.get(Path(p).read_bytes(), "not shown"): Path(p).name for p in d["photos"]}}
                             for vid, d in drafts.items()}}
    got, usd = _ask(pid, "verdict", _brief("verdict") + "\nEach variant's \"images\" names its tiles (label: file name), main first."
                    "\n\n" + json.dumps(files, ensure_ascii=False), sheets)
    ok = [vid for vid in got.get("ok") or [] if vid in drafts]
    said = set(ok) | set(got.get("drop") or {}) | set(got.get("redo") or {})
    unseen = {vid for vid, d in files["drafts.json"].items() if "not shown" in d["images"]}
    names = {l: Path(p).name for l, p in zip(label.values(), shown)}  # tile labels back to image file names
    images = {vid: sorted({names.get(x, x) for x in xs}) for vid, xs in (got.get("drop_images") or {}).items() if isinstance(xs, list)}
    return {"ok": [v for v in ok if v not in unseen], "redo": got.get("redo") or {}, "drop_images": images,
            "drop": (got.get("drop") or {}) | {vid: "not answered by the reviewer" for vid in drafts if vid not in said}
            | {vid: "too many images for one review" for vid in unseen if vid in ok},
            **({"doubt": got["doubt"]} if got.get("doubt") else {}), "usd": usd}
