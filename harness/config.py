import os
from pathlib import Path
from urllib.request import getproxies

import httpx

ROOT = Path(__file__).resolve().parent.parent


def _load():
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and not line.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


_load()


def env(name):
    if not os.environ.get(name):
        raise RuntimeError(f"{name} is not set")
    return os.environ[name]


def retrying(retries):
    # httpx ignores HTTPS_PROXY once a client is given its own transport, and the cloud has no way out but its proxy
    return httpx.HTTPTransport(retries=retries, proxy=getproxies().get("https"))
