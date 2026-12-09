from app.gates.shopify import session as SESS

PINNED = {}


def key(store, variant):
    return store + "|" + str(variant)


def pin(store, variant, price=None):
    PINNED[key(store, variant)] = price


def price_of(store, variant):
    return PINNED.get(key(store, variant))


async def open_pinned(store, variant, proxy, fingerprint):
    return await SESS.open_checkout(store, variant, proxy, fingerprint)
