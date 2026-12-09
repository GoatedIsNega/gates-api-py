import os
import random
import threading

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "good_sites.txt")

_lock = threading.Lock()
_cache = {"mtime": None, "rows": []}


def _load():
    if not os.path.exists(FILE):
        return []
    stamp = os.path.getmtime(FILE)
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


def all_rows():
    with _lock:
        return list(_load())


def pick():
    with _lock:
        rows = _load()
    if not rows:
        return None
    return random.choice(rows)


def count():
    with _lock:
        return len(_load())
