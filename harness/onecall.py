import base64
import hashlib
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

import httpx
from PIL import Image, ImageDraw

from . import drawn, images
from .config import ROOT, env

# One stateless call reviews a whole product: the gating rules, the facts and the photos on contact sheets in, JSON out.
MODEL = "anthropic/claude-haiku-5.5"  # 29 Dec 2026 test of 50 decided products: cheapest, and the only one to catch the brand drops
LOG = ROOT / "logs" / "review_calls.jsonl"
TILE, PER_SHEET, OWN_SHEETS, OTHERS, DESCRIPTION = 512, 16, 2, 16, 8
REASONS = ("brand", "character", "chinese", "restricted", "photos", "other")

BRIEF = """You review ONE supplier product (1688, via Nayaglobal) for listing on Amazon.in under our own brand. Judge only from the
facts and the photo sheets below. Reply with one JSON object, nothing else.

SHEETS (each photo has a red label)
A1, A2 ...: each variant's own photo (the facts say which variant owns which). It becomes that variant's main image.
B1, B2 ...: the product's other photos, already cleaned by code (Chinese captions translated or painted out).
D1, D2 ...: the supplier's description images, NOT cleaned. Chinese there is normal. Read them for size tables, weights,
what is in the box and for any brand or maker's name. They are never used as listing images.
"photo_text" and "description_photo_text" are what OCR read off the A/B and the D photos; it misreads, so confirm on the
photo before acting on it.

DROP THE WHOLE PRODUCT (product.decision "drop") for:
- "brand": a brand name, logo, maker's or shop's name on the product itself or on what ships with it (print, sewn or
  rubber patch, tag, label, zip pull, metal plate, bead, lining, card, band, box), on every variant. Also a copy or
  look-alike of a famous brand or designer pattern (monogram canvas, house check, swoosh, sports league or team).
  Zoom in on tags, plates and prints: these names are small. A logo or shop name only stamped over the photo (a
  watermark in a corner) is not on the product: drop that photo, and the product only if no clean photo is left.
  When "supplier_brand_field" or the first word of the title is a brand name, look for it
  ("supplier_brand_read_by_ocr" says where OCR read it): on the product or its pack, or heading a D photo as the
  product's own name ("SOMA laces"), it drops the product. A company, factory or shop name in a D photo's banner or
  footer (… Co., Ltd, 有限公司, 厂, 店) or a watermark is not a brand on the product: ignore it.
  A watermark on the plain background of an A photo, clear of the product, is cut away by code: keep the variant and
  say so in "notes". Another company's branded goods beside ours (a shoe, phone, appliance) make a B photo unusable,
  not the product; on A photos the background and props are cut away, so only what is on the product counts.
  If only some variants' prints carry a name or character (tote bags with different prints), drop those variants
  and list the others.
- "character": a licensed or famous character or design (Disney, Sanrio, Marvel, anime, game or cartoon characters,
  look-alikes included), or a copy of a famous protected design.
- "chinese": Chinese (or other non-English script) printed on the product itself or on what ships with it.
- "restricted": anything with a battery, rechargeable or USB powered, Bluetooth or wireless, mains electric; jewellery
  that is worn; children's toys, colouring or craft kits made for children (pet toys are fine); weapons, knives, blades, scissors, tactical gear; glass,
  ceramic or mirror; e-cigarettes, lighters; disposable items; medicines, food, cosmetics or liquids.
- "photos": only 3D renders or drawings and no real photo of what ships. Few photos is NOT a reason: the script draws
  size, detail and box images from the own photo, so one clean own photo per variant is enough.
- "other": anything else that makes it unlistable (say what).
Drop for what is really there, not for a suspicion. If it is on some variants only, keep the product and drop those
variants. Generic words printed as decoration ("LUNCH BAG", "Good Day", "PET") are not brands.

PER VARIANT (variants[].decision "list" or "drop")
Drop a variant when: it has no own photo ("own_photo": null, give "why": "no own photo"); its own photo shows several colours or designs together and not this one
alone; shows a different product or colour than its option says; or this variant's print carries a brand, character or
Chinese. Otherwise list every variant: never drop for low demand, missing size or doubt about price.

IMAGES
Pick up to 4 B photos for images 2-5: the product in use first, then details, scale, what is in the box. Each gets a
factual caption of at most 60 characters. Leave out and name in "drop_photos": any B photo with a brand, logo,
watermark or Chinese left on it, misspelt or garbled text, a collage that is mostly text, a near duplicate of a chosen
one, a group of colours we may not sell, or one that does not clearly show this product. In-use photos may show
another colour of the same product. A pet using a pet product is fine; people are fine; no revealing clothing.
Dropping B photos never drops the product or a variant: with none left, "images" is simply empty.

TEXT (customer text: English only, factual, no brand or character names, no supplier names, no claims like
"waterproof" unless the facts back them, no promotional words such as best, hot sale, free, new)
- brand: "BLUETAILS" for animal products, "BLUEGEARS" for car and bike items, "BlueSailor" for everything else.
- title: at most 150 characters, pieces separated by " | ": brand, product type, key spec, key feature, then
  "{color}" and/or "{size}" where the variant's own value belongs. No word more than twice, none of ! $ ? _ { } ^
  other than those two placeholders.
- bullets: exactly 5, each "Short Lead: fact", at most 150 characters. Bullet 1 says exactly what the buyer gets:
  this variant's "{color}"/"{size}" and the pack count. Accessories say what is not included.
- description: 160 to 180 words (it must come to 900-1,100 characters), plain text, one paragraph.
- keywords: search terms under 240 characters, space separated, no brand names, no words from the title.
- hsn: the 8-digit Indian HSN code. product_type_keywords: 2-4 words to look up Amazon's product type.
- per variant, "color" and "size": the option values in clean English (no codes such as "158#", no Chinese); "" if
  the product has no such option.
- size_cm: [length, width, height] of one unit if a figure is in the facts, photo_text or on a photo, with
  "size_source" naming where; otherwise your estimate from the photos with "size_source": "estimate".
- weight_g only if a photo or size table states it (with "weight_source"), else null. Never guess a weight.

JSON
{"product": {"decision": "list" | "drop", "reason": null | "brand" | "character" | "chinese" | "restricted" | "photos" | "other",
  "why": "one sentence naming what you saw and on which photo"},
 "variants": [{"v": 1, "decision": "list" | "drop", "why": "", "color": "", "size": ""}],
 "images": [{"photo": "B2", "caption": ""}], "drop_photos": [{"photo": "B5", "why": ""}],
 "brand": "", "title": "", "bullets": ["", "", "", "", ""], "description": "", "keywords": "", "hsn": "",
 "product_type_keywords": "", "size_cm": [0, 0, 0], "size_source": "", "weight_g": null, "weight_source": "",
 "pack_count": 1, "notes": "anything a person should check"}
Every variant in the facts appears once in "variants". When the product is dropped, the text fields may be empty."""


def _md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def sheet(paths, prefix, out, start=0, tile=TILE):
    cols = min(4, len(paths))
    rows = (len(paths) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * tile, rows * tile), "white")
    draw = ImageDraw.Draw(canvas)
    for i, p in enumerate(paths):
        im = images._rgb(p)
        im.thumbnail((tile - 8, tile - 44))
        x, y = (i % cols) * tile, (i // cols) * tile
        canvas.paste(im, (x + (tile - im.width) // 2, y + 40))
        draw.text((x + 8, y + 4), f"{prefix}{start + i + 1}", fill=(220, 0, 0), font=drawn._font(30))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=88)
    return str(out)


def _plain(html, limit=1200):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", html or "")).strip()
    return text[:limit]


def packets(variants, cleaned, description=(), folder=None, description_text=(), brand_read=()):
    """One packet per call: {"facts", "sheets", "labels"}. variants: Nayaglobal's, of one product. cleaned: {variant id:
    {"kept", "dropped", "text"}} as photos.for_product gives it. A product with more own photos than two sheets hold
    is split into several calls."""
    first = variants[0]
    folder = Path(folder or images.WORK / first["product_id"] / "review")
    own = {}
    for v in variants:
        r = cleaned[v["id"]]
        lost = any(Path(d["photo"]).name == "01.jpg" for d in r["dropped"])
        own[v["id"]] = r["kept"][0] if v.get("image") and r["kept"] and not lost else None
    taken = {_md5(p) for p in own.values() if p}
    others = {}
    for v in variants:
        r = cleaned[v["id"]]
        for p in r["kept"][1:] if own[v["id"]] else r["kept"]:
            if (key := _md5(p)) not in taken:
                others.setdefault(key, p)
    others, description = list(others.values())[:OTHERS], list(description)[:DESCRIPTION]
    shared = {"title": first["title"], "category": first.get("category"), "supplier_brand_field": first.get("brand"),
              "attributes": first.get("attributes"), "supplier_bullets": first.get("bullet_points"),
              "description_text": _plain(first.get("description")),
              "photo_text": list(dict.fromkeys(t for v in variants for t in cleaned[v["id"]]["text"]))[:150],
              "description_photo_text": list(description_text)[:80], "supplier_brand_read_by_ocr": list(brand_read)[:6],
              "photos_dropped_by_code": sorted({d["why"] for v in variants for d in cleaned[v["id"]]["dropped"]})[:10]}
    groups = [[]]  # variants sharing one own photo share its tile; a call shows at most two sheets of them
    for v in variants:
        key = _md5(own[v["id"]]) if own[v["id"]] else None
        seen = {k for _, k in groups[-1] if k}
        if key and key not in seen and len(seen) == PER_SHEET * OWN_SHEETS:
            groups.append([])
        groups[-1].append((v, key))
    out = []
    for g, group in enumerate(groups):
        order = list(dict.fromkeys(k for _, k in group if k))
        tiles = [next(own[v["id"]] for v, key in group if key == k) for k in order]
        labels = {f"A{i + 1}": p for i, p in enumerate(tiles)}
        labels |= {f"B{i + 1}": p for i, p in enumerate(others)} | {f"D{i + 1}": p for i, p in enumerate(description)}
        sheets = [sheet(tiles[i:i + PER_SHEET], "A", folder / f"own{g + 1}_{i // PER_SHEET + 1}.jpg", start=i)
                  for i in range(0, len(tiles), PER_SHEET)]
        if others:
            sheets.append(sheet(others, "B", folder / "others.jpg"))
        if description:
            sheets.append(sheet(description, "D", folder / "description.jpg"))
        facts = shared | {"variants": [
            {"v": n + 1, "id": v["id"], "options": v.get("options"), "own_photo": f"A{order.index(key) + 1}" if key else None,
             "weight_g": round((v.get("weight_kg") or 0) * 1000), "price_rs": v.get("asp"), "dimensions": v.get("dimensions")}
            for n, (v, key) in enumerate(group)]}
        out.append({"facts": facts, "sheets": sheets, "labels": labels})
    return out


def spent():
    # today's dollars: the cap is a day's, so an unattended run can't empty the key
    if not LOG.exists():
        return 0.0
    today = datetime.now().date().isoformat()
    return sum(r.get("usd") or 0 for r in map(json.loads, filter(str.strip, LOG.read_text().splitlines())) if r["at"].startswith(today))


def _json(text):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def ask(packet, model=None, post=None, check=None):
    """The one call. Returns (result, usage): usage has prompt and completion tokens and the dollars OpenRouter charged."""
    model = model or os.environ.get("REVIEW_MODEL", MODEL)
    cap = float(os.environ.get("REVIEW_CAP_USD", "50"))
    if (used := spent()) >= cap:
        raise RuntimeError(f"review spend cap: ${used:.2f} of ${cap:.2f} used today")
    data = lambda p: "data:image/jpeg;base64," + base64.b64encode(Path(p).read_bytes()).decode()
    content = [{"type": "text", "text": packet.get("text") or BRIEF + "\n\nFACTS\n" + json.dumps(packet["facts"], ensure_ascii=False)}]
    content += [{"type": "image_url", "image_url": {"url": data(s)}} for s in packet["sheets"]]
    body = {"model": model, "messages": [{"role": "user", "content": content}], "temperature": 0,
            "response_format": {"type": "json_object"}, "usage": {"include": True}}
    if effort := os.environ.get("REVIEW_REASONING"):  # thinking tokens are most of a larger model's bill
        body["reasoning"] = {"effort": effort}
    post = post or (lambda b: httpx.post("https://openrouter.ai/api/v1/chat/completions", json=b, timeout=300,
                                         headers={"Authorization": "Bearer " + env("OPENROUTER_API_KEY")}))
    result, error, usage, start = None, None, {}, time.time()
    for wait in (5, 20, None):
        reply = post(body)
        if reply.status_code in (429, 500, 502, 503, 529) and wait:
            time.sleep(wait)
            continue
        answer = reply.json()
        usage = answer.get("usage") or {}
        try:
            result, error = (check or checked)(_json(answer["choices"][0]["message"]["content"]), packet["facts"]), None
        except (KeyError, ValueError, TypeError) as e:
            error = f"{type(e).__name__}: {e}"[:200] + " " + json.dumps(answer.get("error") or "")[:200]
        _log(model, packet, usage, error, time.time() - start)
        if result or wait is None:
            break
    if result is None:
        raise RuntimeError("no usable review: " + str(error))
    return result, {"model": model, "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
                    "usd": usage.get("cost"), "seconds": round(time.time() - start, 1)}


def repair(result, problems, model=None, post=None):
    """A second, text-only call, only when the draft text breaks a length or format rule. Returns (result, usage)."""
    keys = ("brand", "title", "bullets", "description", "keywords", "hsn")
    text = ("Fix this Amazon listing draft and reply with the same JSON keys only. Problems: " + "; ".join(problems) +
            ". Rules: title at most 150 characters keeping {color} and {size}; exactly 5 bullets of at most 150 characters; "
            "description 900-1,100 characters (160-180 words); keywords under 240 characters; hsn 8 digits; brand one of "
            "BLUETAILS (animals), BLUEGEARS (car, bike), BlueSailor (other). English only.\n" +
            json.dumps({k: result.get(k) for k in keys}, ensure_ascii=False))
    packet = {"facts": {"variants": []}, "sheets": [], "text": text}
    fixed, usage = ask(packet, model, post, check=lambda r, facts: r)
    return result | {k: fixed[k] for k in keys if fixed.get(k)}, usage


def _log(model, packet, usage, error, seconds):
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps({"at": datetime.now().isoformat(timespec="seconds"), "model": model, "error": error,
                            "variants": [v["id"] for v in packet["facts"]["variants"]], "seconds": round(seconds, 1),
                            "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
                            "usd": usage.get("cost")}) + "\n")


def checked(result, facts):
    """The reply in a known shape, or ValueError. A variant the model left out is dropped: nothing lists unreviewed."""
    product = result["product"]
    if product["decision"] not in ("list", "drop"):
        raise ValueError(f"decision {product['decision']!r}")
    if product["decision"] == "drop" and product.get("reason") not in REASONS:
        product["reason"] = "other"
    said = {int(v["v"]): v for v in result.get("variants") or []}
    variants = []
    for f in facts["variants"]:
        v = said.get(f["v"]) or {"decision": "drop", "why": "not in the reply"}
        drop = product["decision"] == "drop" or v.get("decision") != "list" or not f["own_photo"]
        variants.append({"v": f["v"], "id": f["id"], "decision": "drop" if drop else "list", "why": v.get("why") or "",
                         "color": v.get("color") or "", "size": v.get("size") or ""})
    if product["decision"] == "list" and not any(v["decision"] == "list" for v in variants):
        product |= {"decision": "drop", "reason": "photos", "why": "no variant passed: " + (product.get("why") or "")}
    return result | {"product": product, "variants": variants}


def text_problems(result):
    """What the listing code would refuse in the draft text (R47-R52), before any image is built."""
    problems = []
    title, bullets = result.get("title") or "", result.get("bullets") or []
    filled = title.replace("{color}", "").replace("{size}", "")
    if not title or len(title) > 150 or re.search(r"[!$?_{}^¬¦]", filled):
        problems.append("title")
    if len(bullets) != 5 or any(len(b) > 150 for b in bullets):
        problems.append("bullets")
    if not 900 <= len(result.get("description") or "") <= 1100:
        problems.append(f"description {len(result.get('description') or '')} characters")
    if len((result.get("keywords") or "").encode()) >= 250:
        problems.append("keywords")
    if not re.fullmatch(r"\d{8}", str(result.get("hsn") or "")):
        problems.append("hsn")
    if result.get("brand") not in ("BLUETAILS", "BLUEGEARS", "BlueSailor"):
        problems.append("brand")
    if re.search(r"[\u3400-\u9fff]", " ".join([title, *bullets, result.get("description") or "", result.get("keywords") or ""])):
        problems.append("Chinese in the text")
    return problems


def template(result, packet, product_type, batch=None):
    """build_product's template and per-variant values from a passing review: (template, {variant id: values})."""
    labels = packet["labels"]
    own = {f["id"]: labels[f["own_photo"]] for f in packet["facts"]["variants"] if f["own_photo"]}
    dropped = {d["photo"] for d in result.get("drop_photos") or []}
    shots = [{"kind": "inuse", "photo": labels[i["photo"]], "caption": i["caption"][:60], "shown_in": None}
             for i in result.get("images") or [] if i["photo"].startswith("B") and i["photo"] in labels and i["photo"] not in dropped][:4]
    size, estimated = result.get("size_cm"), result.get("size_source") == "estimate"
    if size and all(size) and not estimated:
        shots.append({"kind": "size", "photo": "{built_main}", "dims": size, "width_cm": size[0]})
    listed = [v for v in result["variants"] if v["decision"] == "list"]
    extra = {k: ["{" + k + "}"] for k in ("color", "size") if all(v[k] for v in listed)}  # an option the product lacks is left out
    draft = {k: result[k] for k in ("title", "bullets", "description", "keywords", "hsn", "brand")} | {
        "product_type": product_type, "extra": extra, **({"batch": batch} if batch else {})}
    if result.get("weight_g") and result.get("weight_source"):
        draft |= {"weight_g": result["weight_g"], "weight_source": result["weight_source"]}
    values = {v["id"]: {"photo": own[v["id"]], "color": v["color"], "size": v["size"],
                        "main": {"mode": "pad" if images.is_white(own[v["id"]]) else "cutout"}} for v in listed}
    made = {"main": {}, "images": shots, "draft": draft, "notes": "one-call review: " + (result.get("notes") or "")[:300],
            "photo_notes": "Real supplier photos; main from this variant's own photo." + (" Size estimated from photos." if estimated else "")}
    return made, values
