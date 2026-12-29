# uv run python scripts/off_hanger.py <pid>: takes a dark wooden hanger out of each variant's own photo (garment on white),
# writes work/.../clean/own_<nn>.jpg and one sheet, runs/batch/<pid>/mains.jpg. Look at every cell; light hangers and bars are not handled.
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import cv2
import numpy as np
from PIL import Image
from harness import images


def off_hanger(src, out):
    a = np.asarray(Image.open(src).convert("RGB").resize((1600, 1600))).copy()
    r, g, b = np.moveaxis(a.astype(int), 2, 0)
    rows = (a < 235).any(axis=(1, 2)).nonzero()[0]
    top = rows[0]
    hook = (a[top:top + 20] < 235).any(axis=(0, 2)).nonzero()[0]
    x = int(hook.mean())
    brown = ((r < 150) & (g < 75) & (b < 75) & (r - b > 8) & (r >= g)) | ((r < 70) & (g < 70) & (b < 70))
    neck = np.zeros(brown.shape, bool)
    neck[top:top + 136, max(0, x - 120):x + 120] = True
    m = cv2.morphologyEx((brown & neck).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = np.isin(labels, [k for k in range(1, n) if stats[k][1] <= top + 25 or stats[k][4] > 1500])
    a[cv2.dilate(keep.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = 255
    Image.fromarray(a).save(out, quality=94)


if __name__ == "__main__":
    folder, made = Path("runs/batch") / sys.argv[1], []
    for v in json.loads((folder / "photos.json").read_text()):
        out = Path(v["photos"][0]).with_name(f"own_{v['id'][-2:]}.jpg")
        off_hanger(v["photos"][0], out)
        made.append(str(out))
    images.sheet(made, tile=300, out=str(folder / "mains.jpg"))
