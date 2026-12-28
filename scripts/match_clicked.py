# Finds, on Nayaglobal, the products behind our Amazon listings that got clicks (Brand Registry's search catalog report) and
# saves them for clicked_batch. Changes nothing on Amazon. Goes on where it stopped; run it again each month: uv run python scripts/match_clicked.py
import io
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from functools import cache
from pathlib import Path

import httpx
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a script, harness/ is one level up

from harness import amazon, nayaglobal, rules, store

REPORT = "GET_BRAND_ANALYTICS_SEARCH_CATALOG_PERFORMANCE_REPORT"
SAME = 20  # of 256 points that may differ between two photos of one product
FILLER = set("""for and with the of in to on a bluetails bluesailor bluegears design style set pack piece pcs small large warm soft durable portable
    breathable lightweight adjustable polyester nylon cotton cute cartoon men women kids multi""".split())
http = httpx.Client(follow_redirects=True, timeout=10)


def periods(today):
    # the last two full months, then this month's full weeks (Sunday to Saturday; Amazon has a week ready two days later)
    out, first = [], today.replace(day=1)
    for _ in range(2):
        last = first - timedelta(days=1)
        first = last.replace(day=1)
        out.append(("MONTH", first, last))
    start = today.replace(day=1)
    start += timedelta(days=(6 - start.weekday()) % 7)
    while start + timedelta(days=8) <= today:
        out.append(("WEEK", start, start + timedelta(days=6)))
        start += timedelta(days=7)
    return out


def results():
    # {asin: [purchases, cart adds, clicks]} of the listings that got clicks
    found = {}
    for kind, start, end in periods(date.today()):
        for r in amazon._report(REPORT, {"reportPeriod": kind}, start.isoformat(), end.isoformat())["dataByAsin"]:
            now = [(r.get(f"{k}Data") or {}).get(f"{k}Count") or 0 for k in ("purchase", "cartAdd", "click")]
            found[r["asin"]] = add(found.get(r["asin"]), now)
    return {a: n for a, n in found.items() if n[2]}


def add(a, b):
    return [x + y for x, y in zip(a or [0, 0, 0], b)]


def save(seen, total):
    store.merge("tried", {"clicked_seen": seen, "clicked": {p: n[2] for p, n in total.items()},
                          "clicked_sales": {p: n[:2] for p, n in total.items()}})


@cache
def shape(url):
    # the photo's light and dark pattern, cropped to the product, so size and compression don't matter
    try:
        im = Image.open(io.BytesIO(http.get(url).content)).convert("L")
    except (httpx.HTTPError, OSError):
        return None
    ys, xs = np.where(np.asarray(im) < 245)
    if len(ys) > 50:
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    a = np.asarray(im.resize((17, 16)), dtype=int)
    return (a[:, 1:] > a[:, :-1]).ravel()


def distance(url, ours):
    theirs = shape(url)
    return min((int((theirs != o).sum()) for o in ours), default=999) if theirs is not None else 999


def ask(f, *args):
    # one call at a time: Nayaglobal's search goes down when asked for many at once, for every harness run
    for wait in (20, 60, 120, 300, 600, None):
        try:
            time.sleep(0.4)
            return f(*args)
        except (nayaglobal.Refused, httpx.HTTPError, ValueError) as e:
            if wait is None:
                raise
            print("Nayaglobal busy, waiting", wait, type(e).__name__, flush=True)
            time.sleep(wait)


@cache
def search(words):
    return ask(nayaglobal.search, words, 1)[0]


def match(sku, title):
    a = (amazon.listing(sku) or {}).get("attributes", {})
    slots = ["main_product_image_locator"] + [f"other_product_image_locator_{i}" for i in range(1, 6)]
    words = [w for w in re.findall(r"[a-z]+", title.lower()) if w not in FILLER][:4]
    found = {p["id"]: p for q in {" ".join(words[:2]), " ".join(words[1:3]), " ".join(words[:3])} if q for p in search(q)}
    with ThreadPoolExecutor(8) as pool:
        ours = [s for s in pool.map(shape, [a[k][0]["media_location"] for k in slots if k in a]) if s is not None]
        near = sorted(zip(pool.map(lambda p: distance(p["image_url"], ours) if p.get("image_url") else 999, found.values()), found))
        if near and near[0][0] > SAME:  # the search shows one photo per product: look at all of the nearest two
            for _, pid in near[:2]:
                try:
                    p = ask(nayaglobal.product, pid)
                except nayaglobal.Gone:
                    continue
                urls = {*(p.get("images") or [])[:8], *[v["image"] for v in p["variants"] if v.get("image")][:16]}
                near.append((min(pool.map(lambda u: distance(u, ours), urls), default=999), pid))
    best = min(near, default=(999, None))
    return best[1] if best[0] <= SAME else None


def main():
    seen, found = store.read("tried").get("clicked_seen", {}), results()
    asins = sorted(found, key=found.get, reverse=True)
    ours = {}
    for i in range(0, len(asins), 20):
        reply = amazon.call("GET", "/listings/2021-08-01/items/{seller}", {"identifiers": ",".join(asins[i:i + 20]), "identifiersType": "ASIN",
                                                                         "includedData": "summaries", "pageSize": 20})
        ours |= {s["asin"]: (item["sku"], s.get("itemName", "")) for item in reply.get("items", []) for s in item.get("summaries", [])}
    print(len(asins), "clicked,", len(ours), "still ours,", sum(a in seen for a in ours), "looked up before", flush=True)
    total, new = {}, {}
    for a in ours:
        if seen.get(a):
            total[seen[a]] = add(total.get(seen[a]), found[a])
    save({}, total)
    todo = [a for a in asins if a in ours and a not in seen]
    for i, a in enumerate(todo, 1):
        sku, title = ours[a]
        own = re.match(r"10[12]0\d{9}", sku)  # newer SKUs are the Nayaglobal variant id, which starts with the product's
        new[a] = own[0] if own else "" if rules.text_reject(title) else match(sku, title) or ""
        if new[a]:
            total[new[a]] = add(total.get(new[a]), found[a])
        if i % 10 == 0 or i == len(todo):
            save(new, total)
            print(time.strftime("%H:%M:%S"), i, "of", len(todo), "looked up,", len(total), "Nayaglobal products", flush=True)
            new = {}


if __name__ == "__main__":
    main()
