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


def test_cloud_run_is_missing_until_saved_with_the_persons_choices():
    assert run.options()["cloud_run"].startswith("missing")
    choices = {"source": "nayaglobal", "destination": "amazon_in_eshwar", "products": "clicked", "variants": 500, "every_hours": 4, "goal": 900}
    run.save_cloud_run("trig_1", **choices)
    saved = run.options()["cloud_run"]
    assert saved["id"] == "trig_1" and saved["account"] == "Asha" and choices.items() <= saved.items()


def test_each_account_has_its_own_cloud_run(cloud, monkeypatch):
    choices = {"source": "nayaglobal", "destination": "amazon_in_eshwar", "products": "plan", "variants": 500, "every_hours": 2, "goal": 900}
    assert run.save_cloud_run("trig_1", **choices)["mark"] == "cloud-asha"
    monkeypatch.setattr(run.usage, "account", lambda: {"name": "Ravi K", "email": None})
    seen = run.options()
    assert seen["cloud_run"].startswith("missing") and seen["cloud_name"] == "ravi-k" and [r["id"] for r in seen["other_cloud_runs"]] == ["trig_1"]
    run.save_cloud_run("trig_2", **choices)
    monkeypatch.setattr(run.usage, "account", lambda: {"name": "unknown", "email": None})
    assert run.cloud_run() is None and "refused" in run.save_cloud_run("trig_3", **choices)
    run.claims.FILE.write_text("cloud-harness-asha")  # in the cloud
    assert run.cloud_run()["id"] == "trig_1" and set(cloud.data("tried")["cloud_runs"]) == {"asha", "ravi-k"}


def test_cloud_run_refuses_choices_that_cannot_work():
    ok = {"source": "nayaglobal", "destination": "amazon_in_eshwar", "products": "plan", "variants": 500, "every_hours": 2, "goal": 900}
    for wrong in ({"source": "cj"}, {"source": "eshwar_listings"}, {"products": "best"}, {"variants": 0},
                  {"source": "cj", "destination": "nayaglobal+amazon_in_eshwar", "products": "clicked"}):
        assert "refused" in run.save_cloud_run("trig_1", **ok | wrong)
    assert run.cloud_run() is None
