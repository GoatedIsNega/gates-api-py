import html
import re

from app.transport.http import CLIENT

STOCK_MARKERS = (
    "stock_problems",
    "Some items in your cart are no longer available. Please update your cart.",
    "This product is currently unavailable.",
    "This item is currently out of stock but will be shipped once available.",
    "Sold Out.",
    "stock-problems",
)

_SESSION_PATTERNS = (
    r"checkout_one_session_token=([^;]+)",
    r'name=["\']serialized-sessionToken["\'][^>]*content=["\']&quot;([^&]+)&quot;',
    r'name=["\']serialized-sessionToken["\'][^>]*content=["\']([^"\']+)["\']',
    r'"serializedSessionToken"\s*:\s*"([^"]+)"',
    r'data-session-token=["\']([^"\']+)["\']',
    r'"sessionToken"\s*:\s*"([A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)"',
)

_QUEUE_PATTERNS = (
    r'name=["\']serialized-queueToken["\'][^>]*content=["\']&quot;([^&]+)&quot;',
    r'name=["\']serialized-queueToken["\'][^>]*content=["\']([^"\']+)["\']',
    r"queueToken&quot;:&quot;([^&]+)&quot;",
    r'"queueToken"\s*:\s*"([^"]+)"',
    r"queueToken=([^&;]+)",
)

_CHECKOUT_PATTERNS = (
    r'<meta name="serialized-initial-url" content="&quot;(https://[^&]+/checkouts/[^&]+)&quot;"',
    r"Location:\s*(https://[^\s]+/checkouts/[^\s]+)",
    r"window\.location\s*=\s*[\"\'](https://[^\"\']+/checkouts/[^\"\']+)[\"\']",
)

_SIGNATURE = r"checkoutCardsinkCallerIdentificationSignature&quot;:&quot;([a-zA-Z0-9_.-]+)&quot;"

_VALID_TOKEN = re.compile(r"^(?:[a-f0-9-]+|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)$", re.I)


def _first(patterns, text, flags=0):
    for pattern in patterns:
        match = re.search(pattern, text, flags)
        if match and match.group(1).strip():
            return match.group(1).strip()
    return None


def session_token(text, headers):
    cookie = headers.get("set-cookie", "") if headers else ""
    match = re.search(r"checkout_one_session_token=([^;]+)", cookie)
    if match:
        return match.group(1)
    token = _first(_SESSION_PATTERNS, text or "", re.I)
    if token:
        return token
    if headers:
        header = headers.get("X-Checkout-One-Session-Token")
        if header:
            return header
    return None


def queue_token(text):
    token = _first(_QUEUE_PATTERNS, text or "", re.I)
    if token:
        return token
    unescaped = html.unescape(text or "")
    return _first((r'"queueToken"\s*:\s*"([^"]+)"',), unescaped)


def checkout_url(text, headers, final_url):
    found = _first(_CHECKOUT_PATTERNS, text or "", re.I)
    if found:
        return found
    location = headers.get("Location") if headers else None
    if location:
        return location
    if "/checkouts/" in final_url:
        return final_url
    return None


def checkout_token(url):
    if not url:
        return None
    match = re.search(r"/cn/([^/?]+)", url)
    return match.group(1) if match else None


def signature(text):
    match = re.search(_SIGNATURE, text or "")
    return match.group(1) if match else None


def currency(text):
    match = re.search(r"&quot;currencyCode&quot;:&quot;([A-Z]{3})&quot;", text or "")
    return match.group(1) if match else None


def country_code(text):
    match = re.search(r"&quot;countryCode&quot;:&quot;([A-Z]{2})&quot;,&quot;", text or "")
    return match.group(1) if match else None


def stable_id(text):
    body = text or ""
    for pattern in (
        r'"stableId":"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"',
        r"stableId&quot;:&quot;([a-zA-Z0-9_-]+)&quot;",
    ):
        match = re.search(pattern, body)
        if match:
            return match.group(1)
    unescaped = html.unescape(body)
    match = re.search(r'"stableId":"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"', unescaped)
    return match.group(1) if match else None


def variant_gid(text):
    body = html.unescape(text or "")
    match = re.search(r'"variantId":"(gid://shopify/ProductVariant/\d+)"', body)
    return match.group(1) if match else None


def shipping_required(text):
    match = re.search(r'"isShippingRequired":(true|false)', html.unescape(text or ""))
    return match.group(1) == "true" if match else None


def payment_identifier(text):
    match = re.search(r"paymentMethodIdentifier&quot;:&quot;([a-zA-Z0-9_-]+)&quot;", text or "")
    return match.group(1) if match else None


def out_of_stock(text):
    body = text or ""
    return any(marker in body for marker in STOCK_MARKERS)


def valid(token):
    if not token:
        return False
    if len(token) > 50:
        return True
    return bool(_VALID_TOKEN.match(token))


async def open_checkout(base, variant_id, proxy, fingerprint):
    headers = {
        "accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,"
            "image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7"
        ),
        "accept-language": fingerprint["accept_language"],
        "priority": "u=0, i",
        "sec-ch-ua": fingerprint["sec_ch_ua"],
        "sec-ch-ua-mobile": fingerprint["sec_ch_ua_mobile"],
        "sec-ch-ua-platform": fingerprint["sec_ch_ua_platform"],
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "none",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": fingerprint["ua"],
    }
    resp = await CLIENT.request(
        "GET", base + "/cart/" + variant_id + ":1", headers=headers, proxy=proxy
    )
    text = resp.text
    result = {
        "status": resp.status,
        "text": text,
        "out_of_stock": out_of_stock(text),
        "session_token": session_token(text, resp.headers),
        "queue_token": queue_token(text),
        "checkout_url": checkout_url(text, resp.headers, resp.url),
        "currency": currency(text),
        "country_code": country_code(text),
        "stable_id": stable_id(text),
        "payment_identifier": payment_identifier(text),
        "signature": signature(text),
        "final_url": resp.url,
    }
    result["checkout_token"] = checkout_token(result["checkout_url"])
    result["variant_gid"] = variant_gid(text)
    if result["checkout_url"]:
        page = await _checkout_page(result["checkout_url"], proxy, fingerprint)
        if page:
            result["stable_id"] = stable_id(page) or result["stable_id"]
            result["variant_gid"] = variant_gid(page) or result["variant_gid"]
            result["signature"] = signature(page) or result["signature"]
            required = shipping_required(page)
            if required is not None:
                result["requires_shipping"] = required
    return result


async def _checkout_page(url, proxy, fingerprint):
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "accept-language": fingerprint["accept_language"],
        "sec-ch-ua": fingerprint["sec_ch_ua"],
        "sec-ch-ua-mobile": fingerprint["sec_ch_ua_mobile"],
        "sec-ch-ua-platform": fingerprint["sec_ch_ua_platform"],
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "upgrade-insecure-requests": "1",
        "user-agent": fingerprint["ua"],
    }
    base = url.split("?")[0].rstrip("/")
    for candidate in (base, base + "/en-us", base + "/en-gb", base + "/en-in"):
        resp = await CLIENT.request("GET", candidate, headers=headers, proxy=proxy)
        if resp.status == 200 and len(resp.text) > 20000:
            return resp.text
    return None


LOCALES = ("en-us", "en-gb", "en-ca", "en-au")



