# Straightens the front sheet of a "stack with one sheet leaning" photo, from the four corners measured on one photo.
# Only for photos taken from the same angle, with no window reflection on the sheet.
# uv run python scripts/flat_sheet.py <product id> "x,y x,y x,y x,y" (tl tr br bl) <id suffixes, comma separated> [bottom trim]
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def flatten(photo, corners, size=1600, trim=.012, bottom=.05):
    s = size
    rows, want = [], []
    for (x, y), (u, v) in zip(((0, 0), (s, 0), (s, s), (0, s)), corners):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        want += [u, v]
    flat = Image.open(photo).convert("RGB").transform((s, s), Image.PERSPECTIVE, np.linalg.solve(rows, want), Image.BICUBIC)
    # the same cut on both axes keeps the sheet square and the pattern undistorted
    cut = max(trim * 2, bottom + trim) * s
    return flat.crop((int(cut / 2), int(trim * s), int(s - cut / 2), int(s - (cut - trim * s))))


if __name__ == "__main__":
    pid, corners, ids = sys.argv[1:4]
    corners = [tuple(map(float, c.split(","))) for c in corners.split()]
    path = Path("runs/batch") / pid / "photos.json"
    photos = json.loads(path.read_text())
    for v in photos:
        if v["id"][-3:] in ids.split(","):
            out = Path("work").resolve() / pid / "clean" / f"{v['id']}_flat.jpg"
            flatten(v["photos"][0], corners, bottom=float(sys.argv[4]) if len(sys.argv) > 4 else .05).save(out, quality=95)
            print(v["id"], out)
