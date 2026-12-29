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

HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
_raw = {}  # md5 of the photo -> [[text, score, box], ...]
READ = Path(__file__).parents[1] / "work/_read"  # the same, on disk: a restart does not read hundreds of photos again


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
    saved = READ / f"{_key(path)}.json"
    try:
        return json.loads(saved.read_text())
    except (OSError, ValueError):
        pass
    ocr = _ocr()
    with remote.gate():
        out = ocr(str(path))
    boxes = np.asarray(out.boxes).tolist() if out.boxes is not None else []
    found = [[t, float(s), b] for t, s, b in zip(out.txts or (), out.scores or (), boxes)]
    READ.mkdir(parents=True, exist_ok=True)
    part = saved.with_suffix(f".{os.getpid()}-{threading.get_ident()}")
    part.write_text(json.dumps(found))
    part.replace(saved)
    return found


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


def read(path, min_score=0.7):
    key = _key(path)
    if key not in _raw:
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
