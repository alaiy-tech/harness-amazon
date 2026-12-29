import time
from pathlib import Path

import httpx

from .config import env

URL = "https://api.nayaglobalshop.com/v1"


CALLS = Path(__file__).resolve().parent.parent / "work" / "nayaglobal_calls.log"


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


def call(path, body, timeout=60):
    for wait in (5, 15, 30, 60, 120, 240):
        reply = httpx.post(URL + path, json={"destination": {"country": "IN"}, **body},
                           headers={"Authorization": "Bearer " + env("NAYAGLOBAL_API_KEY")}, timeout=timeout)
        count(path, reply)
        if reply.status_code == 404:
            raise Gone(body)
        data = reply.json()
        if (data.get("error") or {}).get("code") != "RATE_LIMITED":
            break
        time.sleep(wait)
    if not data.get("success"):
        raise Refused(path, data.get("error"))
    return data["data"]


def search(query, page, platform):
    # platform: "1688" or "cj", the only two the API filters on
    data = call("/products/list", {"query": query, "page": page, "page_size": 50, "platform_code": platform})
    return data["products"], data["page"]["has_more"]


def product(product_id):
    return call("/products/detail", {"product_id": product_id})["product"]


def variants(product_id):
    p = product(product_id)
    shared = {"product_id": p["id"], "title": p["title"], "category": p.get("category") or {},
              "images": p.get("images") or [], "brand": p.get("brand"), "description": p.get("description", ""),
              "bullet_points": p.get("bullet_points") or [], "attributes": p.get("attributes") or {}}
    return [{**v, **shared} for v in p["variants"]]


_recent = {}


def current(product_id, variant_id):
    try:
        # listing checks every variant: one read per product, or Nayaglobal rate limits us
        at, p = _recent.get(product_id, (0, None))
        if p is None or time.monotonic() - at > 300:
            p = product(product_id)
            _recent[product_id] = time.monotonic(), p
        return next((v for v in p["variants"] if v["id"] == variant_id), None)
    except Gone:
        return None


def still_there(product_id, variant_id):
    return current(product_id, variant_id) is not None
