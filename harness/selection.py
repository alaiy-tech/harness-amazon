import json
import uuid
from datetime import date

from . import sqp, store
from .config import ROOT

FILE = ROOT / "rules/selection.json"
LONGEST, MOST = 700, 60


def settings():
    return json.loads(FILE.read_text())  # read on every call: edits apply without restarting the server


def _active(entry, today):
    return entry.get("from", "") <= today <= entry.get("until", "9999")


def _match(term, entry):
    t = term.lower()
    return next((x for x in entry["terms"] if x in t), None)


def plan():
    s, today = settings(), date.today().isoformat()
    return {"updated": s["updated"], "source": s["source"], "focus": [f for f in s["focus"] if _active(f, today)],
            "later": [f for f in s["focus"] if f.get("from", "") > today], "avoid": s["avoid"], "lessons": lessons(),
            "limits": {k: s[k] for k in ("max_fast_share", "min_orders_for_fast_share", "price_vs_paid")}}


def lessons():
    # shared by every computer and the cloud runs; an emptied one is retired
    return {i: t for i, t in store.read("tried").get("lessons", {}).items() if t}


def save_lesson(text, replaces=None):
    known, text = lessons(), text.strip()
    if replaces and replaces not in known:
        return {"refused": f"no lesson {replaces}: take the id from selection_plan"}
    if not text and not replaces:
        return {"refused": "write the lesson"}
    if len(text) > LONGEST:
        return {"refused": f"over {LONGEST} characters: keep what changes the next run's choices"}
    if not replaces and len(known) >= MOST:
        return {"refused": f"{MOST} lessons already: put this into the closest one (replaces), or retire one that no longer holds (empty text)"}
    id = replaces or "L" + uuid.uuid4().hex[:6]
    store.merge("tried", {"lessons": {id: text and f"{date.today()} {text}"}})
    return {"saved": id, "text": text}


def check(term):
    """Facts and verdict for a search term: skip it when selection.json avoids it or most buyers want fast delivery."""
    s, today = settings(), date.today().isoformat()
    f = sqp.facts(term)
    out = {"sqp": f, "focus": next((x["kind"] for x in s["focus"] if _active(x, today) and _match(term, x)), None), "skip": None}
    if a := next((x for x in s["avoid"] if _match(term, x)), None):
        out["skip"] = f"avoid list: {a['kind']} ({a['why']})"
    elif f and f["fast_share"] is not None and f["market_orders"] >= s["min_orders_for_fast_share"] and f["fast_share"] > s["max_fast_share"]:
        out["skip"] = f"{f['fast_share']:.0%} of {f['market_orders']} orders were delivered within 2 days"
    return out


def dearer(asp, term_check):
    """A note when our price is well above what shoppers paid on the term, else None."""
    paid = ((term_check or {}).get("sqp") or {}).get("paid_median")
    limit = settings()["price_vs_paid"]
    if paid and asp and asp > paid * limit:
        return f"ASP {asp} is over {limit}x the Rs {paid:g} shoppers paid"
    return None
