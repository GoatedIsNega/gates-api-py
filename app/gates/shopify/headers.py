CHECKOUT_CLIENT = "checkout-web/1.0"
BUILD_ID = "f4fc2d014dbe388f618d3f1b7661e6914b14164e"

PCI_ORIGIN = "https://checkout.pci.shopifyinc.com"
PCI_REFERER = PCI_ORIGIN + "/build/f128f5f/number-ltr.html?identifier=&locationURL="


def checkout(store, token, session_token, fingerprint, referer=None, fast=True):
    headers = {
        "accept": "application/json",
        "accept-language": "en-US",
        "content-type": "application/json",
        "origin": store,
        "referer": referer or (store + "/checkouts/cn/" + token + "/en-us/"),
        "user-agent": fingerprint["ua"],
        "sec-ch-ua": fingerprint["sec_ch_ua"],
        "sec-ch-ua-mobile": fingerprint["sec_ch_ua_mobile"],
        "sec-ch-ua-platform": fingerprint["sec_ch_ua_platform"],
        "shopify-checkout-client": CHECKOUT_CLIENT,
        "shopify-checkout-source": 'id="%s", type="cn"' % token,
        "x-checkout-web-build-id": BUILD_ID,
        "x-checkout-web-deploy-stage": "production",
        "x-checkout-web-server-handling": "fast",
        "x-checkout-web-server-rendering": "yes",
        "x-checkout-web-source-id": token,
    }
    if session_token:
        headers["x-checkout-one-session-token"] = session_token
    return headers


def pci(fingerprint, signature):
    headers = {
        "accept": "application/json",
        "accept-language": fingerprint["accept_language"],
        "content-type": "application/json",
        "origin": PCI_ORIGIN,
        "referer": PCI_REFERER,
        "user-agent": fingerprint["ua"],
        "sec-ch-ua": fingerprint["sec_ch_ua"],
        "sec-ch-ua-mobile": fingerprint["sec_ch_ua_mobile"],
        "sec-ch-ua-platform": fingerprint["sec_ch_ua_platform"],
    }
    if signature:
        headers["shopify-identification-signature"] = signature
    return headers


def _unused_pci(fingerprint, signature):
    return {
        "accept": "application/json",
        "accept-language": fingerprint["accept_language"],
        "content-type": "application/json",
        "origin": PCI_ORIGIN,
        "referer": PCI_REFERER,
        "user-agent": fingerprint["ua"],
        "sec-ch-ua": fingerprint["sec_ch_ua"],
        "sec-ch-ua-mobile": fingerprint["sec_ch_ua_mobile"],
        "sec-ch-ua-platform": fingerprint["sec_ch_ua_platform"],
        "shopify-identification-signature": signature,
    }
