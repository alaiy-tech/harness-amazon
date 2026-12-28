import json
import os
import re
import uuid
from collections import defaultdict
from datetime import UTC, datetime

from harness import claims, remote, store, usage
from harness.config import ROOT

# what the harness can already source from and list to; a run picks one of each (start_run)
SOURCES = {
    "nayaglobal": "Nayaglobal supplier catalogue (1688 products): search terms, then filter, clean photos, demand check (next_batch)",
    "cj": "New CJ Dropshipping products that Nayaglobal doesn't have: same steps, then pushed to Nayaglobal and to Amazon (push_nayaglobal)",
    "eshwar_listings": "Listings already in the Amazon.in account eshwar with visits but no orders, to rework (enhance_candidates)",
}
PLATFORMS = {"nayaglobal": "1688", "cj": "cj"}
DESTINATIONS = {
    "amazon_in_eshwar": "Amazon.in, seller account eshwar: new listings, variation families, reworked listings",
    "nayaglobal+amazon_in_eshwar": "Nayaglobal's catalogue first (it sets the price and the id), then Amazon.in with both: only for source cj",
}
MODAL_LIMIT_USD = 750  # then the AWS photo server takes over, up to its own limit (both kept in the harness-modal Lambda)
AWS_LIMIT_USD = 30
CURRENT = ROOT / "runs" / "current.json"
NO_CLOUD_RUN = "missing for this account: create it (CLAUDE.md, The cloud run)"


def photo_spend():
    return remote.ask("spend")


def log_modal_work(photos_by_variant):
    day = datetime.now(UTC).date().isoformat()  # Modal bills by UTC day
    store.merge("modal_work", {uuid.uuid4().hex: {"day": day, "photos": {v: n for v, n in photos_by_variant.items() if n}}})


def modal_by_variant():
    # each day's harness app cost, split by the photos each variant sent to Modal that day
    work = [{"day": w["day"], "variant": v, "photos": n} for w in store.read("modal_work").values() for v, n in w["photos"].items()]
    if not work:
        return {}
    bill = defaultdict(float)
    for r in remote.ask("costs", start=min(w["day"] for w in work)):
        bill[r["day"]] += r["usd"]
    photos = defaultdict(int)
    for w in work:
        photos[w["day"]] += w["photos"]
    usd = defaultdict(float)
    for w in work:
        usd[w["variant"]] += bill[w["day"]] * w["photos"] / photos[w["day"]]
    return {v: round(x, 4) for v, x in usd.items()}


def options():
    return {"sources": SOURCES, "modal": photo_spend(),
            "destinations": DESTINATIONS, "cloud_run": cloud_run() or NO_CLOUD_RUN,
            "cloud_name": cloud_name(), "other_cloud_runs": _others()}


def cloud_run():
    # this account's own cloud run; in the cloud nobody is signed in, so there the fixed id in .laptop says which one it is
    runs, me = store.read("tried").get("cloud_runs", {}), claims.laptop()
    return next((r for r in runs.values() if me == r["laptop"]), None) or next(
        (r for r in runs.values() if r["account"] == usage.account()["name"]), None)


def _others():
    mine = cloud_run() or {}
    return [r for r in store.read("tried").get("cloud_runs", {}).values() if r["name"] != mine.get("name")]


def cloud_name():
    return (cloud_run() or {}).get("name") or re.sub(r"[^a-z0-9]+", "-", usage.account()["name"].lower()).strip("-")


def save_cloud_run(trigger_id, source, destination, products, variants, every_hours, goal):
    if why := refusal(source, destination):
        return {"refused": why}
    if source == "eshwar_listings":
        return {"refused": "the cloud run only makes new listings: rework existing ones in a normal run"}
    if products not in ("clicked", "plan") or (products == "clicked" and source != "nayaglobal"):
        return {"refused": "products is clicked (only with source nayaglobal) or plan"}
    if min(variants, every_hours, goal) < 1:
        return {"refused": "variants, every_hours and goal must be 1 or more"}
    name = cloud_name()
    if name == "unknown":
        return {"refused": "nobody is signed in to Claude Code here, so whose cloud run this is can't be told"}
    saved = {"name": name, "laptop": f"cloud-harness-{name}", "mark": f"cloud-{name}", "id": trigger_id, "account": usage.account()["name"],
             "saved": datetime.now(UTC).date().isoformat(), "source": source, "destination": destination, "products": products,
             "variants": variants, "every_hours": every_hours, "goal": goal}
    store.merge("tried", {"cloud_runs": {name: saved}})
    return saved


def refusal(source, destination):
    if source not in SOURCES or destination not in DESTINATIONS:
        return f"source must be one of {list(SOURCES)}, destination one of {list(DESTINATIONS)}"
    if (source == "cj") != ("nayaglobal" in destination.split("+")):
        return "source cj goes with destination nayaglobal+amazon_in_eshwar, and only with it"


def start(source, destination):
    if why := refusal(source, destination):
        return {"refused": why}
    if source == "cj" and not os.environ.get("CJ_API_KEY"):
        return {"refused": "source cj needs CJ_API_KEY in .env: the person makes it in their CJ account and types it in themselves"}
    spend = photo_spend()
    if not spend["ok"]:
        return {"refused": f"photo spend this month is over both limits (Modal ${spend['spend_usd']}, AWS ${spend['aws_usd']}): ask Varun"}
    run = {"source": source, "destination": destination, "started": datetime.now().isoformat(timespec="seconds"), "modal_usd": spend["spend_usd"]}
    CURRENT.write_text(json.dumps(run))
    return run


def current():
    return json.loads(CURRENT.read_text()) if CURRENT.exists() else {}


def platform():
    return PLATFORMS.get(current().get("source"))


def check(sources=(), destination=None):
    # None when the current run allows it, else why not
    run = current()
    if not run:
        return "no run started: call run_options, ask Varun for the source and destination, then start_run"
    if sources and run["source"] not in sources:
        return f"this run sources from {run['source']}, not {' or '.join(sources)}"
    if destination and destination not in run["destination"].split("+"):
        return f"this run lists to {run['destination']}, not {destination}"
