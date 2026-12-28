import time
from functools import cache

import httpx

from .config import env

URL = "https://api.nayaglobalshop.com/v1"


class Gone(Exception):
    pass


class Refused(RuntimeError):
    def __init__(self, path, error):
        super().__init__(f"Nayaglobal {path}: {error}")
        self.error = error

UNCHECKED = "/products/unchecked"  # the one path that takes no destination


def call(path, body, timeout=60):
    for wait in (5, 15, 30, 60, 120, 240):
        reply = httpx.post(URL + path, json=body if path == UNCHECKED else {"destination": {"country": "IN"}, **body},
                           headers={"Authorization": "Bearer " + env("NAYAGLOBAL_API_KEY")}, timeout=timeout)
        if reply.status_code == 404:
            raise Gone(body)
        data = reply.json()
        if (data.get("error") or {}).get("code") != "RATE_LIMITED":
            break
        time.sleep(wait)
    if not data.get("success"):
        raise Refused(path, data.get("error"))
    return data["data"]


def search(query, page):
    data = call("/products/list", {"query": query, "page": page, "page_size": 50})
    return data["products"], data["page"]["has_more"]


def product(product_id):
    return call("/products/detail", {"product_id": product_id})["product"]


def variants(product_id):
    p = product(product_id)
    shared = {"product_id": p["id"], "title": p["title"], "category": p.get("category") or {},
              "images": p.get("images") or [], "brand": p.get("brand"), "description": p.get("description", ""),
              "bullet_points": p.get("bullet_points") or [], "attributes": p.get("attributes") or {}}
    return [{**v, **shared} for v in p["variants"]]


def current(product_id, variant_id):
    try:
        return next((v for v in product(product_id)["variants"] if v["id"] == variant_id), None)
    except Gone:
        return None


@cache
def unchecked():
    # ids of products Nayaglobal carries without a checked listing: they may show the wrong photos or text, so we leave them out
    ids, body = set(), {"page_size": 100}
    while True:
        page = call(UNCHECKED, body)
        ids |= {p["id"] for p in page["products"]}
        if not page["next"]:
            return ids
        body["after"] = page["next"]


def still_there(product_id, variant_id):
    return current(product_id, variant_id) is not None
