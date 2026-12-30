# Mains for balls and other rounded, coloured things on a pale background: each coloured blob's outline, corners filled.
# round_cut.py <pid> [y0-y1] <variant>[=photo file] ...   y0-y1: part of the photo to use, 0-1 (cuts labels off)
# Writes runs/batch/<pid>/try/NN.jpg. Not for white, grey or hollow shapes.
import sys
import cv2
import numpy as np

pid, *a = sys.argv[1:]
y0, y1 = (map(float, a.pop(0).split("-")) if "-" in a[0] and "=" not in a[0] else (0, 1))
for x in a:
    v, _, src = x.partition("=")
    b = cv2.imread(f"work/{pid}{int(v):05d}/{src or '01.jpg'}")
    b = b[int(y0 * len(b)):int(y1 * len(b))]
    f = 1600 / max(b.shape[:2])
    b = cv2.resize(b, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
    hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 1] > 90) & (hsv[..., 2] > 60)).astype(np.uint8)
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5))), cv2.MORPH_CLOSE, np.ones((25, 25)))
    cs = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    big = max(map(cv2.contourArea, cs))
    k = np.zeros_like(m)
    n = 0
    for c in cs:
        if cv2.contourArea(c) > big * .3:
            cv2.fillPoly(k, [cv2.convexHull(c)], 1)
            n += 1
    k = cv2.erode(k, np.ones((3, 3)))
    ys, xs = np.where(k)
    p = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    al = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 1.2)[..., None]
    o = (b * al + 255 * (1 - al)).astype(np.uint8)[p]
    f = 1400 / max(o.shape[:2])
    o = cv2.resize(o, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
    c = np.full((1600, 1600, 3), 255, np.uint8)
    h, w = o.shape[:2]
    c[(1600 - h) // 2:(1600 - h) // 2 + h, (1600 - w) // 2:(1600 - w) // 2 + w] = o
    cv2.imwrite(f"runs/batch/{pid}/try/{int(v):02d}.jpg", c, [1, 96])
    print(v, "blobs", n)
