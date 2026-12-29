# The true edges of a flat panel, tile or print on white, leaving out the supplier's size arrows and figures.
# uv run python scripts/panel_crops.py <product id>: writes mine.json with each main cropped to them; look at the build.
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
WORK = Path("runs/batch")


def ends(busy):
    # first to last stretch wider than 3% of the photo: an arrow's line is thinner
    runs, start = [], None
    for i, x in enumerate([*busy, False]):
        if x and start is None:
            start = i
        if not x and start is not None:
            if i - start > len(busy) * .03:
                runs.append((start, i))
            start = None
    return (runs[0][0], runs[-1][1]) if runs else (0, len(busy))


def edges(photo, trim=.003):
    ink = np.asarray(Image.open(photo).convert("RGB")).min(axis=2) < 250
    h, w = ink.shape
    y = (0, h)
    for _ in range(4):
        x = ends(ink[y[0]:y[1]].mean(axis=0) > .12)
        y = ends(ink[:, x[0]:x[1]].mean(axis=1) > .12)
    return [round(float(v), 4) for v in (x[0] / w + trim, y[0] / h + trim, x[1] / w - trim, y[1] / h - trim)]


if __name__ == "__main__":
    import factory
    folder = WORK / sys.argv[1]
    spec = json.loads((folder / "spec.json").read_text())
    if spec.get("shared"):
        spec = factory.merged(spec, {p for v in json.loads((folder / "photos.json").read_text()) for p in v["photos"]})
        spec.pop("shared", None)
    for v in spec["variants"].values():
        v["main"] = {"mode": "crop", "crop": edges(v["photo"])}
    (folder / "mine.json").write_text(json.dumps(spec, ensure_ascii=False))
    print(len(spec["variants"]), "mains cropped to the panel")
