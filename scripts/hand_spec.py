# Writes a spec.try.json (preflight.py turns it into spec.json when Amazon's preview passes) from a short description, for simple products the session names itself instead of paying for a reviewer.
# from hand_spec import spec; spec(pid, title=..., bullets=[5], description=..., keywords=..., hsn=..., ptype=..., names={"01": "Red", ...},
#   extra={"material": "Cotton"}, dims=(l, w, h), images=[...], main={"mode": "cutout"}, per={"01": {...}}, skip={"04": "why"}, tried=["02"])
# tried: options whose main is the cutout try_mains.py made and you looked at, used as it is; the build's own repair can spoil it
# more_photos: clean description photos (work/<variant>/description/07.jpg) used in images; give their absolute path there
import json, re
from pathlib import Path

TEXT = lambda v: [{"value": v, "language_tag": "en_IN"}]
# what Amazon always asks for, by product type; `extra` wins
ALWAYS = {"KEYCHAIN": {"department": "Unisex", "target_gender": [{"value": "unisex"}], "size": "One Size", "theme": "Everyday"}}
CM = lambda v: {"value": v, "unit": "centimeters"}


def spec(pid, title, bullets, description, keywords, hsn, ptype, names, extra, dims, images, main=None, per=None, skip=None, brand="BlueSailor", check=None, tried=(), more_photos=(), busy_texture=False):
    assert len(set(names.values())) == len(names), "two options share a colour name: put the design in it"
    fixed = [i for i in images if i["kind"] == "inuse" and "{" not in str(i["photo"]) and i.get("shown_in") not in names.values()]
    assert len(names) == 1 or not fixed, "a fixed in-use photo needs shown_in: the listed version it really shows"
    folder = Path(__file__).parent.parent / "runs" / "batch" / pid
    photos = json.loads((folder / "photos.json").read_text())
    more = {k: TEXT(v) if isinstance(v, str) else v for k, v in (ALWAYS.get(ptype, {}) | extra).items()}
    draft = {"brand": brand, "title": title, "bullets": bullets, "description": description, "keywords": keywords, "hsn": hsn, "product_type": ptype,
             "extra": {"color": TEXT("{color}"), "model_name": TEXT("Not Applicable"), "age_range_description": TEXT("Adult"),
                       "item_dimensions": [dict(zip(("length", "width", "height"), map(CM, dims)))]} | more}
    if busy_texture:  # rhinestones, embossing: you looked, and the reads are not writing
        draft["busy_texture"] = True
    variants, dropped = {}, {}
    for v in photos:
        n = v["id"][-2:]
        v["photos"] += [p for p in map(str, map(Path.resolve, map(Path, more_photos))) if p not in v["photos"]]  # the build refuses a photo not listed
        own = str(folder.resolve() / "try" / f"{n}.jpg")
        if n in tried and own not in v["photos"]:
            v["photos"].append(own)
        if n in names:
            variants[v["id"]] = {"photo": own if n in tried else v["photos"][0], "main": {"mode": "pad"} if n in tried else main or {"mode": "cutout"}, "color": names[n]} | ({"check": check} if check else {}) | (per or {}).get(n, {})
        else:
            dropped[v["id"]] = (skip or {}).get(n, "no clean main")
    fill = lambda text, v: re.sub(r"\{(\w+)\}", lambda m: str(v.get(m[1], m[0])), text)
    long = {v["color"]: [len(fill(t, v)) for t in (title, *bullets)] for v in variants.values()}
    long = {c: n for c, n in long.items() if max(n) > 150}
    text = [len(fill(description, v)) for v in variants.values()]
    if long or min(text) < 900 or max(text) > 1060 or len(keywords.encode()) > 249:
        raise SystemExit(f"over 150 characters (title, bullets): {long}, description filled in {min(text)} to {max(text)} (900 to 1060), keywords {len(keywords)}")
    (folder / "photos.json").write_text(json.dumps(photos, ensure_ascii=False))
    (folder / "spec.try.json").write_text(json.dumps({"template": {"images": images, "draft": draft}, "variants": variants, "dropped": dropped}, ensure_ascii=False))
    print(pid, len(variants), "variants, description", len(description), "keywords", len(keywords.encode()))
