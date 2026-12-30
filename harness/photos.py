import hashlib
import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import chinese, drawn, images, recolour, remote, run, translate

ON_PRODUCT = 0.3
SIZE = 1600


def _remote_upscale(jpgs):
    return remote.grouped("harness-upscale", "Upscaler", "upscale_many", jpgs)


def _resize(p, sharpen=False):
    im = Image.open(p).convert("RGB")
    scale = SIZE / max(im.size)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    (im.filter(ImageFilter.UnsharpMask(2, 60, 2)) if sharpen else im).save(p, quality=95)


def upscale(paths, mains=()):
    # PHOTO_UPSCALE: gpu (every photo, today), main (GPU for main images, a resize for the rest), resize or sharpen (no GPU)
    how = remote.choice("PHOTO_UPSCALE", "gpu", "resize")
    small = [p for p in paths if max(Image.open(p).size) < SIZE]
    gpu = [p for p in small if how == "gpu" or (how == "main" and p in mains)]
    for p in small:
        if p not in gpu:
            _resize(p, how == "sharpen")
    if not gpu:
        return
    try:
        for p, jpg in zip(gpu, _remote_upscale([Path(p).read_bytes() for p in gpu])):
            Path(p).write_bytes(jpg)
    except remote.OverLimit:
        raise
    except Exception as e:
        print("Modal upscaler failed, resizing instead:", e)
        for p in gpu:
            _resize(p)


def _ink(before, after):
    # the text's colour: the pixels that differ most from the painted-out background
    d = np.linalg.norm(before.astype(int) - after.astype(int), axis=2).ravel()
    return tuple(int(v) for v in np.median(before.reshape(-1, 3)[d >= np.percentile(d, 85)], axis=0))


def _write(im, box, text, ink):
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(im)
    for size in range(max(10, int((y1 - y0) * 0.8)), 9, -1):
        font = drawn._font(size)
        lines = drawn.wrap(draw, text, font, x1 - x0)
        if len(lines) * size * 1.15 <= y1 - y0 and max(draw.textlength(l, font=font) for l in lines) <= x1 - x0:
            break
    draw.multiline_text(((x0 + x1) / 2, (y0 + y1) / 2), "\n".join(lines), fill=ink, font=font, anchor="mm", align="center")


def _labels(a, boxes):
    # boxes of colour labels on a white photo: a small shape apart from the product that is mostly its Chinese text
    _, parts, stats, _ = cv2.connectedComponentsWithStats((a.min(axis=2) < 235).astype(np.uint8))
    biggest = stats[1:, cv2.CC_STAT_AREA].max(initial=0)
    found = {}
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        inside = np.bincount(parts[y0:y1, x0:x1].ravel(), minlength=2)[1:]
        if not inside.any():
            continue
        x, y, w, h, area = stats[1 + inside.argmax()]
        if area < biggest / 4 and (x1 - x0) * (y1 - y0) > w * h / 10:
            found[i] = (max(0, x - 8), max(0, y - 8), x + w + 8, y + h + 8)
    return found


def beside(im, boxes, mask_of=None):
    """The part of the photo left when a label beside the product is cut off, or None when the cut would touch the product."""
    w, h = im.size
    pad = h // 50
    ways = []
    for sides in (("top",), ("bottom",), ("top", "bottom"), ("left",), ("right",), ("left", "right")):
        x0, y0, x1, y1 = 0, 0, w, h
        for bx0, by0, bx1, by1 in boxes:
            side = min(sides, key=lambda s: {"top": by1, "bottom": h - by0, "left": bx1, "right": w - bx0}[s])
            y0, y1 = max(y0, by1 + pad) if side == "top" else y0, min(y1, by0 - pad) if side == "bottom" else y1
            x0, x1 = max(x0, bx1 + pad) if side == "left" else x0, min(x1, bx0 - pad) if side == "right" else x1
        if x1 - x0 > w * 0.45 and y1 - y0 > h * 0.45:
            ways.append((x0, y0, x1, y1))
    for box in sorted(set(ways), key=lambda b: (b[0] - b[2]) * (b[3] - b[1]))[:2]:
        part = im.crop(box)
        a = np.asarray(part).astype(int)
        n = max(3, h // 100)
        edges = [e.reshape(-1, 3) for e in (a[:n], a[-n:], a[:, :n], a[:, -n:])]
        back = np.median(np.concatenate(edges), axis=0)
        cut = [e for e, was, now in zip(edges, (0, h, 0, w), (box[1], box[3], box[0], box[2])) if was != now]
        if all((np.abs(e - back).max(axis=1) > 12).mean() < 0.01 for e in cut) and 0.05 < (mask_of or images.product_mask)(part).mean() < 0.85:
            return part
    return None


def _clean_one(path, out, write=True, own=False):
    pieces = chinese.read(path)
    text = [x["text"] for x in pieces]
    han = [p for p in pieces if p["han"]]
    a = np.array(images._rgb(path))
    h, w = a.shape[:2]
    if not han:
        Image.fromarray(a).save(out, quality=95)
        return {"out": str(out), "why": None, "text": text}
    product = images.product_mask(Image.fromarray(a))
    boxes = [images._px(p["box"], w, h) for p in han]
    on = [i for i, (x0, y0, x1, y1) in enumerate(boxes) if product[y0:y1, x0:x1].mean() > ON_PRODUCT]
    labels = _labels(a, boxes) if on and images.is_white(path) else {}
    if on and set(on) <= set(labels):  # only a colour label the mask took for the product: it comes off
        for x0, y0, x1, y1 in labels.values():
            a[y0:y1, x0:x1] = 255
        han, boxes, on = [p for i, p in enumerate(han) if i not in labels], [b for i, b in enumerate(boxes) if i not in labels], []
        if not han:
            Image.fromarray(a).save(out, quality=95)
            return {"out": str(out), "why": None, "text": text}
    if on and own and (part := beside(Image.fromarray(a), [images._px(p["box"], w, h) for p in pieces])):
        part.save(out, quality=95)
        return {"out": str(out), "why": None, "text": text}
    if on:
        on = [han[i]["text"] for i in on]
        return {"out": None, "why": "Chinese on the product: " + " | ".join(on), "text": text}
    mask = np.zeros((h, w), np.uint8)
    pad = max(4, w // 100)
    for x0, y0, x1, y1 in boxes:
        mask[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = 255
    clean = cv2.inpaint(a, mask, 7, cv2.INPAINT_TELEA)
    english = translate.english([p["text"] for p in han]) if write else {}
    plain = str(out).replace(".jpg", "_plain.jpg")  # for main images, which carry no text (R44)
    Image.fromarray(clean).save(plain, quality=95)
    im = Image.fromarray(clean)
    for p, (x0, y0, x1, y1) in zip(han, boxes):
        words = english.get(p["text"], "").strip().rstrip("。.")
        if words:
            _write(im, (x0, y0, x1, y1), words[:1].upper() + words[1:], _ink(a[y0:y1, x0:x1], clean[y0:y1, x0:x1]))
    im.save(out, quality=95)
    return {"out": str(out), "why": None, "text": text, "plain": plain}


def _md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()[:12]


def clean(paths, folder, mains=()):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    chinese.prefetch(paths)
    han = {p: [x["text"] for x in chinese.read(p) if x["han"]] for p in paths}
    # with 3 photos free of Chinese no translated one is used, so the Chinese is only painted out
    write = len({_md5(p) for p, ts in han.items() if not ts}) < 3
    if write:
        translate.english([t for ts in han.values() for t in ts])
    # then only a variant's own photo is worth cleaning
    skip = set() if write else {_md5(p) for p, ts in han.items() if ts} - {_md5(p) for p in mains}
    images.prefetch_masks([p for p, ts in han.items() if ts and _md5(p) not in skip])
    done, by_hash, own = {}, {}, {_md5(p) for p in mains}
    for p in paths:
        key = _md5(p)
        if key not in by_hash:
            by_hash[key] = {"out": None, "why": "Chinese text, and 3 photos without it", "text": [x["text"] for x in chinese.read(p)]} if key in skip \
                else _clean_one(p, folder / f"{key}.jpg", write, key in own)
        done[p] = by_hash[key]
    upscale([x for r in by_hash.values() for x in (r["out"], r.get("plain")) if x],
            {done[p].get("plain") or done[p]["out"] for p in mains})
    return done


def for_product(variants):
    paths = {v["id"]: images.fetch(v) for v in variants}
    done = clean([p for ps in paths.values() for p in ps], images.WORK / variants[0]["product_id"] / "clean",
                 [ps[0] for ps in paths.values() if ps])
    run.log_modal_work({vid: len(ps) for vid, ps in paths.items()})
    colours = {}
    if os.environ.get("PHOTO_RECOLOUR", "1") != "0":  # a mask of every photo: minutes a product without a GPU
        images.prefetch_masks([ps[0] for ps in paths.values()] + [r["out"] for r in done.values() if r["out"]])
        colours = recolour.carriers({vid: ps[0] for vid, ps in paths.items()})
    out = {}
    for vid, ps in paths.items():
        kept, dropped, recoloured, translated = [], [], [], []
        for i, p in enumerate(ps):
            r = done[p]
            if not i and r.get("plain"):
                r = r | {"out": r["plain"], "plain": None}
            elif r.get("plain"):
                translated.append(r["out"])
            shows = recolour.which(colours, r["out"]) if r["out"] and i and vid in colours else None
            if r["why"]:
                dropped.append({"photo": p, "why": r["why"]})
            elif shows is not None and recolour._dist(shows, colours[vid]) > recolour.TOL:
                new = recolour.recolour(r["out"], shows, colours[vid], images.WORK / vid / f"recoloured_{i + 1:02d}.jpg")
                if new:
                    kept.append(new)
                    recoloured.append(new)
                else:
                    dropped.append({"photo": p, "why": "shows another colour only"})
            else:
                kept.append(r["out"])
        text = list(dict.fromkeys(t for p in ps for t in done[p]["text"]))
        out[vid] = {"kept": kept, "dropped": dropped, "recoloured": recoloured, "translated": translated, "text": text}
    return out
