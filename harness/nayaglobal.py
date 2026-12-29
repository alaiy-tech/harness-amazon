import hashlib
import json
import os
import random
import threading
import time
from pathlib import Path

import httpx
from filelock import FileLock

from .config import env

URL = "https://api.nayaglobalshop.com/v1"

WORK = Path(__file__).resolve().parent.parent / "work"
CALLS = WORK / "nayaglobal_calls.log"
CACHE = WORK / "nayaglobal_cache"
PACE = WORK / "nayaglobal_pace.json"
# The key allows 120 requests a minute (the user, 29 Dec 2026), shared by every account and machine: 30 each unless NAYAGLOBAL_PER_MINUTE says otherwise.
# Every process on this machine takes its turn through one file; the other machines can't be seen, so a 429 makes all of us wait.
PER_MINUTE = float(os.environ.get("NAYAGLOBAL_PER_MINUTE", 30))
DAY = 86400
LISTING_AGE = 2 * 3600  # a listing checks the variant is still there and its price: no older than this


def count(path, reply):
    # every request, refused ones too: wc -l gives the pulls, grep -c " 429" the rate limited ones
    CALLS.parent.mkdir(exist_ok=True)
    with CALLS.open("a") as f:
        f.write(f"{int(time.time())} {path} {reply.status_code}\n")


class Gone(Exception):
    pass


class Refused(RuntimeError):
    def __init__(self, path, error):
        super().__init__(f"Nayaglobal {path}: {error}")
        self.error = error


def _turn(hold=0):
    # wait for this machine's next free slot; hold > 0 (after a 429) keeps everyone off for that long
    PACE.parent.mkdir(exist_ok=True)
    with FileLock(str(PACE) + ".lock"):
        try:
            free_at = json.loads(PACE.read_text())["free_at"]
        except (OSError, ValueError, KeyError):
            free_at = 0
        at = max(time.time(), free_at)
        PACE.write_text(json.dumps({"free_at": at + max(hold, 60 / PER_MINUTE)}))
    if hold == 0 and at > time.time():
        time.sleep(at - time.time())


def call(path, body, timeout=60):
    for wait in (20, 40, 60, 90, 120, 240):
        _turn()
        reply = httpx.post(URL + path, json={"destination": {"country": "IN"}, **body},
                           headers={"Authorization": "Bearer " + env("NAYAGLOBAL_API_KEY")}, timeout=timeout)
        count(path, reply)
        if reply.status_code == 404:
            raise Gone(body)
        data = reply.json()
        if (data.get("error") or {}).get("code") != "RATE_LIMITED":
            break
        _turn(hold=wait + random.uniform(0, 10))  # the jitter keeps the machines from all coming back in the same second
    if not data.get("success"):
        raise Refused(path, data.get("error"))
    return data["data"]


_fetching = {}
_fetching_lock = threading.Lock()


def cached(path, body, max_age=DAY):
    # products change slowly: one read serves every worker and every restart. A product that is gone is remembered too.
    file = CACHE / (hashlib.md5(json.dumps([path, body], sort_keys=True).encode()).hexdigest() + ".json")
    with _fetching_lock:
        lock = _fetching.setdefault(file.name, threading.Lock())
    with lock:  # two workers after the same product make one request
        try:
            saved = json.loads(file.read_text())
            if time.time() - saved["at"] <= max_age:
                if saved.get("gone"):
                    raise Gone(body)
                return saved["data"]
        except (OSError, ValueError, KeyError):
            pass
        try:
            saved = {"at": time.time(), "data": call(path, body)}
        except Gone:
            saved = {"at": time.time(), "gone": True}
        CACHE.mkdir(parents=True, exist_ok=True)
        part = file.with_suffix(f".{os.getpid()}.{threading.get_ident()}.part")
        part.write_text(json.dumps(saved, ensure_ascii=False))
        part.replace(file)
        if saved.get("gone"):
            raise Gone(body)
        return saved["data"]


def search(query, page, platform):
    # platform: "1688" or "cj", the only two the API filters on
    data = cached("/products/list", {"query": query, "page": page, "page_size": 50, "platform_code": platform})
    return data["products"], data["page"]["has_more"]


def product(product_id, max_age=DAY):
    return cached("/products/detail", {"product_id": product_id}, max_age)["product"]


def variants(product_id):
    p = product(product_id)
    shared = {"product_id": p["id"], "title": p["title"], "category": p.get("category") or {},
              "images": p.get("images") or [], "brand": p.get("brand"), "description": p.get("description", ""),
              "bullet_points": p.get("bullet_points") or [], "attributes": p.get("attributes") or {}}
    return [{**v, **shared} for v in p["variants"]]


def current(product_id, variant_id):
    try:
        # listing checks every variant: one read per product, or Nayaglobal rate limits us
        p = product(product_id, LISTING_AGE)
        return next((v for v in p["variants"] if v["id"] == variant_id), None)
    except Gone:
        return None


def still_there(product_id, variant_id):
    return current(product_id, variant_id) is not None
