# prescreen.py <out.jpg> <batch>...: one picture of the raw supplier photos of every sourced product, one row each, so brand
# copies and products shown only on people can be dropped before the slow photo cleaning. Prints the products and their options.
# Each product is shown once (runs/batch/_factory/prescreened.txt remembers): looking again costs tokens for nothing.
import glob, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import requests

sys.path[:0] = ["."]
from harness import nayaglobal

COLS, T = 14, 150
out, batches = sys.argv[1], sys.argv[2:]


def thumb(url):
    try:
        a = cv2.imdecode(np.frombuffer(requests.get(url, timeout=20).content, np.uint8), 1)
        k = T / max(a.shape[:2])
        a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        return cv2.copyMakeBorder(a, 0, T - a.shape[0], 0, T - a.shape[1], 0, value=(255,) * 3)
    except Exception:
        return np.full((T, T, 3), 230, np.uint8)


SEEN = Path("runs/batch/_factory/prescreened.txt")
seen = set(SEEN.read_text().split()) if SEEN.exists() else set()
rows = []
for f in sorted(glob.glob("runs/batch/1*/state.json")):
    s = json.load(open(f))
    if s["stage"] != "sourced" or s["batch"] not in batches or s["pid"] in seen:
        continue
    try:
        p = nayaglobal.product(s["pid"])
    except Exception as e:
        print(s["pid"], "no answer", str(e)[:60])
        continue
    main = list(dict.fromkeys(v.get("image") for v in p["variants"] if v.get("image")))
    urls = (main[:9] + [u for u in p["images"] if u not in main])[:COLS]
    rows.append((s["pid"], urls))
    print(s["pid"][4:], s["batch"], len(p["variants"]), "|", p["title"][:80], "|",
          "; ".join(" ".join(v["options"].values()) for v in p["variants"][:4])[:120])
with ThreadPoolExecutor(12) as pool:
    strips = []
    for pid, urls in rows:
        t = list(pool.map(thumb, urls)) + [np.full((T, T, 3), 255, np.uint8)] * (COLS - len(urls))
        r = np.hstack(t)
        cv2.putText(r, pid[4:], (3, 14), 0, .5, (0, 0, 255), 2)
        strips.append(r)
half = -(-len(strips) // 3)
for n, i in enumerate(range(0, len(strips), max(half, 1)), 1):
    cv2.imwrite(out.replace(".jpg", f"{n}.jpg"), np.vstack(strips[i:i + half]), [1, 88])
print(len(strips), "products")
SEEN.write_text("\n".join(sorted(seen | {pid for pid, _ in rows})))
