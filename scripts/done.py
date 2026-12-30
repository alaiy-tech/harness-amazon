# A listing is done only when Amazon shows it live and buyable, still without an error 48 hours and 7 days later.
# `done.py check <batch>...` reads each due listing on Amazon and saves what it saw; `done.py report [<batch>...]` counts.
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

sys.path[:0] = ["."]
from harness import amazon, bets, judge

HOURS = {"clean_48h": 48, "clean_7d": 168}
AGAIN = 6 * 3600  # not buyable yet: look again after this


def seen(item):
    summary = ((item or {}).get("summaries") or [{}])[0]
    errors = sorted({str(i.get("code")) for i in (item or {}).get("issues", []) if i.get("severity") == "ERROR"})
    return bool(summary.get("asin") and "BUYABLE" in (summary.get("status") or [])), errors, summary.get("asin")


def stage(b):
    if b.get("done_errors"):
        return "error"
    if not b.get("buyable_at"):
        return "not buyable yet" if b.get("done_checked_at") else "not checked"
    return "done" if b.get("clean_7d") else "clean at 48 hours" if b.get("clean_48h") else "buyable"


def due(b, now):
    if b.get("clean_7d"):
        return False
    if not b.get("buyable_at") or b.get("done_errors"):
        return now - (b.get("done_checked_at") or 0) > AGAIN
    return now - b["buyable_at"] >= HOURS["clean_7d" if b.get("clean_48h") else "clean_48h"] * 3600


def change(b, item, now):
    buyable, errors, asin = seen(item)
    out = {"done_checked_at": int(now), "done_errors": errors, **({"asin": asin} if asin else {})}
    if errors or not buyable:  # the 48 hours and 7 days start again once it is put right
        return out | {"buyable_at": None, "clean_48h": None, "clean_7d": None}
    since = b.get("buyable_at") or int(now)
    return out | {"buyable_at": since, **{k: int(now) for k, h in HOURS.items() if now - since >= h * 3600 and not b.get(k)}}


def mine(batches):
    return [b for b in bets.load() if b["state"] in ("live", "winning", "flagged") and (not batches or str(b.get("batch")) in batches)]


def check(batches, now=None):
    now = now or time.time()
    todo = [b for b in mine(batches) if due(b, now)]
    with ThreadPoolExecutor(4) as pool:
        for at in range(0, len(todo), 100):  # saved as it goes
            part = todo[at:at + 100]
            bets.save({b["variant_id"]: change(b, item, now) for b, item in zip(part, pool.map(lambda b: amazon.listing(judge.sku(b)), part))})
    return len(todo)


def report(batches):
    out = {}
    for b in mine(batches):
        out.setdefault(str(b.get("batch")), Counter())[stage(b)] += 1
    codes = Counter(c for b in mine(batches) for c in b.get("done_errors") or [])
    return {"batches": {k: dict(v) for k, v in sorted(out.items())}, "errors": dict(codes)}


if __name__ == "__main__":
    command, *batches = sys.argv[1:] or ["report"]
    if command == "check":
        check(batches)
    print(json.dumps(report(batches)))
