import os
import random
import threading
import time

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "good_sites.txt")

COOLDOWN_SECONDS = 300
STRIKE_LIMIT = 3

_lock = threading.Lock()
_cache = {"mtime": None, "rows": []}
_strikes = {}
_cooldown = {}


def _load():
    if not os.path.exists(FILE):
        return []
    try:
        stamp = os.path.getmtime(FILE)
    except OSError:
        return []
    if _cache["mtime"] == stamp and _cache["rows"]:
        return _cache["rows"]
    rows = []
    for line in open(FILE, encoding="utf-8", errors="replace").read().splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        parts = text.split(":")
        if len(parts) < 3:
            continue
        scheme = parts[0]
        if not scheme.startswith("http"):
            continue
        if len(parts) >= 5:
            store = scheme + ":" + parts[1]
            gate = parts[2]
            variant = parts[3]
            price = parts[4]
        elif len(parts) == 4:
            store = scheme + ":" + parts[1]
            gate = parts[2]
            variant = parts[3]
            price = None
        else:
            continue
        if gate != "shopify" or not variant:
            continue
        rows.append({"store": store, "gate": gate, "variant": variant, "price": price})
    _cache["mtime"] = stamp
    _cache["rows"] = rows
    return rows


def _available(rows, now):
    out = []
    for row in rows:
        until = _cooldown.get(row["store"])
        if until is not None and until > now:
            continue
        out.append(row)
    return out


def all_rows():
    with _lock:
        return list(_load())


def pick(exclude=None):
    now = time.monotonic()
    with _lock:
        rows = _load()
        pool = _available(rows, now)
        if not pool:
            pool = rows
        if exclude:
            narrowed = [r for r in pool if r["store"] not in exclude]
            if narrowed:
                pool = narrowed
    if not pool:
        return None
    return random.choice(pool)


def reward(store):
    if not store:
        return
    with _lock:
        _strikes.pop(store, None)
        _cooldown.pop(store, None)


def penalize(store):
    if not store:
        return 0
    now = time.monotonic()
    with _lock:
        strikes = _strikes.get(store, 0) + 1
        _strikes[store] = strikes
        if strikes >= STRIKE_LIMIT:
            _cooldown[store] = now + COOLDOWN_SECONDS
            _strikes[store] = 0
        return strikes


def cooling(store):
    until = _cooldown.get(store)
    return until is not None and until > time.monotonic()


def count():
    with _lock:
        return len(_load())


def available_count():
    now = time.monotonic()
    with _lock:
        return len(_available(_load(), now))
