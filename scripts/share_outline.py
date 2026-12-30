# Colours photographed in one pose share one outline: cut the others out with a good colour's cutout.
# uv run python scripts/share_outline.py <product id> <good variant> <variant>...   (from <variant>/01.jpg to batch/<id>/try/<variant>.jpg)
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), "."]
import cv2, numpy as np
from flood import save

orb = cv2.ORB_create(6000)

def fit(a, b, scale=1):
    (k1, d1), (k2, d2) = (orb.detectAndCompute(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), None) for x in (a, b))
    m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2), key=lambda x: x.distance)[:500]
    A, ok = cv2.estimateAffinePartial2D(np.float32([k1[x.queryIdx].pt for x in m]), np.float32([k2[x.trainIdx].pt for x in m]) * scale, ransacReprojThreshold=3)
    return np.vstack([A, [0, 0, 1]]), int(ok.sum())

def outline(cut):
    filled, H = np.zeros(cut.shape[:2], np.uint8), cut.shape[0]
    ink = cv2.morphologyEx((cut.min(2) < 246).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9)))
    cv2.drawContours(filled, [c for c in cv2.findContours(ink, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if cv2.contourArea(c) > 300], -1, 1, -1)
    hole = cv2.morphologyEx(((cut.min(2) >= 246) & (filled > 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((25, 25)))
    filled[hole > 0] = 0  # a ring's middle stays open
    return cv2.GaussianBlur(cv2.erode(filled, np.ones((3, 3))).astype(np.float32), (0, 0), 1.2)[..., None]

if __name__ == "__main__":
    pid, good, *others = sys.argv[1:]
    src = lambda v: cv2.imread(f"work/{pid}{int(v):05d}/01.jpg")
    cut = cv2.imread(f"runs/batch/{pid}/try/{int(good):02d}.jpg"); H = cut.shape[0]
    A, n = fit(src(good), cv2.resize(cut, (H // 2, H // 2)), 2); alpha = outline(cut)
    for v in others:
        D, k = fit(src(v), src(good))
        img = cv2.warpAffine(src(v), (A @ D)[:2], (H, H), borderValue=(255,) * 3, flags=cv2.INTER_CUBIC).astype(np.float32)
        save(pid[-6:], int(v), (img * alpha + 255 * (1 - alpha)).astype(np.uint8))
        print(v, "matched points", k, "" if k > 30 else "FEW: look closely")
