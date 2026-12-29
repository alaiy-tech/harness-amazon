import httpcore

from harness.config import retrying


def test_retrying_clients_use_the_proxy(monkeypatch):
    monkeypatch.setenv("https_proxy", "http://127.0.0.1:9")
    assert isinstance(retrying(3)._pool, httpcore.HTTPProxy)


def test_retrying_clients_connect_directly_without_one(monkeypatch):
    monkeypatch.setattr("harness.config.getproxies", dict)
    assert not isinstance(retrying(3)._pool, httpcore.HTTPProxy)
