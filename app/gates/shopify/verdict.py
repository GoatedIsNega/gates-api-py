from app.core import result as R

_FAILED = "FailedReceipt"
_PROCESSED = "ProcessedReceipt"
_PROCESSING = ("ProcessingReceipt", "WaitingReceipt")
_ACTION = "ActionRequiredReceipt"

_CODE_MAP = {
    "GENERIC_ERROR": R.DECLINED_CARD,
    "PAYMENT_FAILED": R.DECLINED_CARD,
    "INSUFFICIENT_FUNDS": R.INSUFFICIENT_FUNDS,
    "INVALID_CARD_NUMBER": R.INCORRECT_NUMBER,
    "EXPIRED_CARD": R.EXPIRED_CARD,
    "INCORRECT_CVC": R.CVV_DECLINED,
    "CVV_FAILED": R.CVV_DECLINED,
    "CARD_DECLINED": R.DECLINED_CARD,
    "DO_NOT_HONOR": R.DO_NOT_HONOR,
    "FRAUD_SUSPECTED": R.FRAUD_SUSPECTED,
    "PICKUP_CARD": R.PICKUP_CARD,
    "RESTRICTED_CARD": R.RESTRICTED_CARD,
    "CALL_ISSUER": R.CALL_ISSUER,
    "TRY_AGAIN": R.TRY_AGAIN,
    "PROCESSING_ERROR": R.PROCESSING_ERROR,
    "INVENTORY_CLAIM_FAILURE": R.PROCESSING_ERROR,
    "INVENTORY_RESERVATION_FAILURE": R.PROCESSING_ERROR,
    "ORDER_CREATION_FAILURE": R.PROCESSING_ERROR,
    "RECEIPT_TIMED_OUT": R.TIMEOUT,
}

_LABELS = {
    "GENERIC_ERROR": "CARD_DECLINED",
    "PAYMENT_FAILED": "CARD_DECLINED",
    "CAPTCHA_REQUIRED": "CARD_DECLINED",
}

_STATUS = {
    "CHALLENGE": R.DECLINED,
    "PROCESSING_ERROR": R.DECLINED,
    "TIMEOUT": R.DECLINED,
}


def kind(receipt):
    return (receipt or {}).get("__typename") or ""


def processed(receipt):
    return kind(receipt) == _PROCESSED


def processing(receipt):
    return kind(receipt) in _PROCESSING


def action(receipt):
    return kind(receipt) == _ACTION


def failed(receipt):
    return kind(receipt) == _FAILED


def poll_delay(receipt):
    value = (receipt or {}).get("pollDelay")
    try:
        millis = float(value)
    except (TypeError, ValueError):
        return 0.35
    if millis <= 0 or millis > 5000:
        return 0.35
    return millis / 1000.0


def code_of(receipt):
    error = (receipt or {}).get("processingError") or {}
    return str(error.get("code") or "").upper()


def label(code):
    if not code:
        return "Payment Failed"
    return _LABELS.get(code, code.replace("_", " ").title())


def charge_url(receipt):
    for key in ("purchaseOrder",):
        order = (receipt or {}).get(key) or {}
        target = order.get("checkoutCompletionTarget")
        if target == "ORDER":
            return True
    return False


def failed_verdict(receipt):
    code = code_of(receipt)
    mapped = _CODE_MAP.get(code, R.DECLINED_CARD)
    return {"Response": label(code), "Result": R.status_of(mapped, "charge")}


def processed_verdict(receipt):
    order = (receipt or {}).get("purchaseOrder") or {}
    amount = None
    money = order.get("totalAmountToPay") or {}
    if money.get("amount"):
        amount = money.get("amount")
    return {"Response": "Payment Paid", "Result": R.CHARGED, "Price": amount}


def action_verdict(receipt):
    action_block = (receipt or {}).get("action") or {}
    kind_name = str(action_block.get("__typename") or "")
    if "CompletePaymentChallenge" in kind_name:
        return {"Response": "3D Secure Required", "Result": R.DECLINED}
    return {"Response": "Action Required", "Result": R.DECLINED}


def captcha_verdict():
    return {"Response": "CARD_DECLINED", "Result": R.DECLINED}
