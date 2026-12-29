# Clear resin or glass on a nearly white background: a cut-out eats the see-through parts, so brighten the background to white instead.
# whiten(photo, out, crop, wipe): crop and wipe boxes are shares of the whole photo; use the result as the main with mode "pad",
# and add its path to that variant's `photos` in photos.json, or the factory refuses it.
import numpy as np
from PIL import Image


def whiten(photo, out, crop=(0, 0, 1, 1), wipe=()):
    a = np.asarray(Image.open(photo).convert("RGB")).astype(float)
    h, w = a.shape[:2]
    for x0, y0, x1, y1 in wipe:
        a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 255
    x0, y0, x1, y1 = crop
    a = a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    light = a.min(axis=2) > 200
    ground = np.percentile(a[light & (a.min(axis=2) < 254)], 25, axis=0)  # a little under the usual background, so soft shadows go too
    Image.fromarray(np.clip(a * 255 / ground, 0, 255).astype("uint8")).save(out, quality=95)
    return str(out)
