# pale_cut.py <product id> <variant>[=photo] ... [text=x0,y0,x1,y1]: main for something lying flat on a pale plain background
# (satin scarves, cloths) whose white print the normal cutout eats. Only pale areas touching the edge count as background.
# text: a caption box to blank first, as shares of the photo. Overwrites runs/batch/<pid>/try/NN.jpg; look at each result.
import sys

import cv2
import numpy as np

pid, box, todo = sys.argv[1], None, []
for a in sys.argv[2:]:
    if a.startswith("text="): box = [float(x) for x in a[5:].split(",")]
    else: todo.append(a.partition("="))
for v, _, photo in todo:
    b = cv2.resize(cv2.imread(photo or f"work/{pid}{int(v):05d}/01.jpg"), (1600, 1600), interpolation=cv2.INTER_CUBIC)
    if box:
        x0, y0, x1, y1 = (int(1600 * x) for x in box)
        b[y0:y1, x0:x1] = b[min(y1 + 15, 1599), 5]
    hsv = cv2.cvtColor(cv2.GaussianBlur(b, (0, 0), 1.5), cv2.COLOR_BGR2HSV)
    _, lab = cv2.connectedComponents(((hsv[..., 1] < 40) & (hsv[..., 2] > 178)).astype(np.uint8))
    edge = set(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]) - {0}
    m = (~np.isin(lab, list(edge))).astype(np.uint8)
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9))), cv2.MORPH_OPEN, np.ones((15, 15)))
    _, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    cv2.fillPoly(m, cv2.findContours(m, 0, 2)[0], 1)
    m = cv2.erode(m, np.ones((5, 5)))
    al = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
    ys, xs = np.where(m)
    q = (b * al + 255 * (1 - al)).astype(np.uint8)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    r = 1400 / max(q.shape[:2])
    q = cv2.resize(q, None, fx=r, fy=r, interpolation=cv2.INTER_CUBIC)
    h, w = q.shape[:2]
    c = np.full((1600, 1600, 3), 255, np.uint8)
    c[(1600 - h) // 2:(1600 - h) // 2 + h, (1600 - w) // 2:(1600 - w) // 2 + w] = q
    cv2.imwrite(f"runs/batch/{pid}/try/{int(v):02d}.jpg", c, [1, 95])
