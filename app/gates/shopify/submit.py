import asyncio
import json
import random
import string
import time

from app.transport.http import CLIENT

from app.gates.shopify import headers as H
from app.gates.shopify import proposal as P
from app.gates.shopify import queries as Q
from app.gates.shopify import verdict as V


def _attempt_token(token):
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=12))
    return token + "-" + suffix


async def _post(store, operation, query_id, variables, token, session_token, fingerprint, proxy, referer):
    resp = await CLIENT.request(
        "POST",
        store + Q.PERSISTED + operation,
        headers=H.checkout(store, token, session_token, fingerprint, referer),
        json={"variables": variables, "operationName": operation, "id": query_id},
        proxy=proxy,
    )
    if resp.status != 200:
        return None
    try:
        return json.loads(resp.text)
    except Exception:
        return None


def _receipt(payload):
    data = (payload or {}).get("data") or {}
    block = data.get("submitForCompletion") or {}
    receipt = block.get("receipt")
    if receipt:
        return receipt, block.get("__typename")
    receipt = data.get("receipt")
    if receipt:
        return receipt, data.get("__typename")
    return None, block.get("__typename")


def _errors(payload):
    data = (payload or {}).get("data") or {}
    block = data.get("submitForCompletion") or {}
    found = []
    for group in (block.get("errors"), data.get("errors")):
        if isinstance(group, list):
            found.extend(group)
    return found


RETRY_CODES = frozenset(
    {
        "MERCHANDISE_EXPECTED_PRICE_MISMATCH",
        "TAX_NEW_TAX_MUST_BE_ACCEPTED",
        "WAITING_PENDING_TERMS",
        "PAYMENTS_UNACCEPTABLE_PAYMENT_AMOUNT",
        "DELIVERY_DELIVERY_LINE_DETAIL_CHANGED",
        "BUYER_IDENTITY_CURRENCY_NOT_SUPPORTED_BY_SHOP",
        "BUYER_IDENTITY_PRESENTMENT_CURRENCY_DOES_NOT_MATCH",
    }
)

TERMINAL = frozenset(
    {
        "MERCHANDISE_OUT_OF_STOCK",
        "PAYMENTS_POSITIVE_AMOUNT_EXPECTED",
        "DELIVERY_ZONE_NOT_FOUND",
        "DELIVERY_INVALID_POSTAL_CODE_FOR_COUNTRY",
        "PAYMENTS_ZONE_NOT_FOUND",
        "PAYMENTS_INVALID_POSTAL_CODE_FOR_COUNTRY",
        "DELIVERY_STRATEGY_CONDITIONS_NOT_SATISFIED",
        "DELIVERY_NO_DELIVERY_STRATEGY_AVAILABLE",
        "DELIVERY_NO_DELIVERY_STRATEGY_AVAILABLE_FOR_MERCHANDISE_LINE",
        "BUYER_ADDRESS_INVALID_FOR_COUNTRY",
        "MERCHANDISE_LINE_REMOVED",
        "REQUIRED_ARTIFACTS_UNAVAILABLE",
        "VALIDATION_CUSTOM",
        "CAPTCHA_TOKEN_NOT_VALID_FOR_SESSION",
        "CAPTCHA_METADATA_MISSING",
    }
)


def _codes(errors):
    return [str(e.get("code") or "").upper() for e in errors or () if isinstance(e, dict)]


def _adopt(payload_vars, block):
    seller = block.get("sellerProposal") or {}
    running = (seller.get("runningTotal") or {}).get("value") or {}
    total = running.get("amount")
    currency = running.get("currencyCode")
    tax = ((seller.get("tax") or {}).get("totalTaxAmountV2") or {}).get("amount")
    inp = payload_vars.get("input") or {}

    if tax is not None:
        value = ((inp.get("taxes") or {}).get("proposedTotalAmount") or {}).setdefault("value", {})
        value["amount"] = str(tax)
        if currency:
            value["currencyCode"] = currency

    if total is not None:
        amount = str(total)
        lines = (inp.get("payment") or {}).get("paymentLines") or []
        for line in lines:
            value = line.setdefault("amount", {}).setdefault("value", {})
            value["amount"] = amount
            if currency:
                value["currencyCode"] = currency
        payment = inp.get("payment") or {}
        if payment.get("totalAmount") and isinstance(payment["totalAmount"], dict):
            target = payment["totalAmount"]
            if "value" in target:
                target["value"]["amount"] = amount
                if currency:
                    target["value"]["currencyCode"] = currency

    if currency:
        for line in ((inp.get("taxes") or {}).get("proposedExemptions") or []):
            if isinstance(line, dict) and "value" in line:
                pass
        merchandise = inp.get("merchandise") or {}
        for line in merchandise.get("merchandiseLines") or []:
            expected = line.get("expectedTotalPrice") or {}
            value = expected.get("value")
            if value is not None:
                if "currencyCode" in value:
                    value["currencyCode"] = currency
    return seller


async def send(store, token, session_token, fingerprint, variables, proxy=None, referer=None, rounds=4):
    payload_vars = dict(variables)
    payload_vars["attemptToken"] = _attempt_token(token)
    last = None
    for _ in range(rounds):
        payload = await _post(
            store, Q.SUBMIT, Q.SUBMIT_ID, payload_vars, token, session_token, fingerprint, proxy, referer
        )
        if payload is None:
            return last, None
        block = (payload.get("data") or {}).get("submitForCompletion") or {}
        typename = block.get("__typename")
        if typename == "Throttled":
            queue = block.get("queueToken")
            if queue:
                payload_vars["queueToken"] = queue
            await asyncio.sleep(0.8)
            payload_vars["attemptToken"] = _attempt_token(token)
            continue
        receipt, _ = _receipt(payload)
        if receipt:
            return receipt, typename
        errors = _errors(payload)
        codes = _codes(errors)
        if any(code in TERMINAL for code in codes):
            return {"__errors__": errors}, typename
        if any(code in RETRY_CODES for code in codes):
            _adopt(payload_vars, block)
            queue = block.get("queueToken")
            if queue:
                payload_vars["queueToken"] = queue
            await asyncio.sleep(0.15)
            payload_vars["attemptToken"] = _attempt_token(token)
            last = {"__errors__": errors}
            continue
        if errors:
            return {"__errors__": errors}, typename
        return last, typename
    return last, None


async def poll(store, token, session_token, fingerprint, receipt, proxy=None, referer=None, budget=4):
    receipt_id = receipt.get("id")
    if not receipt_id:
        return None
    variables = {"receiptId": receipt_id}
    delay = V.poll_delay(receipt)
    for _ in range(budget):
        if not V.processing(receipt):
            return receipt
        await asyncio.sleep(delay)
        payload = await _post(
            store, Q.POLL, Q.POLL_ID, variables, token, session_token, fingerprint, proxy, referer
        )
        if payload is None:
            return receipt
        data = payload.get("data") or {}
        updated = data.get("receipt")
        if not updated:
            return receipt
        receipt = updated
        delay = V.poll_delay(receipt)
    return receipt
