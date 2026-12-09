import os
import random
import threading

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "good_sites.txt")

_lock = threading.Lock()
_cache = {"mtime": None, "rows": []}
_fails = {}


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


def pick(exclude=None):
    with _lock:
        rows = _load()
    if not rows:
        return None
    if exclude:
        rows = [r for r in rows if r["store"] not in exclude] or rows
    return random.choice(rows)


def penalize(store):
    if not store:
        return 0
    with _lock:
        _fails[store] = _fails.get(store, 0) + 1
        return _fails[store]


def evict(store):
    if not store:
        return False
    with _lock:
        rows = _load()
        keep = [r for r in rows if r["store"] != store]
        if len(keep) == len(rows):
            return False
        lines = []
        for row in keep:
            parts = [row["store"], row["gate"], row["variant"]]
            if row.get("price"):
                parts.append(row["price"])
            lines.append(":".join(parts))
        with open(FILE, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(lines) + "\n")
        _fails.pop(store, None)
        _cache["mtime"] = None
        _cache["rows"] = []
    return True


def count():
    with _lock:
        return len(_load())
