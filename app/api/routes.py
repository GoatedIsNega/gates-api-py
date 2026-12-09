import time

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.core.card import parse as parse_card
from app.core.executor import Req, format_price, resolve_slug, run_entry, run_mass
from app.core.proxy import parse as parse_proxy
from app.core.result import verdict
from app.gates import REGISTRY

router = APIRouter()

_TRUTHY = frozenset({"1", "true", "yes", "on", "y"})

AUTO_TRIES = 6


def _pick(params, *names):
    for name in names:
        value = params.get(name)
        if value:
            return value.strip()
    return ""


def _build(params, entry, price):
    raw_cc = _pick(params, "cc", "card", "ccs")
    proxy_raw = _pick(params, "proxy", "proxies")
    proxy = parse_proxy(proxy_raw)
    useproxy = _pick(params, "useproxy", "useproxies").lower() in _TRUTHY
    card = parse_card(raw_cc)
    site = _pick(params, "site", "store")
    category = getattr(entry, "category", "charge") if entry is not None else "charge"
    return Req(entry.name, price, card, proxy, useproxy, params, raw_cc, site, category), proxy_raw, proxy


@router.get("/gate/{slug}")
async def gate_slug(request: Request, slug: str):
    params = request.query_params
    gate_name, price = resolve_slug(slug, REGISTRY)
    entry = REGISTRY.get(gate_name) if gate_name else None
    if entry is None:
        fallback_name, fallback_price = resolve_slug(slug, None)
        return JSONResponse(
            verdict("GATEWAY_UNAVAILABLE", price=format_price(fallback_price), gateway=fallback_name),
            status_code=404,
        )
    req, proxy_raw, proxy = _build(params, entry, price)
    if proxy is None and proxy_raw:
        return JSONResponse(
            verdict("PROXY_DEAD", entry.category, price=format_price(price), gateway=entry.label, card=req.raw_cc)
        )
    started = time.perf_counter()
    result = await run_entry(entry, req)
    result["Gate"] = entry.name
    result["price_hint"] = format_price(price)
    result["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
    return JSONResponse(result)


@router.get("/gates/mass")
async def gates_mass(request: Request):
    params = request.query_params
    entries = [e for e in REGISTRY.all() if e.mass and e.adapter is not None]
    if not entries:
        return JSONResponse({"Results": [], "Count": 0})
    req, proxy_raw, proxy = _build(params, entries[0], None)
    if proxy is None and proxy_raw:
        return JSONResponse(verdict("PROXY_DEAD", req.category, card=req.raw_cc))
    started = time.perf_counter()
    results = await run_mass(entries, req)
    return JSONResponse(
        {
            "Results": results,
            "Count": len(results),
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        }
    )


@router.get("/gates")
async def gates_list():
    return JSONResponse(
        {
            "Count": len(REGISTRY),
            "Gates": [
                {
                    "name": e.name,
                    "label": e.label,
                    "category": e.category,
                    "price": e.price,
                    "mass": e.mass,
                    "ready": e.adapter is not None,
                }
                for e in REGISTRY.all()
            ],
        }
    )


@router.get("/auto")
async def auto(request: Request):
    from app.gates.shopify import pool
    from app.core.result import UNRESOLVED

    params = request.query_params
    raw_cc = _pick(params, "cc", "card", "ccs")
    proxy_raw = _pick(params, "proxy", "proxies")
    proxy = parse_proxy(proxy_raw)
    useproxy = _pick(params, "useproxy", "useproxies").lower() in _TRUTHY
    card = parse_card(raw_cc)
    if proxy is None and proxy_raw:
        return JSONResponse(verdict("PROXY_DEAD", "charge", card=raw_cc))
    entry = REGISTRY.get("shopify")
    if entry is None:
        return JSONResponse(verdict("GATEWAY_UNAVAILABLE", "charge", gateway="shopify"), status_code=404)
    total = pool.count()
    if not total:
        return JSONResponse({"Results": [], "Count": 0, "Good": 0})
    started = time.perf_counter()
    tried = set()
    result = None
    row = None
    attempts = min(total, AUTO_TRIES)
    for _ in range(attempts):
        row = pool.pick(tried)
        if row is None:
            break
        tried.add(row["store"])
        merged = dict(params)
        merged["variant"] = row["variant"]
        merged["fast"] = "1"
        if row.get("price"):
            merged["price"] = row["price"]
        req = Req("shopify", row.get("price"), card, proxy, useproxy, merged, raw_cc, row["store"], "charge")
        result = await run_entry(entry, req)
        result["Gate"] = entry.name
        result["Site"] = row["store"]
        result["Variant"] = row["variant"]
        result["Attempts"] = len(tried)
        if result.get("Result") in ("APPROVED", "CHARGED"):
            pool.reward(row["store"])
            break
        code = str(result.get("Response") or "").strip().upper()
        if code not in UNRESOLVED:
            pool.reward(row["store"])
            break
        pool.penalize(row["store"])
    if result is None:
        return JSONResponse({"Results": [], "Count": 0, "Good": total})
    result["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
    return JSONResponse(result)


@router.get("/health")
async def health():
    from app.gates.shopify import pool

    return JSONResponse({"ok": True, "gates": len(REGISTRY), "good": pool.count(), "available": pool.available_count()})
