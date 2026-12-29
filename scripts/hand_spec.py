# Writes a spec.try.json (preflight.py turns it into spec.json when Amazon's preview passes) from a short description, for simple products the session names itself instead of paying for a reviewer.
# from hand_spec import spec; spec(pid, title=..., bullets=[5], description=..., keywords=..., hsn=..., ptype=..., names={"01": "Red", ...},
#   extra={"material": "Cotton"}, dims=(l, w, h), images=[...], main={"mode": "cutout"}, per={"01": {...}}, skip={"04": "why"})
import json
from pathlib import Path

TEXT = lambda v: [{"value": v, "language_tag": "en_IN"}]
CM = lambda v: {"value": v, "unit": "centimeters"}


def spec(pid, title, bullets, description, keywords, hsn, ptype, names, extra, dims, images, main=None, per=None, skip=None, brand="BlueSailor", check=None):
    assert len(set(names.values())) == len(names), "two options share a colour name: put the design in it"
    folder = Path(__file__).parent.parent / "runs" / "batch" / pid
    photos = json.loads((folder / "photos.json").read_text())
    more = {k: TEXT(v) if isinstance(v, str) else v for k, v in extra.items()}
    draft = {"brand": brand, "title": title, "bullets": bullets, "description": description, "keywords": keywords, "hsn": hsn, "product_type": ptype,
             "extra": {"color": TEXT("{color}"), "model_name": TEXT("Not Applicable"), "age_range_description": TEXT("Adult"),
                       "item_dimensions": [dict(zip(("length", "width", "height"), map(CM, dims)))]} | more}
    variants, dropped = {}, {}
    for v in photos:
        n = v["id"][-2:]
        if n in names:
            variants[v["id"]] = {"photo": v["photos"][0], "main": main or {"mode": "cutout"}, "color": names[n]} | ({"check": check} if check else {}) | (per or {}).get(n, {})
        else:
            dropped[v["id"]] = (skip or {}).get(n, "no clean main")
    (folder / "spec.try.json").write_text(json.dumps({"template": {"images": images, "draft": draft}, "variants": variants, "dropped": dropped}, ensure_ascii=False))
    print(pid, len(variants), "variants, description", len(description), "keywords", len(keywords.encode()))
