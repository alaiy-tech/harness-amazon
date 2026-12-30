# uv run python scripts/try_mains.py <pid> [mode]: cuts out every variant's own photo and puts them on one sheet, runs/batch/<pid>/try.jpg,
# so a product whose mains can't work is dropped before a reviewer is paid for. Prints each variant's qa_main problems.
import one_at_a_time  # noqa: F401
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from concurrent.futures import ThreadPoolExecutor
from harness import images

folder, mode = Path("runs/batch") / sys.argv[1], (sys.argv[2:] or ["cutout"])[0]
(folder / "try").mkdir(exist_ok=True)


def one(v):
    out = str(folder / "try" / f"{v['id'][-2:]}.jpg")
    try:
        images.prep(v["photos"][0], out, mode=mode)
        return out, images.qa_main(out)
    except Exception as e:
        return None, repr(e)[:80]


variants = json.loads((folder / "photos.json").read_text())
with ThreadPoolExecutor(3) as pool:
    done = list(pool.map(one, variants))
for v, (out, issues) in zip(variants, done):
    if issues:
        print(v["id"][-2:], issues)
images.sheet([o for o, _ in done if o], tile=240, out=str(folder / "try.jpg"))
