# One contact sheet per 24 products still waiting for photo work: a glance drops film stars, brands and wrong kinds before a review is paid for.
# covers.py [batch ...] draws them; covers.py drop <product id> "<why>" writes the drop the factory reads.
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
from harness import images  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BATCH = ROOT / "runs" / "batch"
SEEN = BATCH / "_covers.json"


def waiting(batches):
    seen = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()
    states = [json.loads(p.read_text()) for p in BATCH.glob("*/state.json")]
    return [s for s in states if s["stage"] == "sourced" and s["pid"] not in seen and (not batches or s["batch"] in batches)]


def photos(vs):
    urls = list(dict.fromkeys(u for v in vs for u in (v.get("images") or [])[:4]))[:3] + [vs[0].get("image")]
    try:
        return images.fetch({"id": f"covers/{vs[0]['product_id']}", "images": list(dict.fromkeys(u for u in urls if u))[:4]})
    except Exception as e:
        print(vs[0]["product_id"], "photos failed", type(e).__name__)
        return []


def draw(group, out):
    c = Image.new("RGB", (4 * 480, 6 * 270), "white")
    d = ImageDraw.Draw(c)
    for n, (s, title, paths) in enumerate(group):
        x, y = n % 4 * 480, n // 4 * 270
        d.text((x + 4, y + 2), f"{s['pid']} [{s['batch']}] {len(s['variants'])}v\n{title[:75]}", fill="red")
        for m, p in enumerate(paths[:2]):
            try:
                i = Image.open(p).convert("RGB")
            except Exception:
                continue
            i.thumbnail((234, 234))
            c.paste(i, (x + 238 * m, y + 32))
    c.save(out)


if __name__ == "__main__":
    if sys.argv[1:2] == ["drop"]:
        folder, why = BATCH / sys.argv[2], {"drop": sys.argv[3]}
        stage = json.loads((folder / "state.json").read_text())["stage"]
        if stage == "checked":  # a verdict that passes nothing: verdicts take the reason per variant
            why = {"ok": [], "redo": {}, "drop_images": {}, "drop": {v: sys.argv[3] for v in json.loads((folder / "drafts.json").read_text())}}
        name = {"sourced": "cover.json", "photographed": "spec.json", "checked": "verdict.json"}.get(stage)
        if not name:
            sys.exit(f"not dropped: {sys.argv[2]} is {stage}; wait until it is checked, then run this again")
        (folder / name).write_text(json.dumps(why))
        sys.exit()
    kept = json.loads((ROOT / "runs" / "latest-cheap.json").read_text())
    by = {}
    for v in kept.get("survivors") or kept.get("variants") or next(iter(kept.values())):
        by.setdefault(v["product_id"], []).append(v)
    todo = [s for s in waiting(sys.argv[1:]) if s["pid"] in by]
    with ThreadPoolExecutor(4) as pool:
        got = list(pool.map(lambda s: photos(by[s["pid"]]), todo))
    rows = [(s, by[s["pid"]][0]["title"], p) for s, p in zip(todo, got) if p]
    for n in range(0, len(rows), 24):
        draw(rows[n:n + 24], BATCH / f"_covers{n // 24 + 1}.jpg")
    SEEN.write_text(json.dumps(sorted({s["pid"] for s, _, _ in rows} | set(json.loads(SEEN.read_text()) if SEEN.exists() else []))))
    print(len(rows), "products on", -(-len(rows) // 24), "sheets", len(waiting(sys.argv[1:])), "not found")
