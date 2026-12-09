import json

from app.transport.http import CLIENT

from app.gates.shopify import headers as H
from app.gates.shopify import queries as Q

_SUBMIT_TYPES = ("SubmitSuccess", "SubmitAlreadyAccepted", "SubmittedForCompletion")


def endpoint(store, operation):
    return store + Q.PERSISTED + operation


def _first(delivery_lines):
    for line in delivery_lines or ():
        if line.get("__typename") == "PurchaseOrderDeliveryLine":
            return line
    return (delivery_lines or [None])[0]


def merchandise_input(variant_number, stable_id, price, currency):
    return {
        "merchandiseLines": [
            {
                "stableId": stable_id,
                "merchandise": {
                    "productVariantReference": {
                        "id": "gid://shopify/ProductVariantMerchandise/" + str(variant_number),
                        "variantId": "gid://shopify/ProductVariant/" + str(variant_number),
                        "properties": [],
                        "sellingPlanId": None,
                        "sellingPlanDigest": None,
                    }
                },
                "quantity": {"items": {"value": 1}},
                "expectedTotalPrice": {"value": {"amount": str(price), "currencyCode": currency}},
                "lineComponentsSource": None,
                "lineComponents": [],
            }
        ]
    }


def base_variables(variant_number, stable_id, price, currency, queue_token=None, checkpoint=None):
    return {
        "checkpointData": checkpoint,
        "queueToken": queue_token,
        "merchandise": merchandise_input(variant_number, stable_id, price, currency),
        "discounts": {"lines": [], "acceptUnexpectedDiscounts": True},
        "delivery": {
            "deliveryLines": [],
            "noDeliveryRequired": [],
            "useProgressiveRates": False,
            "prefetchShippingRatesStrategy": None,
            "supportsSplitShipping": True,
        },
        "deliveryExpectations": {"deliveryExpectationLines": []},
    }


def extract(payload):
    if not isinstance(payload, dict):
        payload = {}
    session = (payload.get("data") or {}).get("session") or {}
    negotiate = session.get("negotiate") or {}
    result = negotiate.get("result") or {}
    state = {
        "typename": result.get("__typename"),
        "queue_token": result.get("queueToken"),
        "checkpoint": result.get("checkpointData"),
        "errors": list(negotiate.get("errors") or ()) + list(result.get("errors") or ()),
        "seller": result.get("sellerProposal") or {},
        "buyer": result.get("buyerProposal") or {},
        "receipt": None,
        "submit_typename": None,
        "submit_errors": [],
    }
    for candidate in (result, session):
        receipt = (candidate or {}).get("receipt")
        if receipt:
            state["receipt"] = receipt
            break
    seller = state["seller"]
    delivery = seller.get("delivery") or {}
    line = _first(delivery.get("deliveryLines"))
    state["delivery_line"] = line
    state["delivery_lines"] = list(delivery.get("deliveryLines") or ())
    state["needs_shipping"] = bool(seller.get("isShippingRequired"))
    payment = seller.get("payment") or {}
    state["payment_lines"] = list(payment.get("availablePayments") or payment.get("paymentLines") or ())
    money = seller.get("runningTotal") or {}
    state["running_total"] = (money.get("value") or {}).get("amount")
    tax = seller.get("tax") or {}
    state["tax_typename"] = tax.get("__typename")
    expectations = seller.get("deliveryExpectations") or {}
    state["poll_delay"] = expectations.get("pollDelay")
    state["poll_task"] = expectations.get("taskId")
    state["needs_shipping_poll"] = (
        delivery.get("__typename") == "PendingTerms"
        or result.get("__typename") == "PendingTerms"
        or bool(state["poll_task"])
    )
    state["stable_id"] = _stable_id(seller)
    state["variant_id"] = _variant_id(seller)
    return state


def _stable_id(seller):
    merchandise = seller.get("merchandise") or {}
    for line in merchandise.get("merchandiseLines") or ():
        if line.get("stableId"):
            return line["stableId"]
    return None


def _variant_id(seller):
    merchandise = seller.get("merchandise") or {}
    for line in merchandise.get("merchandiseLines") or ():
        variant = (line.get("merchandise") or {}).get("variantId") or ""
        if variant:
            return variant if variant.startswith("gid://") else "gid://shopify/ProductVariant/" + variant.rsplit("/", 1)[-1]
    return None


async def poll_shipping(store, token, session_token, fingerprint, variables, state, proxy=None, referer=None):
    import asyncio

    delay_ms = state.get("poll_delay")
    try:
        seconds = float(delay_ms) / 1000.0
    except (TypeError, ValueError):
        seconds = 0.5
    seconds = max(0.15, min(seconds, 0.5))
    task = state.get("poll_task")
    if task:
        variables["deliveryExpectations"] = {
            "deliveryExpectationLines": [{"taskId": task}]
        }
    latest = state
    for _ in range(2):
        await asyncio.sleep(seconds)
        payload = await run(store, token, session_token, fingerprint, variables, proxy, referer)
        if payload is None:
            break
        candidate = extract(payload)
        if candidate.get("queue_token"):
            variables["queueToken"] = candidate["queue_token"]
        if candidate.get("checkpoint"):
            variables["checkpointData"] = candidate["checkpoint"]
        latest = candidate
        handle = ((candidate.get("delivery_line") or {}).get("deliveryStrategy") or {}).get("handle")
        if handle or not candidate.get("needs_shipping"):
            break
    return latest


async def run(store, token, session_token, fingerprint, variables, proxy=None, referer=None):
    resp = await CLIENT.request(
        "POST",
        endpoint(store, Q.PROPOSAL),
        headers=H.checkout(store, token, session_token, fingerprint, referer),
        json={
            "variables": variables,
            "operationName": Q.PROPOSAL,
            "id": Q.PROPOSAL_ID,
        },
        proxy=proxy,
    )
    if resp.status != 200:
        return None
    try:
        return json.loads(resp.text)
    except Exception:
        return None
