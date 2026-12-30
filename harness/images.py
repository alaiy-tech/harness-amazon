# Adapted from Pradyun's listing_tools (alaiy-tech/ai-native-alaiy-commerce): prep_image, grid, contact_sheet,
# qa_mains and ai_image.
import re
import base64
import collections
import hashlib
import json
import mimetypes
import os
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import cv2
import httpx
import numpy as np
from PIL import Image, ImageDraw, UnidentifiedImageError

from . import remote
from .config import ROOT, env

WORK = ROOT / "work"
AI_LOG = ROOT / "logs" / "ai_image.jsonl"
_session, _loading = None, threading.Lock()


def fetch(variant):
    folder = WORK / variant["id"]
    folder.mkdir(parents=True, exist_ok=True)
    urls = list(dict.fromkeys([variant.get("image")] + list(variant.get("images") or [])))
    paths = [folder / f"{i + 1:02d}.jpg" for i in range(len([u for u in urls if u]))]
    get = lambda pu: pu[0].exists() or pu[0].write_bytes(client.get(pu[1]).content)
    # one at a time took ~1.5 s a photo; photo servers drop some new connections, so reuse them and retry
    with httpx.Client(timeout=60, follow_redirects=True, transport=httpx.HTTPTransport(retries=5, proxy=os.environ.get("HTTPS_PROXY"))) as client, ThreadPoolExecutor(8) as pool:
        list(pool.map(get, zip(paths, [u for u in urls if u])))
    return [str(p) for p in paths]


def description_photos(variant, limit=12):
    """The supplier's description images (size tables, details), skipping shop banners' thumbnails."""
    urls = [u.split("?")[0] for u in re.findall(r'src="([^"]+)"', variant.get("description") or "")
            if "310x310" not in u and "gview" not in u and "1688.com" not in u][:limit]  # 1688.com: a shop QR code, never fetched
    folder = WORK / variant["id"] / "description"
    folder.mkdir(parents=True, exist_ok=True)
    return [p for p in fetch({"id": f"{variant['id']}/description", "images": urls}) if _opens(p)]


def _opens(path):
    try:
        Image.open(path).size
    except UnidentifiedImageError:  # the shop's image is gone and an error page was saved in its place
        return False
    except FileNotFoundError:
        pass
    return True


def _rgb(path):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        im = Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im)
    return im.convert("RGB")


def sheet(paths, tile=400, out=None):
    cols = 4
    rows = (len(paths) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * tile, rows * tile), "white")
    draw = ImageDraw.Draw(canvas)
    for i, p in enumerate(paths):
        im = _rgb(p)
        cut = touches_edge(im)
        im.thumbnail((tile - 10, tile - 30))
        x, y = (i % cols) * tile, (i // cols) * tile
        canvas.paste(im, (x + 5, y + 25))
        draw.text((x + 8, y + 5), f"{i + 1}  {Path(p).name}" + ("  TOUCHES THE EDGE" if cut else ""), fill="red")
    out = str(out or Path(paths[0]).parent / "sheet.jpg")
    canvas.save(out, quality=85)
    return out


def grid(path, step=0.05):
    im = _rgb(path)
    draw = ImageDraw.Draw(im)
    w, h = im.size
    for i in range(1, round(1 / step)):
        f = i * step
        strong = i % 2 == 0
        colour = (255, 0, 0) if strong else (255, 160, 160)
        draw.line([(f * w, 0), (f * w, h)], fill=colour, width=2 if strong else 1)
        draw.line([(0, f * h), (w, f * h)], fill=colour, width=2 if strong else 1)
        if strong:
            draw.text((f * w + 3, 3), f"{f:.1f}", fill="red")
            draw.text((3, f * h + 3), f"{f:.1f}", fill="red")
    out = str(Path(path).with_name(Path(path).stem + "_grid.jpg"))
    im.save(out, quality=85)
    return out


def is_white(path):
    a = np.asarray(_rgb(path))
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    return bool((border.min(axis=1) >= 235).mean() > 0.97)


def _px(box, w, h):
    return int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)


def _remove(im):
    global _session
    import onnxruntime
    from rembg import new_session, remove
    with _loading:  # once per process
        if not _session:
            opts = onnxruntime.SessionOptions()
            opts.intra_op_num_threads = 2  # parallel batches oversubscribed the Mac with one thread per core each
            _session = new_session("isnet-general-use", sess_opts=opts)
    with remote.gate():
        return np.array(remove(im, session=_session, post_process_mask=True))


_masks = {}  # md5 of the RGB pixels -> product mask


def _mask_key(im):
    return hashlib.md5(np.asarray(im.convert("RGB")).tobytes()).hexdigest()


def prefetch_masks(paths):
    todo = {_mask_key(_rgb(p)): p for p in dict.fromkeys(paths)}
    todo = {k: p for k, p in todo.items() if k not in _masks}
    if not todo:
        return
    if remote.reads_here():
        with ThreadPoolExecutor(remote.workers()) as pool:
            list(pool.map(lambda p: product_mask(_rgb(p)), todo.values()))
        return
    try:
        out = remote.grouped("harness-ocr", "Masker", "mask_many", [Path(p).read_bytes() for p in todo.values()])
        for k, (shape, bits) in zip(todo, out):
            _masks[k] = np.unpackbits(np.frombuffer(bits, np.uint8))[:shape[0] * shape[1]].reshape(shape).astype(bool)
    except remote.OverLimit:
        raise
    except Exception as e:
        print("Modal masks failed, removing backgrounds locally:", e)


def product_mask(im):
    key = _mask_key(im)
    if key not in _masks:
        _masks[key] = _remove(im)[:, :, 3] > 20
    return _masks[key]


def _mend(rgba, src):
    # the background remover eats patches out of the product: an enclosed gap that looks like the product round it goes back in
    see = rgba[:, :, 3] < 200
    n, labels, stats, _ = cv2.connectedComponentsWithStats(see.astype(np.uint8), 4)
    if n < 3:
        return rgba
    lab = cv2.cvtColor(np.asarray(src), cv2.COLOR_RGB2LAB).astype(np.float32)
    outer = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]])))
    behind = np.isin(labels, [i for i in outer if i]) & see
    if not behind.any():
        return rgba
    backdrop, product = np.median(lab[behind], axis=0), (~see).sum()
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if i in outer or area < 4 or area > 0.05 * product:  # a big gap is a strap or a handle
            continue
        y0, y1, x0, x1 = max(0, y - 8), y + h + 8, max(0, x - 8), x + w + 8
        gap, clear = (labels[y0:y1, x0:x1] == i), see[y0:y1, x0:x1]
        ring = (cv2.dilate(gap.astype(np.uint8), np.ones((9, 9))) > 0) & ~clear
        if not ring.any():
            continue
        inside = np.median(lab[y0:y1, x0:x1][gap], axis=0)
        if np.linalg.norm(inside - np.median(lab[y0:y1, x0:x1][ring], axis=0)) < 0.4 * np.linalg.norm(inside - backdrop):
            part = rgba[y0:y1, x0:x1]
            grown = cv2.dilate(gap.astype(np.uint8), np.ones((5, 5))) > 0
            part[grown, 3] = 255
            part[grown, :3] = np.asarray(src)[y0:y1, x0:x1][grown]
    return rgba


def _background(rgb):
    # a little inside the edge: some photos carry a thin frame line
    y, x = rgb.shape[0] // 50, rgb.shape[1] // 50
    border = np.concatenate([rgb[y], rgb[-1 - y], rgb[:, x], rgb[:, -1 - x]])
    return border, np.median(border, axis=0)


def _fill_holes(photo, rgba):
    # the cutter eats bright or dark patches inside a product: put back what the product encloses, unless it is the plain
    # background seen through a real opening (a handle, a ring). A room scene has no plain background to compare with.
    rgb, alpha = photo.astype(int), rgba[:, :, 3]  # the cutter blanks the colours it cuts, so they come from the photo
    border, plain = _background(rgb)
    if (np.abs(border - plain).max(1) < 25).mean() < 0.6:
        return rgba
    h, w = alpha.shape
    k = max(3, max(h, w) // 60)
    solid = cv2.morphologyEx(np.pad((alpha >= 128).astype(np.uint8), k), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))  # thin gaps at the edge
    outside = np.pad(1 - solid[k:-k, k:-k], 1, constant_values=1)
    cv2.floodFill(outside, None, (0, 0), 2)
    inside = outside[1:-1, 1:-1] != 2
    n, labels = cv2.connectedComponents((inside & (alpha < 250)).astype(np.uint8), connectivity=8)
    away = np.abs(rgb - plain).max(2) >= 25
    size = np.bincount(labels.ravel(), minlength=n)
    opening = np.bincount(labels.ravel(), weights=(~away).ravel(), minlength=n) > 0.8 * size
    opening[0] = True
    out = rgba.copy()
    fill = ~opening[labels]
    out[fill] = np.dstack([photo, np.full((h, w), 255, np.uint8)])[fill]
    return out


def cut_by_photo(mask):
    # the product runs out of the picture (a strip corner to corner): it covers part of an edge. All of an edge, or most of two
    # opposite ones alike, is a panel that fills its photo.
    top, bottom, left, right = [float(side.mean()) for side in (mask[0], mask[-1], mask[:, 0], mask[:, -1])]
    part = lambda x, other: 0.03 < x < 0.9 and not (min(x, other) > 0.5 and abs(x - other) < 0.05)
    return part(top, bottom) or part(bottom, top) or part(left, right) or part(right, left)


def touches_edge(photo):
    # the supplier's photo itself cuts the product off, seen without the cutter; a busy background can't be judged this way
    im = photo.convert("RGB")
    im.thumbnail((500, 500))
    a = np.asarray(im).astype(int)
    border, plain = _background(a)
    if (np.abs(border - plain).max(1) < 25).mean() < 0.4:
        return False
    # only the object in the middle counts: a prop, a label or a shadow at the side may run off the photo
    import cv2
    stands_out = cv2.morphologyEx((np.abs(a - plain).max(2) >= 30).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7)))
    parts = cv2.connectedComponents(stands_out)[1]
    h, w = parts.shape
    middle = np.bincount(parts[h // 4:-h // 4, w // 4:-w // 4].ravel(), minlength=2)
    middle[0] = 0
    return bool(middle.any() and cut_by_photo(parts == middle.argmax()))


def _cutout(im):
    return _on_white(_cut_rgba(im))


def lost(photo, alpha):
    # share of what stands out from a plain background that the cutout threw away (glow dots, a separate moon, flat stars).
    # On a light one that also counts size text and banners, which should go: there only most of it lost means a broken cutout.
    rgb = photo.astype(int)
    border, plain = _background(rgb)
    if (np.abs(border - plain).max(1) < 25).mean() < 0.6:  # a patterned background: a scrap of the photo is a broken cutout (the end of a wallpaper roll)
        return float((alpha < 128).mean()) if (alpha > 128).mean() < 0.12 else 0.0
    bright = np.abs(rgb - plain).max(2) > 90
    gone = float((alpha[bright] < 128).mean()) if bright.mean() > 0.01 else 0.0
    return gone if plain.max() <= 60 or gone > 0.5 else 0.0


def _cut_rgba(im):
    rgba = _mend(_fill_holes(np.array(im.convert("RGB")), _remove(im)), im)
    solid = (rgba[:, :, 3] > 20).astype(np.uint8)
    # dimension lines and arrows touching the product: open the mask to cut anything thinner than about 2% of the photo,
    # then grow back only as far as was cut, so the product keeps its edge and the labels they led to fall off as stray blobs
    k = max(3, int(min(solid.shape) * .02) | 1)
    core = cv2.morphologyEx(solid, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    solid &= cv2.dilate(core, np.ones((k + 2, k + 2), np.uint8))
    rgba[solid == 0, 3] = 0
    n, labels, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    if n > 2:  # drop stray blobs (dimension text, arrows) unless big or inside the product's outline
        areas = stats[1:, cv2.CC_STAT_AREA]
        largest = int(np.argmax(areas)) + 1
        # the outline without line stubs, or a label at the end of one counts as inside it
        contours, _ = cv2.findContours(((labels == largest) & (core > 0)).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hull = cv2.convexHull(np.vstack(contours))
        for i in range(1, n):
            cy, cx = np.argwhere(labels == i).mean(0)
            inside = cv2.pointPolygonTest(hull, (float(cx), float(cy)), False) >= 0
            if i != largest and areas[i - 1] < 0.15 * areas.max() and not inside:
                rgba[labels == i, 3] = 0
    return rgba


def _on_white(rgba):
    ys, xs = np.where(rgba[:, :, 3] > 20)
    if not len(xs):
        raise ValueError("empty cutout")
    crop = Image.fromarray(rgba).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return Image.alpha_composite(Image.new("RGBA", crop.size, (255, 255, 255, 255)), crop).convert("RGB")


_cuts, _cutting = {}, {}


def _cut_once(a):
    # forty sizes of one mat share a few photos: each is cut out once, the others wait for it
    key = hashlib.md5(a.tobytes() + repr(a.shape).encode()).hexdigest()
    with _loading:
        lock = _cutting.setdefault(key, threading.Lock())
    with lock:
        if key not in _cuts:
            cut = _cut_rgba(Image.fromarray(a))
            with _loading:
                while len(_cuts) >= 24:
                    _cuts.pop(next(iter(_cuts)))
                _cuts[key] = cut
            return cut
        cut = _cuts.get(key)
        return _cut_rgba(Image.fromarray(a)) if cut is None else cut


def _trim_white(a):
    h, w = a.shape[:2]
    mask = np.zeros((h + 2, w + 2), np.uint8)
    flood = a.copy()
    # on a pure white background only white goes: a wider reach eats into a white or clear product
    reach = 3 if min(a[0].min(), a[-1].min(), a[:, 0].min(), a[:, -1].min()) >= 254 else 12
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if a[y, x].min() >= 235:
            cv2.floodFill(flood, mask, (x, y), (255, 255, 255), (reach,) * 3, (reach,) * 3, 4 | cv2.FLOODFILL_FIXED_RANGE)
    background = mask[1:-1, 1:-1] > 0
    flood[background] = 255
    ys, xs = np.where(~background)
    if not len(xs):
        raise ValueError("nothing left after trim")
    return Image.fromarray(flood[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


def _key(im, low=7, high=17):
    # plain coloured backdrop: a smooth surface is fitted to it and what differs in colour is the product,
    # so thin sticks, cords, ribbons and feathers stay, which the background remover eats
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    h, w = a.shape[:2]
    lab = cv2.cvtColor(a / 255, cv2.COLOR_RGB2LAB).reshape(-1, 3)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = (x / w * 2 - 1).ravel(), (y / h * 2 - 1).ravel()
    terms = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], -1)
    edge = np.maximum(abs(x), abs(y)) > 0.92
    used, every = np.flatnonzero(edge)[::7], np.arange(0, h * w, 37)
    for _ in range(6):
        backdrop = terms @ np.linalg.lstsq(terms[used], lab[used], rcond=None)[0]
        far = np.linalg.norm((backdrop - lab) * [.3, 1, 1], axis=1)  # lightness counts less: a shadow is not the product
        used = every[far[every] < 8]
        if len(used) < 100:
            raise ValueError("the backdrop is not one plain colour: use cutout")
    alpha = np.clip((far.reshape(h, w) - low) / (high - low), 0, 1).astype(np.float32)
    n, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > .3).astype(np.uint8))
    parts = np.isin(labels, [i for i in range(1, n) if stats[i, 4] > .0004 * h * w]).astype(np.uint8)
    alpha = (alpha * cv2.dilate(parts, np.ones((5, 5), np.uint8)))[..., None]
    behind = cv2.cvtColor(backdrop.reshape(h, w, 3).astype(np.float32), cv2.COLOR_LAB2RGB) * 255
    front = np.clip((a - behind * (1 - alpha)) / np.maximum(alpha, .15), 0, 255)
    return _trim_white((front * alpha + 255 * (1 - alpha)).clip(0, 255).astype(np.uint8))


_made, _making = {}, collections.defaultdict(threading.Lock)


def prep_once(src, out, **how):
    # the sizes of one product share a photo: its main is made once and copied
    key = (str(src), Path(src).stat().st_mtime_ns, json.dumps(how, sort_keys=True))
    with _making[key]:
        first, made = _made.get(key, (None, None))
        if first and first.exists() and first.stat().st_mtime_ns == made["mtime"]:
            if Path(out) != first:
                Path(out).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(first, out)
            return made["result"] | {"out": out}
        result = prep(src, out, **how)
        _made[key] = Path(out), {"mtime": Path(out).stat().st_mtime_ns, "result": result}
        return result


def _whole(a, box):
    # a reviewer's crop often shaves the ends off a strap: widen it to the whole product, never by more than 6% a side
    h, w = a.shape[:2]
    x0, y0, x1, y1 = box
    mask = cv2.morphologyEx((a.min(axis=2) < 235).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    inside = np.bincount(labels[y0:y1, x0:x1].ravel(), minlength=len(stats))
    inside[0] = 0
    main = int(inside.argmax())
    if not inside[main] or inside[main] < .9 * stats[main][4]:
        return box
    x, y, bw, bh = (int(n) for n in stats[main][:4])
    m = round(.012 * max(w, h))
    wide = min(x0, max(0, x - m)), min(y0, max(0, y - m)), max(x1, min(w, x + bw + m)), max(y1, min(h, y + bh + m))
    grown = max((x0 - wide[0]) / w, (y0 - wide[1]) / h, (wide[2] - x1) / w, (wide[3] - y1) / h)
    return wide if grown <= .06 else box


def prep(src, out, mode="cutout", crop=None, inpaint=(), fill=0.85, size=1600):
    a = np.array(_rgb(src))
    h, w = a.shape[:2]
    if inpaint:
        mask = np.zeros((h, w), np.uint8)
        for box in inpaint:
            x0, y0, x1, y1 = _px(box, w, h)
            mask[y0:y1, x0:x1] = 255
        a = cv2.inpaint(a, mask, 7, cv2.INPAINT_TELEA)
    if crop:
        x0, y0, x1, y1 = _px(crop, w, h) if mode == "crop" else _whole(a, _px(crop, w, h))
        a = a[y0:y1, x0:x1]
    rgba = _cut_once(a) if mode == "cutout" else None
    cut = mode in ("cutout", "pad") and cut_by_photo(rgba[:, :, 3] > 128 if mode == "cutout" else a.min(axis=2) < 235)
    # "crop": a rectangular product that fills its crop is kept as photographed (pad bleaches a pale one)
    product = Image.fromarray(a) if mode == "crop" else _on_white(rgba) if mode == "cutout" else _key(Image.fromarray(a)) if mode == "key" else _trim_white(a)
    scale = size * fill / max(product.size)
    product = product.resize((max(1, round(product.width * scale)), max(1, round(product.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGB", (size, size), "white")
    canvas.paste(product, ((size - product.width) // 2, (size - product.height) // 2))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=92, subsampling=0)
    c = np.array(canvas)
    border = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    return {"out": out, "cut_by_photo": cut, "lost": round(lost(a, rgba[:, :, 3]), 3) if mode == "cutout" else 0.0, "upscale": round(scale, 2), "border_pure_white": bool((border == 255).all()),
            "warn": "enlarged over 2.5x: lower fill or crop less (R69)" if scale > 2.5 else ""}


LEAFY = {"ARTIFICIAL_PLANT", "ARTIFICIAL_TREE", "ARTIFICIAL_FLOWER"}  # foliage has a ragged outline by nature


def qa_main(path, product_type=None, cropped=False):
    a = np.asarray(_rgb(path).resize((400, 400)))
    issues = []
    corners = np.concatenate([a[:4, :4], a[:4, -4:], a[-4:, :4], a[-4:, -4:]]).reshape(-1, 3)
    if corners.min() < 250:
        issues.append("not_white")
    m = (a < 245).any(axis=2)
    if m.sum() < 50:
        return issues + ["empty"]
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    if y0 <= 1 or x0 <= 1 or y1 >= 398 or x1 >= 398:
        issues.append("cut_off")
    fw, fh = (x1 - x0) / 400, (y1 - y0) / 400
    if max(fw, fh) > 0.95:
        issues.append("tight")
    if max(fw, fh) < 0.45:
        issues.append("small")
    # judge the outline only: fill the silhouette so thin lines inside clear products don't count as ragged
    contours, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = cv2.drawContours(np.zeros(m.shape, np.uint8), contours, -1, 1, cv2.FILLED).astype(bool)
    opened = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    n, _, stats, _ = cv2.connectedComponentsWithStats((m & ~opened).astype(np.uint8), connectivity=8)
    long = [s[4] for s in stats[1:n] if max(s[2], s[3]) >= 40]  # a rod or cord is a long piece or two, fraying is many pieces
    frayed = sum(s[4] for s in stats[1:n] if max(s[2], s[3]) < 40) + (sum(long) if len(long) > 6 else 0)
    if frayed > max(0.012 * m.sum(), 40):
        issues.append("ragged_edge")
    # a rectangle cropped as photographed has no outline to break: a pale pattern running to its edge only looks ragged
    return [x for x in issues if not (x == "ragged_edge" and (cropped or product_type in LEAFY))]


def _spent():
    if not AI_LOG.exists():
        return 0.0
    return sum(float((json.loads(l).get("usage") or {}).get("cost") or 0) for l in AI_LOG.read_text().splitlines() if l.strip())


def ai_edit(prompt, refs, out, model="google/gemini-3.1-flash-image"):
    cap = float(os.environ.get("AI_IMAGE_CAP_USD", "10"))
    spent = _spent()
    if spent + 0.08 > cap:
        raise RuntimeError(f"AI image spend cap: ${spent:.2f} of ${cap:.2f} used")
    data_url = lambda p: f"data:{mimetypes.guess_type(p)[0] or 'image/jpeg'};base64,{base64.b64encode(open(p, 'rb').read()).decode()}"
    content = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": data_url(r)}} for r in refs]
    reply = httpx.post("https://openrouter.ai/api/v1/chat/completions", timeout=240,
                       headers={"Authorization": "Bearer " + env("OPENROUTER_API_KEY")},
                       json={"model": model, "modalities": ["image", "text"], "messages": [{"role": "user", "content": content}]}).json()
    message = reply["choices"][0]["message"]
    url = next((i["image_url"]["url"] for i in message.get("images") or [] if i.get("image_url", {}).get("url", "").startswith("data:image")), None)
    AI_LOG.parent.mkdir(exist_ok=True)
    with AI_LOG.open("a") as f:
        f.write(json.dumps({"date": datetime.now().isoformat(timespec="seconds"), "model": model, "prompt": prompt,
                            "refs": refs, "out": out if url else None, "usage": reply.get("usage")}) + "\n")
    if not url:
        raise RuntimeError("no image in reply: " + str(message.get("content"))[:300])
    Path(out).write_bytes(base64.b64decode(url.split(",", 1)[1]))
    return {"out": out, "cost": (reply.get("usage") or {}).get("cost"), "spent": round(_spent(), 2)}


def upload(paths):
    with httpx.Client(transport=httpx.HTTPTransport(retries=3, proxy=os.environ.get("HTTPS_PROXY")), timeout=60, headers={"x-upload-key": env("UPLOAD_KEY")}) as client:
        send = lambda p: client.post(env("UPLOAD_URL"), content=Path(p).read_bytes(), headers={"content-type": "image/jpeg"}).raise_for_status().text
        with ThreadPoolExecutor(9) as pool:
            return list(pool.map(send, paths))