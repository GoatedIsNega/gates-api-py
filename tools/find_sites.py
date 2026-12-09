import asyncio
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app.gates.shopify import discover as DISC
from app.gates.shopify import fingerprint as FP
from app.transport.http import CLIENT

CAP = float(os.environ.get("CAP", "3"))
CONCURRENCY = int(os.environ.get("CONCURRENCY", "30"))
SOURCE = os.environ.get("SOURCE") or os.path.join(ROOT, "..", "_unknown.txt")
OUT = os.environ.get("OUT") or os.path.join(ROOT, "app", "gates", "shopify", "new_sites.txt")


async def probe(host, sem, out):
    async with sem:
        try:
            price, variant, source = await asyncio.wait_for(
                DISC.product(host, None, FP.build(), cap=CAP), timeout=30
            )
        except Exception:
            return
        if not variant:
            return
        try:
            value = float(price)
        except (TypeError, ValueError):
            return
        if value <= 0 or value > CAP:
            return
        out.append((host, variant, value))
        print(f"{host:48} {variant:18} {value}", flush=True)


async def main():
    rows = [l.strip() for l in open(SOURCE, encoding="utf-8").read().splitlines() if l.strip()]
    print(f"candidates: {len(rows)} cap=${CAP}", flush=True)
    await CLIENT.start()
    sem = asyncio.Semaphore(CONCURRENCY)
    out = []
    await asyncio.gather(*[probe(h, sem, out) for h in rows])
    await CLIENT.close()
    out.sort()
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        for host, variant, value in out:
            fh.write(f"{host}:shopify:{variant}:{value}\n")
    print(f"cheap shopify found: {len(out)}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
