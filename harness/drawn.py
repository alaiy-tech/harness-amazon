# Images drawn from real data for variants short of photos (R19/R31 size image, R70 slot 6 what's in the box).
# Claude gives the facts (checked dimensions, box contents); the script cuts the product out and draws.
import math
import re
import textwrap

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from . import images, recolour

SIZE = 1600


def _font(px):
    return ImageFont.load_default(size=px)


def accent(photo):
    (_, lab), *_ = recolour._parts(photo)[0]
    if math.hypot(lab[1], lab[2]) < recolour.NEUTRAL:
        return (70, 70, 70)
    lab = np.array([[[min(lab[0], 40), lab[1], lab[2]]]], np.float32)
    return tuple(int(v) for v in (np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)[0, 0], 0, 1) * 255).round())


def _cut(photo, crop=None):
    im = images._rgb(photo)
    if crop:
        im = im.crop(images._px(crop, *im.size))
    return images._trim_white(np.array(im))  # not the cutter: it loses clear plastic (R1)


def _fit(im, w, h):
    scale = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)


def _arrow(draw, a, b, colour, width=6, head=28):
    draw.line([a, b], fill=colour, width=width)
    for p, q in ((a, b), (b, a)):
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        draw.polygon([p, (p[0] + head * math.cos(ang + 0.4), p[1] + head * math.sin(ang + 0.4)),
                      (p[0] + head * math.cos(ang - 0.4), p[1] + head * math.sin(ang - 0.4))], fill=colour)


def _save(canvas, out):
    canvas.save(out, quality=92, subsampling=0)
    return str(out)


def dims_text(dims):
    return " x ".join(f"{float(d):g}" for d in dims) + " cm"


def body_box(photo):
    # the product without straps, chains and rings (anything much thinner than the product itself), as fractions of a white photo
    a = (np.array(images._rgb(photo).resize((400, 400))).min(2) < 250).astype(np.uint8)
    outline, _ = cv2.findContours(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    small = [c for c in outline if cv2.contourArea(c) < 400]  # light spots in a print; the gap inside a strap stays open
    cv2.drawContours(a, small, -1, 1, -1)
    # a disc of a bit over half the biggest one that fits in the product: it reaches the tips of an oval, no strap holds it
    size = int(cv2.distanceTransform(a, cv2.DIST_L2, 5).max() * 1.1) | 1
    y, x = np.where(cv2.morphologyEx(a, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))))
    if not len(x):
        raise ValueError("no product body found for the size arrows")
    ay, ax = np.where(a)
    edges = []
    for part, whole in ((x, ax), (y, ay)):  # a sliver off one side is the product's own rounded edge or pale fabric, not a strap
        lo, hi, near = part.min(), part.max() + 1, 0.12 * np.ptp(whole)
        edges.append((whole.min() if lo - whole.min() < near else lo, whole.max() + 1 if whole.max() + 1 - hi < near else hi))
    (l, r), (t, b) = edges
    return [float(v) / 400 for v in (l, t, r, b)]


def size_image(photo, out, dims, width_cm=None, height_cm=None, crop=None, body=None):
    # body: the measured part as fractions of the photo, or "auto", for a bag whose straps stick out: the arrows span only that
    if body == "auto":
        body = body_box(photo)
    colour = accent(photo)
    product = _fit(images._rgb(photo) if body else _cut(photo, crop), SIZE * (0.68 if body else 0.6), SIZE * (0.68 if body else 0.55))
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((SIZE / 2, 120), dims_text(dims), fill=colour, font=_font(84), anchor="mm")
    x0, y0 = (SIZE - product.width) // 2 - (80 if height_cm else 0), 200 if body else 260 + (round(SIZE * 0.55) - product.height) // 2
    canvas.paste(product, (x0, y0))
    x1, y1 = x0 + product.width, y0 + product.height
    side = x1 + 70
    if body:
        l, t, r, b = images._px(body, *product.size)
        x0, y0, x1, y1 = x0 + l, y0 + t, x0 + r, y0 + b
    if width_cm and not height_cm and len(dims) == 2 and all(dims) and float(width_cm) in map(float, dims):
        # a flat product's two sizes are often given longest first: the arrow takes the one that fits the drawn shape
        width_cm, other = float(width_cm), min(map(float, dims)) if float(width_cm) == max(map(float, dims)) else max(map(float, dims))
        off = lambda ratio: abs(math.log(ratio * (y1 - y0) / (x1 - x0)))
        width_cm = other if off(other / width_cm) + 0.02 < off(width_cm / other) else width_cm
    if width_cm:
        _arrow(draw, (x0, y1 + 70), (x1, y1 + 70), colour)
        draw.text(((x0 + x1) / 2, y1 + 150), f"{float(width_cm):g} cm", fill=colour, font=_font(64), anchor="mm")
    if height_cm:
        # end bars, not arrowheads: the last gate's text reader takes an upward arrowhead for a Chinese character
        draw.line([(side, y0), (side, y1)], fill=colour, width=6)
        for y in (y0, y1):
            draw.line([(side - 24, y), (side + 24, y)], fill=colour, width=6)
        draw.text((side + 40, (y0 + y1) / 2), f"{float(height_cm):g} cm", fill=colour, font=_font(64), anchor="lm")
    return _save(canvas, out)


def size_chart(photo, out, rows, note="", crop=None):
    """A size table under the product: rows[0] is the header, e.g. ["Size", "Chest", "Back length", "Pet weight"]."""
    colour = accent(photo)
    product = _fit(_cut(photo, crop), SIZE * 0.5, SIZE * 0.34)
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    canvas.paste(product, ((SIZE - product.width) // 2, 50 + (round(SIZE * 0.34) - product.height) // 2))
    top, step = SIZE * 0.4 + 150, min(110, (SIZE * 0.6 - 250) / len(rows))
    xs = [110 + (SIZE - 220) * (i + 0.5) / len(rows[0]) for i in range(len(rows[0]))]
    draw.text((SIZE / 2, top - 85), "Size chart", fill=colour, font=_font(64), anchor="mm")
    for r, row in enumerate(rows):
        y = top + r * step
        if r == 0:
            draw.rectangle([110, y - step / 2 + 8, SIZE - 110, y + step / 2 - 8], fill=colour)
        for x, cell in zip(xs, row):
            draw.text((x, y), str(cell), fill="white" if r == 0 else (30, 30, 30), font=_font(48), anchor="mm")
        draw.line([110, y + step / 2, SIZE - 110, y + step / 2], fill=(225, 225, 225), width=3)
    if note:
        draw.text((SIZE / 2, SIZE - 55), note, fill=(100, 100, 100), font=_font(38), anchor="mm")
    return _save(canvas, out)


def box_image(items, out):
    colour = accent(items[0]["photo"])
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((SIZE / 2, 110), "What's in the box", fill=colour, font=_font(84), anchor="mm")
    cols = 1 if len(items) == 1 else 2
    rows = math.ceil(len(items) / cols)
    tw, th = (SIZE - 120) / cols, (SIZE - 260) / rows
    for i, item in enumerate(items):
        name = re.sub(rf"^{item['count']}( x | (?!(mm|cm|m|metres?|meters?|inch|g|kg|ml|l)\b)(?=[a-z]))", "", item["name"], flags=re.I)  # "1 x 1 wand"
        left, top = 60 + (i % cols) * tw, 220 + (i // cols) * th
        im = _fit(_cut(item["photo"], item.get("crop")), tw * 0.8, th - 150)
        canvas.paste(im, (round(left + (tw - im.width) / 2), round(top + (th - 120 - im.height) / 2)))
        text, px = f"{item['count']} x {name}", 58
        while px > 34 and len(textwrap.wrap(text, int(tw / px * 1.9))) > 2:
            px -= 4
        lines = textwrap.wrap(text, int(tw / px * 1.9))
        put = draw.text if len(lines) == 1 else draw.multiline_text
        put((left + tw / 2, top + th - 70), "\n".join(lines), fill=colour, font=_font(px), anchor="mm", align="center")
    return _save(canvas, out)


def pack_image(photo, n, out):
    one = _cut(photo, None)
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    cols = math.ceil(math.sqrt(n))
    rows = math.ceil(n / cols)
    cell = SIZE * 0.9 / cols
    top = (SIZE - rows * cell) / 2
    im = _fit(one, cell * 0.94, cell * 0.94)
    for i in range(n):
        row = i // cols
        left = (SIZE - min(cols, n - row * cols) * cell) / 2
        canvas.paste(im, (round(left + (i % cols) * cell + (cell - im.width) / 2), round(top + row * cell + (cell - im.height) / 2)))
    return _save(canvas, out)


def wrap(draw, text, font, width):
    lines = []
    for word in text.split():
        if lines and draw.textlength(lines[-1] + " " + word, font=font) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def features_image(items, out):
    colour = accent(items[0]["photo"])
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    rh = (SIZE - 80) / len(items)
    for i, item in enumerate(items):
        top, left = 40 + i * rh, i % 2 == 0
        im = _fit(_cut(item["photo"], item.get("crop")), 700, rh - 40)
        px = 70 if left else SIZE - 70 - im.width
        canvas.paste(im, (round(px), round(top + (rh - im.height) / 2)))
        tx = px + im.width + 60 if left else 70
        tw = SIZE - 70 - tx if left else px - 60 - 70
        lines = wrap(draw, item["text"], _font(46), tw)
        titles = wrap(draw, item["title"], _font(62), tw)
        y = top + rh / 2 - (6 + 74 * len(titles) + 56 * len(lines)) / 2
        for n, line in enumerate(titles):
            draw.text((tx, y + 74 * n), line, fill=colour, font=_font(62))
        for n, line in enumerate(lines):
            draw.text((tx, y + 12 + 74 * len(titles) + 56 * n), line, fill=(90, 90, 90), font=_font(46))
    return _save(canvas, out)


def _shown_in(draw, colour, shown_in):
    if shown_in:
        draw.text((SIZE - 40, SIZE - 14), f"Shown in {shown_in}", fill=(120, 120, 120), font=_font(36), anchor="rd")


def steps_image(steps, out, title="How it works", shown_in=None):
    # R70 slot 2-3: numbered panels cut from real in-use photos, each with a short caption
    colour = accent(steps[0]["photo"])
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((SIZE / 2, 100), title, fill=colour, font=_font(84), anchor="mm")
    cols = 2 if len(steps) == 4 else len(steps)
    rows = math.ceil(len(steps) / cols)
    tw, th = (SIZE - 80) / cols, (SIZE - 200) / rows
    for i, step in enumerate(steps):
        left, top = 40 + (i % cols) * tw, 190 + (i // cols) * th
        w, h = round(tw - 40), round(th - 190)
        im = images._rgb(step["photo"])
        if step.get("crop"):
            im = im.crop(images._px(step["crop"], *im.size))
        canvas.paste(ImageOps.fit(im, (w, h), Image.LANCZOS), (round(left + 20), round(top)))
        cx, cy = left + 80, top + 60
        draw.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), fill=colour, outline="white", width=6)
        draw.text((cx, cy), str(i + 1), fill="white", font=_font(60), anchor="mm")
        for n, line in enumerate(wrap(draw, step["text"], _font(48), w)[:2]):
            draw.text((left + tw / 2, top + h + 55 + 58 * n), line, fill=(60, 60, 60), font=_font(48), anchor="mm")
    _shown_in(draw, colour, shown_in)
    return _save(canvas, out)


def inuse_image(photo, out, caption, crop=None, shown_in=None):
    # R70 slot 2-3: a real lifestyle photo, full width, with a one-line caption under it
    im = images._rgb(photo)
    if crop:
        im = im.crop(images._px(crop, *im.size))
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    canvas.paste(ImageOps.fit(im, (SIZE, SIZE - 200), Image.LANCZOS), (0, 0))
    for n, line in enumerate(wrap(draw, caption, _font(56), SIZE - 120)[:2]):
        draw.text((SIZE / 2, SIZE - 156 + 60 * n), line, fill=(60, 60, 60), font=_font(56), anchor="mm")
    _shown_in(draw, None, shown_in)
    return _save(canvas, out)


def family_image(mains, labels, out):
    # every option of a family side by side, each child's own main photo with its colour or size under it (R98)
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    cols = math.ceil(math.sqrt(len(mains)))
    rows = math.ceil(len(mains) / cols)
    tw, th = (SIZE - 80) / cols, (SIZE - 80) / rows
    font = _font(max(32, min(56, round(th / 9))))
    for i, (photo, label) in enumerate(zip(mains, labels)):
        left, top = 40 + (i % cols) * tw, 40 + (i // cols) * th
        im = _fit(images._trim_white(np.array(images._rgb(photo))), tw - 40, th - 110)
        canvas.paste(im, (round(left + (tw - im.width) / 2), round(top + (th - 90 - im.height) / 2)))
        draw.text((left + tw / 2, top + th - 50), label, fill=(60, 60, 60), font=font, anchor="mm")
    return _save(canvas, out)
