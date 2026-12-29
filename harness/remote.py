import os
import random
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor

import httpx

from harness.config import env
from harness.wire import pack, unpack


class OverLimit(Exception):
    pass  # monthly limit reached: stop, don't fall back to the local models


def _client():
    # Modal can take minutes when a container starts cold
    return httpx.Client(transport=httpx.HTTPTransport(retries=3, proxy=os.environ.get("HTTPS_PROXY")), timeout=900)


def ask(action, **args):
    with _client() as client:
        for wait in (5, 10, 20, 40, 60, 90, 120, None):  # 429: the endpoint is shared by every session and was not run
            r = client.post(env("MODAL_URL"), headers={"x-modal-key": env("MODAL_KEY")}, json={"action": action, **args})
            if r.status_code != 429 or wait is None:
                break
            time.sleep(wait + random.uniform(0, 5))
    if r.status_code == 402:
        raise OverLimit(r.json()["error"] + ": ask Varun")
    if r.is_error:
        raise RuntimeError(f"Modal endpoint answered {r.status_code}: {r.text[:300]}")
    return r.json()


def _job(app, cls, method, items):
    new = ask("new_job")
    warm = {"scaledown": int(os.environ["PHOTO_SCALEDOWN"])} if os.environ.get("PHOTO_SCALEDOWN") else {}
    with _client() as client:
        client.put(new["put"], content=pack(items)).raise_for_status()
        done = ask("run_job", job=new["job"], app=app, cls=cls, method=method, **warm)
        return unpack(client.get(done["get"]).raise_for_status().content)


def local():
    return os.environ.get("PHOTO_WORK") == "local"  # an EC2 or laptop does the photo work itself, without Modal


def choice(name, modal, own):
    # one setting per kind of photo work; unset is today's behaviour, and PHOTO_WORK=local still means all of it here
    return os.environ.get(name) or (own if local() else modal)


def reads_here():
    return choice("PHOTO_READ", "local", "local") == "local"  # no GPU needed; same results as Modal on 183 photos (29 Dec 2026)


def workers():
    return int(os.environ.get("PHOTO_LOCAL_WORKERS", 2))  # photos read at once here: 2 was fastest on 4 cores


_gate, _waiting, _lock = None, {}, threading.Lock()


def gate():
    # every thread's local model runs share it, so CPU and memory stay bounded however many products run at once
    global _gate
    with _lock:
        _gate = _gate or threading.BoundedSemaphore(workers())
    return _gate


def _send(app, cls, method, items, size):
    groups = [items[i:i + size] for i in range(0, len(items), size)]
    with ThreadPoolExecutor(int(os.environ.get("PHOTO_PARALLEL", 8))) as pool:
        return [out for group in pool.map(lambda g: _job(app, cls, method, g), groups) for out in group]


def grouped(app, cls, method, items, size=8):
    if local():
        raise RuntimeError("PHOTO_WORK=local")  # every caller then runs its local model (upscaling: a plain resize)
    # one Modal call per group, not per item: container start-up and idle time cost more than the work itself
    size = int(os.environ.get("PHOTO_GROUP", size))
    wait = float(os.environ.get("PHOTO_POOL_WAIT", 0))
    if not wait:
        return _send(app, cls, method, items, size)
    # products prepared side by side share jobs: the first caller waits a little, then sends what every thread queued
    mine, key = Future(), (app, cls, method)
    with _lock:
        queue = _waiting.setdefault(key, [])
        queue.append((items, mine))
        first = len(queue) == 1
    if first:
        time.sleep(wait)
        with _lock:
            batch = _waiting.pop(key)
        try:
            out = _send(app, cls, method, [i for its, _ in batch for i in its], size)
        except BaseException as e:
            for _, f in batch:
                f.set_exception(e)
        else:
            for its, f in batch:
                f.set_result(out[:len(its)])
                out = out[len(its):]
    return mine.result()
