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


def despeckle(photo, out, biggest=34):
    # a speckled table top: paints out small, dark, separate dots that sit on a light, even ground, and leaves the product's own dark parts
    import cv2
    im = cv2.imread(str(photo))
    found, _, boxes, _ = cv2.connectedComponentsWithStats((im.max(2) < 150).astype("uint8"))
    mask = np.zeros(im.shape[:2], "uint8")
    for x, y, w, h, area in boxes[1:found]:
        if max(w, h) < biggest and area > .3 * w * h:
            around = np.median(im[max(0, y - 8):y + h + 8, max(0, x - 8):x + w + 8].reshape(-1, 3), 0)
            if around.min() > 195 and around.max() - around.min() < 25:
                mask[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = 255
    cv2.imwrite(str(out), cv2.inpaint(im, mask, 5, cv2.INPAINT_TELEA), [1, 95])
    return str(out)
