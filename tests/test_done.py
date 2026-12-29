import sys

sys.path.insert(0, "scripts")
import done

H = 3600
ok = {"summaries": [{"asin": "B0", "status": ["BUYABLE"]}], "issues": [{"severity": "WARNING", "code": 1}]}
bad = ok | {"issues": [{"severity": "ERROR", "code": 100521}]}


def test_done_needs_buyable_then_clean_at_48_hours_and_7_days():
    b, t = {}, 1000
    assert done.stage(b) == "not checked" and done.due(b, AT := t + done.AGAIN + 1)
    b |= done.change(b, {"summaries": [{"asin": "B0", "status": ["DISCOVERABLE"]}]}, AT)
    assert done.stage(b) == "not buyable yet"
    b |= done.change(b, ok, t := AT + 7 * H)
    assert done.stage(b) == "buyable" and not done.due(b, t + 47 * H) and done.due(b, t + 48 * H)
    b |= done.change(b, ok, t + 48 * H)
    assert done.stage(b) == "clean at 48 hours" and not done.due(b, t + 167 * H)
    b |= done.change(b, ok, t + 168 * H)
    assert done.stage(b) == "done" and not done.due(b, t + 999 * H)


def test_an_error_starts_the_count_again():
    b = done.change({}, ok, 1000)
    b |= done.change(b, bad, 1000 + 48 * H)
    assert done.stage(b) == "error" and b["done_errors"] == ["100521"] and not b["buyable_at"]
    b |= done.change(b, ok, 1000 + 60 * H)
    assert done.stage(b) == "buyable" and b["buyable_at"] == 1000 + 60 * H
