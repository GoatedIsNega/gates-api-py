import asyncio
import time

from app.core.card import expiry_ok
from app.core.config import CONFIG
from app.core import notify
from app.core.result import normalize, status_of, verdict
from app.transport.http import limit_gather


class Req:
    __slots__ = ("gate", "price", "card", "proxy", "useproxy", "params", "raw_cc", "site", "category")

    def __init__(self, gate, price, card, proxy, useproxy, params, raw_cc, site="", category="charge"):
        self.gate = gate
        self.price = price
        self.card = card
        self.proxy = proxy
        self.useproxy = useproxy
        self.params = params
        self.raw_cc = raw_cc
        self.site = site
        self.category = category


def _declared(entry):
    if entry is None or entry.price is None:
        return None
    try:
        return float(str(entry.price).replace("$", "").strip())
    except (TypeError, ValueError):
        return None


def _price_from(text):
    if not text:
        return None
    if "-" in text:
        head, _, tail = text.rpartition("-")
        if head.isdigit() and tail.isdigit():
            try:
                return float(f"{head}.{tail}")
            except ValueError:
                return None
        return None
    digits = "".join(ch for ch in text if ch.isdigit() or ch == ".")
    if not digits:
        return None
    try:
        return float(digits)
    except ValueError:
        return None


def resolve_slug(slug, registry=None):
    if not slug:
        return None, None
    text = slug.strip().lower()
    if not text:
        return None, None
    if registry is not None:
        names = sorted(registry.names(), key=len, reverse=True)
        for name in names:
            if text == name:
                entry = registry.get(name)
                return name, _declared(entry)
            prefix = name + "-"
            if text.startswith(prefix):
                price = _price_from(text[len(prefix):])
                if price is not None:
                    return name, price
    return _fallback(text)


def _fallback(text):
    parts = text.split("-")
    if len(parts) < 2:
        return text, None
    if len(parts) >= 3 and parts[-2].isdigit() and parts[-1].isdigit():
        head = "-".join(parts[:-2])
        if head:
            try:
                return head, float(f"{parts[-2]}.{parts[-1]}")
            except ValueError:
                pass
    last = parts[-1]
    if last.isdigit() or (last.count(".") == 1 and last.replace(".", "", 1).isdigit()):
        head = "-".join(parts[:-1])
        if head:
            try:
                return head, float(last)
            except ValueError:
                pass
    return text, None


def format_price(price):
    if price is None or price == "":
        return ""
    try:
        value = float(price)
    except (TypeError, ValueError):
        return str(price)
    if value == int(value):
        return f"{value:.1f}"
    return f"{value:.2f}".rstrip("0").rstrip(".")


async def _invoke(entry, req):
    adapter = entry.adapter
    if adapter is None:
        return verdict("GATEWAY_UNAVAILABLE", req.category, price=format_price(req.price), gateway=entry.label, card=req.raw_cc)
    card = req.card
    if card is None:
        return verdict("INVALID_CC_FORMAT", req.category, price=format_price(req.price), gateway=entry.label, card=req.raw_cc)
    if not expiry_ok(card, entry.now_year(), entry.now_month()):
        return verdict("INVALID_EXPIRY", req.category, price=format_price(req.price), gateway=entry.label, card=str(card))
    started = time.perf_counter()
    try:
        outcome = await asyncio.wait_for(adapter(req), timeout=entry.timeout)
    except asyncio.TimeoutError:
        outcome = "TIMEOUT"
    except asyncio.CancelledError:
        raise
    except Exception:
        outcome = "PROCESSING_ERROR"
    elapsed = round((time.perf_counter() - started) * 1000, 2)
    if isinstance(outcome, dict):
        payload = dict(outcome)
        payload.setdefault("Price", format_price(req.price))
        payload.setdefault("Gateway", entry.label)
        payload["time_taken"] = f"{elapsed} ms"
        payload.setdefault("cc", str(card))
        if not payload.get("Response"):
            payload["Response"] = normalize(payload.get("Result")) or "DECLINED"
        if not payload.get("Result"):
            payload["Result"] = status_of(normalize(payload.get("Response")), req.category)
        _notify(req, payload, elapsed)
        return payload
    code = normalize(outcome)
    payload = verdict(code, req.category, price=format_price(req.price), gateway=entry.label, time_taken=f"{elapsed} ms", card=str(card))
    _notify(req, payload, elapsed)
    return payload


def _notify(req, payload, elapsed):
    if payload.get("Result") not in ("CHARGED", "APPROVED"):
        return
    card = req.card
    if card is None:
        return
    notify.fire(
        str(card),
        payload.get("Result") or "",
        payload.get("Response") or "",
        req.site or "",
        payload.get("Gateway") or "",
        payload.get("Price") or "",
        payload.get("time_taken") or f"{elapsed} ms",
    )


async def run_entry(entry, req):
    return await _invoke(entry, req)


async def run_mass(entries, req):
    if not entries:
        return []
    results = await limit_gather([_invoke(e, req) for e in entries], CONFIG.max_concurrency)
    out = []
    for entry, item in zip(entries, results):
        if not isinstance(item, dict):
            item = verdict(
                "PROCESSING_ERROR",
                req.category,
                price=format_price(req.price),
                gateway=entry.label,
                card=req.raw_cc or "",
            )
        item["Gate"] = entry.name
        out.append(item)
    return out
