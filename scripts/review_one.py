"""One-call review: a script fetches and cleans a product's photos, one OpenRouter call judges it, JSON comes back.
Nothing here lists or changes anything on Amazon.

review <pid> [variant ids,comma separated]   -> runs/batch/<pid>/review.json, and prints the decision, tokens and dollars
review <pid> <ids> <model>                   the same with another OpenRouter model -> review-<model>.json
compare <cases.json> <out.json> [model]      the saved reviews against earlier decisions; cases: {pid: {"claude": "listed" |
                                             "dropped", "why": ..., "variants": [ids]}}
"""
import json
import re
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import chinese, funnel, images, nayaglobal, onecall, photos, rules

WORK = ROOT / "runs/batch"


def cleaned_photos(variants, folder):
    # the photo work is the slow part: kept beside the packet so another model or a second look reuses it
    saved = folder / "cleaned.json"
    if saved.exists():
        done = json.loads(saved.read_text())
        if set(done["cleaned"]) >= {v["id"] for v in variants} and all(Path(p).exists() for r in done["cleaned"].values() for p in r["kept"]):
            return done["cleaned"], done["description"], done["seconds"]
    start = time.time()
    cleaned = photos.for_product(variants)
    try:
        first = variants[0]
        description = images.description_photos(first | {"description": re.sub(r'src="https?://img\.alicdn[^"]*"', "", first.get("description") or "")})
    except Exception as e:
        print(first["product_id"], "description photos failed:", repr(e)[:100], file=sys.stderr)
        description = []
    seconds = round(time.time() - start, 1)
    saved.write_text(json.dumps({"cleaned": cleaned, "description": description, "seconds": seconds}, ensure_ascii=False))
    return cleaned, description, seconds


def review(pid, only=None, model=None):
    folder = WORK / pid
    folder.mkdir(parents=True, exist_ok=True)
    variants = [v for v in nayaglobal.variants(pid) if not only or v["id"] in only]
    code = {v["id"]: funnel.reject(v) for v in variants}  # also sets kg and asp
    cleaned, description, seconds = cleaned_photos(variants, folder)
    chinese.prefetch(description)
    read = list(dict.fromkeys(t["text"] for p in description for t in chinese.read(p)))
    text = [t for v in variants for t in cleaned[v["id"]]["text"]]
    brand = funnel._alnum(funnel.supplier_brand(variants[0]))
    seen = [t for t in dict.fromkeys(text + read) if len(brand) >= 4 and funnel._near(brand, funnel._alnum(t))]  # a hint, not a verdict
    out = {"product_id": pid, "title": variants[0]["title"], "code_rejects": {k: v for k, v in code.items() if v},
           "photo_seconds": seconds, "calls": [], "results": []}
    for packet in onecall.packets(variants, cleaned, description, folder / "review", read, seen):
        result, usage = onecall.ask(packet, model)
        out["calls"].append(usage)
        if result["product"]["decision"] == "list" and (problems := onecall.text_problems(result)):
            result, usage = onecall.repair(result, problems, model)
            out["calls"].append(usage | {"repair": problems})
        out["results"].append(result | {"text_problems": onecall.text_problems(result) if result["product"]["decision"] == "list" else [],
                                        "sheets": packet["sheets"], "labels": packet["labels"]})
    out["peak_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    (folder / f"review{'-' + model.replace('/', '_') if model else ''}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return out


def verdict(out):
    listed = [v["id"] for r in out["results"] for v in r["variants"] if v["decision"] == "list"]
    first = out["results"][0]["product"]
    return {"decision": "listed" if listed else "dropped", "reason": None if listed else first.get("reason"), "why": first.get("why"),
            "listed": listed,
            "dropped": {v["id"]: v["why"] for r in out["results"] for v in r["variants"] if v["decision"] == "drop"},
            "usd": sum(c["usd"] or 0 for c in out["calls"]), "prompt_tokens": sum(c["prompt_tokens"] or 0 for c in out["calls"]),
            "completion_tokens": sum(c["completion_tokens"] or 0 for c in out["calls"]), "calls": len(out["calls"]),
            "text_problems": [p for r in out["results"] for p in r["text_problems"]], "photo_seconds": out["photo_seconds"],
            "peak_mb": out["peak_mb"]}


def compare(cases, out, model=None):
    cases, done = json.loads(Path(cases).read_text()), {}
    for pid, case in cases.items():
        saved = WORK / pid / f"review{'-' + model.replace('/', '_') if model else ''}.json"
        if saved.exists():
            done[pid] = case | {"model": verdict(json.loads(saved.read_text()))}
    Path(out).write_text(json.dumps(done, ensure_ascii=False, indent=1))
    for pid, c in done.items():
        m = c["model"]
        print(pid, c["claude"], c.get("reason", ""), "->", m["decision"], m["reason"] or "", "|", f"{len(m['listed'])}/{len(c['variants'])}", (m["why"] or "")[:150])
    agree, usd = sum(c["model"]["decision"] == c["claude"] for c in done.values()), sum(c["model"]["usd"] for c in done.values())
    listings = sum(len(c["model"]["listed"]) for c in done.values())
    tokens = sum(c["model"]["prompt_tokens"] + c["model"]["completion_tokens"] for c in done.values())
    print(f"agrees on {agree} of {len(done)}; {tokens // max(1, len(done))} tokens and ${usd / max(1, len(done)):.5f} a product, "
          f"${usd / max(1, listings):.5f} a listing ({listings}); ${usd:.4f} in all")


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "review":
        r = review(args[0], set(args[1].split(",")) if len(args) > 1 and args[1] else None, *args[2:3])
        print(json.dumps(verdict(r), ensure_ascii=False, indent=1))
    else:
        compare(*args)
