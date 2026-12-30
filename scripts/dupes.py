# Products waiting for a review whose own variant photos match another product's: other suppliers sell the same thing with the same photos.
# dupes.py: run before starting reviewers; keep only the sizes and colours the other product lacks, or drop it with covers.py.
# It also names the products whose photos show something like the maker's name: zoom in before a review is spent.
import json
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def small(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    return np.asarray(im.crop((int(w * .1), int(h * .15), int(w * .9), int(h * .7))).resize((16, 16))).astype(np.int16).ravel()


def maker_words(variants):
    out = Counter()
    for v in variants:
        maker = re.sub("[^a-z]", "", (v.get("check_logo") or "").lower())
        words = {re.sub("[^a-z]", "", w.lower()) for w in " ".join(map(str, v.get("text") or [])).split()}
        if len(maker) > 3:
            out.update(w for w in words if len(w) > 3 and SequenceMatcher(None, maker, w).ratio() > .7)
    return out


if __name__ == "__main__":
    state = {f.parent.name: json.loads(f.read_text()) for f in (ROOT / "runs" / "batch").glob("[0-9]*/state.json")}
    ids, prints = [], []
    for f in (ROOT / "work").glob("[0-9]*/01.jpg"):
        if (vid := f.parent.name)[:13] in state:
            try:
                prints.append(small(f))
            except OSError:
                continue
            ids.append(vid)
    all_of = np.stack(prints)
    for pid, s in state.items():
        if s["stage"] != "photographed":
            continue
        if words := maker_words(json.loads((ROOT / "runs" / "batch" / pid / "photos.json").read_text())):
            print(pid, "maker's name on photos?", dict(words))
        hits = Counter()
        mine = [n for n, v in enumerate(ids) if v[:13] == pid]
        for n in mine:
            near = np.abs(all_of - all_of[n]).mean(1) < 5
            hits.update({ids[m][:13] for m in np.flatnonzero(near)} - {pid})
        for other, count in hits.most_common(3):
            if state[other]["stage"] != "dropped":
                print(pid, f"{count} of {len(mine)} photos as in", other, state[other]["stage"])
