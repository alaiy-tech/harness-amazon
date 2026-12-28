import json

from harness import run


def test_start_checks_choices_and_modal_spend(monkeypatch):
    assert "refused" in run.start("aliexpress", "amazon_in_eshwar")
    monkeypatch.setattr(run, "photo_spend", lambda: {"spend_usd": 30.0, "aws_usd": 30.1, "ok": False})
    assert "over both limits" in run.start("nayaglobal", "amazon_in_eshwar")["refused"]
    assert run.options()["modal"]["ok"] is False


def test_tools_keep_to_the_runs_source_and_destination():
    assert run.check(sources=["nayaglobal"], destination="amazon_in_eshwar") is None
    assert "not eshwar_listings" in run.check(sources=["eshwar_listings"])
    run.CURRENT.unlink()
    assert "no run started" in run.check(destination="amazon_in_eshwar")


def test_modal_by_variant_splits_each_day_by_photos(cloud, monkeypatch):
    run.log_modal_work({"A": 3, "B": 1, "C": 0})
    [work] = cloud.data("modal_work").values()
    day = work["day"]
    monkeypatch.setattr(run.remote, "ask", lambda action, start: [{"day": day, "usd": 0.3}, {"day": day, "usd": 0.1}])
    assert run.modal_by_variant() == {"A": 0.3, "B": 0.1}


def test_cloud_run_is_missing_until_one_laptop_saves_it():
    assert run.options()["cloud_run"].startswith("missing")
    run.save_cloud_run("trig_1")
    saved = run.options()["cloud_run"]
    assert saved["id"] == "trig_1" and saved["account"] == "Asha"
