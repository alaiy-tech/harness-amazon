# Mains for colours only photographed in a hand: recolour one clean main to each colour's own photo.
# recolour_main.py <pid> <clean variant> [keep=x0,y0,x1,y1 ...] <variant>=x0,y0,x1,y1 ...
#   keep: metal parts, in pixels of the clean main; variant: a plain patch of that colour in its 01.jpg, 0-1
#   tol=40: all leather, no metal (default 16); close=1: fine cut-outs show another colour (default 7)
# Print the patch box on the photo first: most mistakes are a patch on the hand.
# Reads and writes runs/batch/<pid>/try/NN.jpg. Compare each result with the colour's photo.
import sys
import cv2
import numpy as np

pid, good, *rest = sys.argv[1:]
tol = next((float(a[4:]) for a in rest if a.startswith("tol=")), 16)
gap = next((int(a[6:]) for a in rest if a.startswith("close=")), 7)
rest = [a for a in rest if not a.startswith(("tol=", "close="))]
T = f"runs/batch/{pid}/try/"
o = cv2.imread(f"{T}{int(good):02d}.jpg")
lab = cv2.cvtColor(o, cv2.COLOR_BGR2LAB).astype(np.float32)
ink = o.min(2) < 246
near = ink & (lab[..., 0] > 60)
med = np.median(lab[near], 0)
m = (ink & (np.hypot(lab[..., 1] - med[1], lab[..., 2] - med[2]) < tol)).astype(np.uint8)
m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((min(gap, 5),) * 2)), cv2.MORPH_CLOSE, np.ones((gap, gap)))
for a in [a for a in rest if a.startswith("keep=")]:
    x0, y0, x1, y1 = map(int, a[5:].split(","))
    m[y0:y1, x0:x1] = 0
m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.3)[..., None]
for a in [a for a in rest if not a.startswith("keep=")]:
    v, box = a.split("=")
    r = cv2.imread(f"work/{pid}{int(v):05d}/01.jpg")
    h, w = r.shape[:2]
    x0, y0, x1, y1 = map(float, box.split(","))
    q = r[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    t = np.median(cv2.cvtColor(q, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32), 0)
    n = lab.copy()
    n[..., 0] = np.minimum(lab[..., 0] * t[0] / med[0], 252)
    for i in (1, 2):
        n[..., i] = t[i] + (lab[..., i] - med[i]) * .3 * min(1, t[0] / med[0])
    n = cv2.cvtColor(np.clip(n, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    cv2.imwrite(f"{T}{int(v):02d}.jpg", (o * (1 - m) + n * m).astype(np.uint8), [1, 96])
    print(v, "patch", t.round())
