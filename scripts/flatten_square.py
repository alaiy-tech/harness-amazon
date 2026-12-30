"""Main image of a square cloth photographed flat at an angle: warp its four corners to a square on white.
flatten_square.py <product id> <variant> x1,y1,x2,y2,x3,y3,x4,y4 (fractions of the photo: top left, top right, bottom right, bottom left)"""
import sys

import cv2
import numpy as np

pid, v, q = sys.argv[1], int(sys.argv[2]), np.float32([float(x) for x in sys.argv[3].split(",")]).reshape(4, 2)
a = cv2.imread(f"work/{pid}{v:05d}/01.jpg")
N, M = 1360, 120
m = cv2.getPerspectiveTransform(q * np.float32(a.shape[1::-1]), np.float32([[0, 0], [N, 0], [N, N], [0, N]]))
s = np.zeros((1600, 1600), np.float32)
s[M + 8:M + N + 10, M + 6:M + N + 8] = .22  # soft shadow, so a pale cloth still shows its edge
o = (255 * (1 - cv2.GaussianBlur(s, (0, 0), 7)[..., None] * np.ones(3))).astype(np.uint8)
o[M:M + N, M:M + N] = cv2.warpPerspective(a, m, (N, N), flags=cv2.INTER_CUBIC)
cv2.imwrite(f"runs/batch/{pid}/try/{v:02d}.jpg", o, [1, 94])
