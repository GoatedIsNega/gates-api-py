import asyncio
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app.core.card import parse
from app.core.executor import Req
from app.gates.shopify import discover as DISC
from app.gates.shopify import fingerprint as FP
from app.gates import REGISTRY
from app.gates.registry import discover
from app.transport.http import CLIENT

SITES = os.path.join(ROOT, "app", "gates", "shopify", "sites.txt")
OUT = os.environ.get("OUT_FILE") or os.path.join(ROOT, "app", "gates", "shopify", "good_sites.txt")
RAW = os.environ.get("RAW_FILE") or os.path.join(ROOT, "app", "gates", "shopify", "validate_raw.json")

CARD = "4147202469123457|03|2029|123"
GOOD_RESULTS = frozenset({"CHARGED", "APPROVED", "DECLINED"})
BAD_RESPONSES = frozenset(
    {
        "SESSION_TOKEN_EMPTY",
        "NO_SIGNATURE",
        "PROPOSAL_FAILED",
        "SUBMIT_FAILED",
        "SITE_UNREACHABLE",
        "PROCESSING_ERROR",
        "GATEWAY_UNAVAILABLE",
        "OUT_OF_STOCK",
        "TIMEOUT",
        "PROXY_DEAD",
        "NO_RESPONSE",
        "UNKNOWN_DECLINE",
    }
)
CONCURRENCY = 6
PER_SITE_TIMEOUT = 100


def read_sites():
    rows = []
    site = None
    gateway = None
    for line in open(SITES, encoding="utf-8", errors="replace").read().splitlines():
        text = line.strip()
        if not text:
            continue
        if text.lower().startswith("site :"):
            site = text.split(":", 1)[1].strip()
            gateway = None
            continue
        if text.lower().startswith("gateway :"):
            gateway = text.split(":", 1)[1].strip()
            if site and "shopify" in (gateway or "").lower():
                rows.append(site)
            continue
    return list(dict.fromkeys(rows))


VARIANT_CACHE = {}
PRICE_CACHE = {}


async def resolve_variant(site):
    if site in VARIANT_CACHE:
        return
    fp = FP.build()
    price, variant, _ = await DISC.product(site, None, fp)
    if variant:
        VARIANT_CACHE[site] = variant
        PRICE_CACHE[site] = price


async def probe(site, entry, card, sem, out):
    async with sem:
        await resolve_variant(site)
        req = Req("shopify", None, card, None, False, {}, CARD, site, "charge")
        try:
            outcome = await asyncio.wait_for(entry.adapter(req), timeout=PER_SITE_TIMEOUT)
        except asyncio.TimeoutError:
            outcome = "TIMEOUT"
        except Exception as exc:
            outcome = "ERROR:" + type(exc).__name__
        record = {"site": site, "outcome": outcome if isinstance(outcome, str) else dict(outcome)}
        record["variant"] = VARIANT_CACHE.get(site)
        record["price"] = PRICE_CACHE.get(site)
        detail = outcome if isinstance(outcome, str) else outcome
        response = detail if isinstance(detail, str) else detail.get("Response")
        result = "DECLINED" if isinstance(detail, str) else detail.get("Result")
        ok = result == "DECLINED" and str(response).upper() not in BAD_RESPONSES
        if ok:
            record["response"] = response
            record["result"] = result
        out.append(record)
        marker = "OK " if ok else "-- "
        print(f"{marker}{site:44} {response}", flush=True)


async def main():
    discover()
    entry = REGISTRY.get("shopify")
    card = parse(CARD)
    rows = read_sites()
    only = os.environ.get("ONLY_FILE")
    if only and os.path.exists(only):
        rows = []
        for raw in open(only, encoding="utf-8").read().splitlines():
            text = raw.strip()
            if not text:
                continue
            parts = text.split(":")
            if len(parts) >= 5:
                rows.append(parts[0] + ":" + parts[1])
            elif len(parts) >= 2 and parts[0].startswith("http"):
                rows.append(text.split("/products.json")[0])
    print(f"sites: {len(rows)}", flush=True)
    await CLIENT.start()
    sem = asyncio.Semaphore(CONCURRENCY)
    results = []
    tasks = [probe(site, entry, card, sem, results) for site in rows]
    await asyncio.gather(*tasks)
    await CLIENT.close()
    good = [r for r in results if r.get("result") == "DECLINED" and r.get("response")]
    good.sort(key=lambda r: r["site"])
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        for r in good:
            variant = r.get("variant") or ""
            price = r.get("price") or ""
            gate = "shopify"
            fh.write(f"{r['site']}:{gate}:{variant}:{price}\n")
    with open(RAW, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(results, fh, indent=2)
    print(f"good: {len(good)} / {len(rows)}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
