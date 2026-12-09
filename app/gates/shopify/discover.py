import json

from app.transport.http import CLIENT


MAX_PRICE = 10.0


def lowest(products, cap=MAX_PRICE):
    best_price = None
    best_id = None
    for product in products or ():
        for variant in product.get("variants") or ():
            price = variant.get("price")
            variant_id = variant.get("id")
            if not price or not variant_id:
                continue
            try:
                value = float(price)
            except (TypeError, ValueError):
                continue
            if value <= 0.01:
                continue
            if cap is not None and value > cap:
                continue
            if best_price is None or value < best_price:
                best_price = value
                best_id = str(variant_id)
    if best_id is None:
        return None, None
    return str(best_price), best_id


async def _json(url, proxy, fingerprint):
    resp = await CLIENT.request(
        "GET",
        url,
        headers={
            "accept": "application/json",
            "accept-language": fingerprint["accept_language"],
            "user-agent": fingerprint["ua"],
            "sec-ch-ua": fingerprint["sec_ch_ua"],
            "sec-ch-ua-mobile": fingerprint["sec_ch_ua_mobile"],
            "sec-ch-ua-platform": fingerprint["sec_ch_ua_platform"],
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
        },
        proxy=proxy,
    )
    if resp.status != 200:
        return None
    try:
        return json.loads(resp.text)
    except Exception:
        return None


async def _text(url, proxy, fingerprint):
    resp = await CLIENT.request(
        "GET",
        url,
        headers={
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "accept-language": fingerprint["accept_language"],
            "user-agent": fingerprint["ua"],
            "sec-ch-ua": fingerprint["sec_ch_ua"],
            "sec-ch-ua-mobile": fingerprint["sec_ch_ua_mobile"],
            "sec-ch-ua-platform": fingerprint["sec_ch_ua_platform"],
            "sec-fetch-dest": "document",
            "sec-fetch-mode": "navigate",
            "sec-fetch-site": "none",
            "upgrade-insecure-requests": "1",
        },
        proxy=proxy,
    )
    return resp.text if resp.status == 200 else ""


async def product(base, proxy=None, fingerprint=None, cap=MAX_PRICE):
    if fingerprint is None:
        from app.gates.shopify import fingerprint as fp

        fingerprint = fp.build()

    payload = await _json(base + "/products.json?limit=250", proxy, fingerprint)
    if payload:
        price, variant = lowest(payload.get("products"), cap)
        if variant:
            return price, variant, "products.json"

    payload = await _json(base + "/collections/all/products.json?limit=50", proxy, fingerprint)
    if payload:
        price, variant = lowest(payload.get("products"), cap)
        if variant:
            return price, variant, "collections"

    page = await _text(base + "/", proxy, fingerprint)
    if page:
        import re

        handles = list(dict.fromkeys(re.findall(r"/products/([a-z0-9-]+)", page.lower())))
        for handle in handles[:3]:
            payload = await _json(base + "/products/" + handle + ".js", proxy, fingerprint)
            if not payload:
                continue
            for variant in payload.get("variants") or ():
                price = variant.get("price")
                variant_id = variant.get("id")
                if not price or not variant_id:
                    continue
                try:
                    value = float(price)
                except (TypeError, ValueError):
                    continue
                if value > 0.01 and (cap is None or value <= cap):
                    return str(price), str(variant_id), "handle"

    return None, None, None
