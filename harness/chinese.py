import hashlib
import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from . import remote
from .config import ROOT

HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
_raw = {}  # md5 of the photo -> [[text, score, box], ...]
READ = ROOT / "work" / "_read"  # what was read on this machine, by the photo's md5: a restart does not read it again
_model, _loading = None, threading.Lock()


def _ocr():
    global _model
    with _loading:  # once per process, whichever thread asks first
        if not _model:
            from rapidocr import RapidOCR
            _model = RapidOCR(params={"Global.log_level": "error", "EngineConfig.onnxruntime.intra_op_num_threads": 2})
    return _model


def _key(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def _local(path):
    kept = READ / f"{_key(path)}.json"
    try:
        return json.loads(kept.read_text())
    except (OSError, ValueError):
        pass
    out = _read_here(path)
    READ.mkdir(parents=True, exist_ok=True)
    part = kept.with_suffix(f".{os.getpid()}-{threading.get_ident()}")
    part.write_text(json.dumps(out, ensure_ascii=False))
    part.replace(kept)
    return out


def _read_here(path):
    ocr = _ocr()
    with remote.gate():
        out = ocr(str(path))
    boxes = np.asarray(out.boxes).tolist() if out.boxes is not None else []
    return [[t, float(s), b] for t, s, b in zip(out.txts or (), out.scores or (), boxes)]


def prefetch(paths):
    todo = {_key(p): p for p in paths}
    todo = {k: p for k, p in todo.items() if k not in _raw}
    if not todo:
        return
    if remote.reads_here():
        with ThreadPoolExecutor(remote.workers()) as pool:
            _raw.update(zip(todo, pool.map(_local, todo.values())))
        return
    try:
        out = remote.grouped("harness-ocr", "Reader", "read_many", [Path(p).read_bytes() for p in todo.values()])
        _raw.update(zip(todo, out))
    except remote.OverLimit:
        raise
    except Exception as e:
        print("Modal OCR failed, reading locally:", e)


def not_text(path):
    # someone looked at this image and the doubtful Chinese is only its pattern; a confident reading (0.8 up) always stays
    key = _key(path)
    _raw[key] = [r for r in _local(path) if r[1] >= .8 or not HAN.search(r[0])]
    (READ / f"{key}.json").write_text(json.dumps(_raw[key], ensure_ascii=False))


def read(path, min_score=0.7):
    key = _key(path)
    # a doubtful reading may have been cleared (not_text) by another process since
    if key not in _raw or any(r[1] < .8 and HAN.search(r[0]) for r in _raw[key]):
        _raw[key] = _local(path)
    w, h = Image.open(path).size
    found = []
    for text, score, box in _raw[key]:
        xs, ys = [p[0] for p in box], [p[1] for p in box]
        area = (max(xs) - min(xs)) * (max(ys) - min(ys)) / (w * h)
        if score >= min_score and not (len(text) <= 2 and area > 0.04):  # phantom 1-2 letter reads over the product
            found.append({"text": text, "score": round(score, 3), "han": bool(HAN.search(text)),
                          "box": [round(float(v), 3) for v in (min(xs) / w, min(ys) / h, max(xs) / w, max(ys) / h)]})
    return found


def find(path, min_score=0.7):
    return [{k: p[k] for k in ("text", "score", "box")} for p in read(path, min_score) if p["han"]]
