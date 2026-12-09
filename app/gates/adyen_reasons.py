from app.core import result as R

REASONS = {
    "0": "AUTHORISED",
    "2": "REFUSED",
    "3": "REFERRAL",
    "4": "ACQUIRER_ERROR",
    "5": "BLOCKED_CARD",
    "6": "EXPIRED_CARD",
    "7": "INVALID_AMOUNT",
    "8": "INVALID_CARD_NUMBER",
    "9": "ISSUER_UNAVAILABLE",
    "10": "NOT_SUPPORTED",
    "11": "3D_NOT_AUTHENTICATED",
    "12": "NOT_ENOUGH_BALANCE",
    "14": "ACQUIRER_FRAUD",
    "15": "CANCELLED",
    "16": "SHOPPER_CANCELLED",
    "17": "INVALID_PIN",
    "18": "PIN_TRIES_EXCEEDED",
    "19": "PIN_VALIDATION_NOT_POSSIBLE",
    "20": "FRAUD",
    "21": "NOT_SUBMITTED",
    "22": "FRAUD_CANCELLED",
    "23": "NOT_SUPPORTED",
    "24": "CVV_DECLINED",
    "25": "RESTRICTED_CARD",
    "26": "REVOCATION_OF_AUTH",
    "27": "DO_NOT_HONOR",
    "28": "WITHDRAWAL_AMOUNT_EXCEEDED",
    "29": "WITHDRAWAL_COUNT_EXCEEDED",
    "31": "FRAUD_SUSPECTED",
    "32": "AVS_DECLINED",
    "33": "CARD_REQUIRES_ONLINE_PIN",
    "34": "NO_CHECKING_ACCOUNT",
    "35": "NO_SAVINGS_ACCOUNT",
    "36": "MOBILE_PIN_REQUIRED",
    "37": "CONTACTLESS_FALLBACK",
    "38": "CHALLENGE",
    "39": "RREQ_NOT_RECEIVED",
    "40": "PAYMENT_NETWORK_UNREACHABLE",
    "41": "CVM_REQUIRED",
    "42": "CHALLENGE",
    "46": "RETRY_BLOCKED",
    "50": "TOKEN_REVOKED",
}

CODE_TO_RESULT = {
    "0": R.SUCCESS,
    "12": R.INSUFFICIENT_FUNDS,
    "17": R.INVALID_PIN,
    "18": R.PIN_TRIES_EXCEEDED,
    "19": R.PIN_VALIDATION_NOT_POSSIBLE,
    "24": R.CVV_DECLINED,
    "28": R.WITHDRAWAL_AMOUNT_EXCEEDED,
    "29": R.WITHDRAWAL_COUNT_EXCEEDED,
    "32": R.AVS_DECLINED,
    "33": R.CARD_REQUIRES_ONLINE_PIN,
    "36": R.MOBILE_PIN_REQUIRED,
}

DECLINE_TO_RESULT = {
    "3": R.CALL_ISSUER,
    "4": R.PROCESSING_ERROR,
    "5": R.BLOCKED_CARD,
    "6": R.EXPIRED_CARD,
    "7": R.PROCESSING_ERROR,
    "8": R.INCORRECT_NUMBER,
    "9": R.CALL_ISSUER,
    "10": R.NOT_SUPPORTED,
    "11": R.CHALLENGE,
    "14": R.FRAUD_SUSPECTED,
    "15": R.DECLINED_CARD,
    "16": R.DECLINED_CARD,
    "20": R.FRAUD_SUSPECTED,
    "21": R.PROCESSING_ERROR,
    "22": R.FRAUD_SUSPECTED,
    "23": R.NOT_SUPPORTED,
    "25": R.RESTRICTED_CARD,
    "26": R.RESTRICTED_CARD,
    "27": R.DO_NOT_HONOR,
    "31": R.FRAUD_SUSPECTED,
    "34": R.NOT_SUPPORTED,
    "35": R.NOT_SUPPORTED,
    "37": R.DECLINED_CARD,
    "38": R.CHALLENGE,
    "39": R.CHALLENGE,
    "40": R.TRY_AGAIN,
    "41": R.TRY_AGAIN,
    "42": R.CHALLENGE,
    "46": R.TRY_AGAIN,
    "50": R.RESTRICTED_CARD,
}

APPROVED_CODES = frozenset(CODE_TO_RESULT)

APPROVED_REASONS = frozenset(
    {
        "avs declined",
        "card requires online pin",
        "mobile pin required",
        "withdrawal amount exceeded",
        "withdrawal count exceeded",
        "cvc declined",
        "invalid pin",
        "pin tries exceeded",
        "pin validation not possible",
        "not enough balance",
        "notenoughbalance",
    }
)

MESSAGE_CODES = (
    ("invalid card number", "8"),
    ("invalid number", "8"),
    ("expired card", "6"),
    ("cvc declined", "24"),
    ("cvv declined", "24"),
    ("avs declined", "32"),
    ("not enough balance", "12"),
    ("insufficient funds", "12"),
    ("refused", "2"),
)


def label(code, reason=None):
    text = str(code or "").strip()
    if text.isdigit():
        return REASONS.get(text, "DECLINED")
    if reason:
        return str(reason).replace(" ", "_").replace("-", "_").upper()
    return "DECLINED"


def from_code(code):
    text = str(code or "").strip()
    if not text.isdigit():
        return None
    return CODE_TO_RESULT.get(text) or DECLINE_TO_RESULT.get(text)


def from_reason(reason):
    text = str(reason or "").strip().lower().replace("_", " ")
    if not text:
        return None
    if text in APPROVED_REASONS:
        return R.INSUFFICIENT_FUNDS
    return None


def from_message(message):
    low = str(message or "").lower()
    for needle, code in MESSAGE_CODES:
        if needle in low:
            return from_code(code) or R.DECLINED_CARD
    return None


def resolve(code=None, reason=None, message=None):
    mapped = from_code(code)
    if mapped:
        return mapped
    mapped = from_reason(reason)
    if mapped:
        return mapped
    mapped = from_message(message)
    if mapped:
        return mapped
    return R.DECLINED_CARD


def authorized(code=None):
    return str(code or "").strip() in ("0", "")


RESULT_CODE_MAP = {
    "authorised": R.SUCCESS,
    "authorized": R.SUCCESS,
    "received": R.SUCCESS,
    "refused": R.DECLINED_CARD,
    "declined": R.DECLINED_CARD,
    "cancelled": R.DECLINED_CARD,
    "canceled": R.DECLINED_CARD,
    "error": R.PROCESSING_ERROR,
    "notfound": R.PROCESSING_ERROR,
    "redirectshopper": R.CHALLENGE,
    "identificationshopper": R.CHALLENGE,
    "challengeshopper": R.CHALLENGE,
    "pending": R.CHALLENGE,
}


def from_result_code(value):
    return RESULT_CODE_MAP.get(str(value or "").strip().lower())


def raw_text(body):
    reason = body.get("refusalReason")
    if reason:
        return str(reason).strip()
    return str(body.get("resultCode") or "").strip()


def settle(body):
    result_code = str(body.get("resultCode") or "").strip().lower()
    text = raw_text(body)
    if result_code in ("authorised", "authorized", "received"):
        return {"Response": text or "Authorised", "Result": R.CHARGED}
    if result_code in ("redirectshopper", "identificationshopper", "challengeshopper", "pending"):
        return {"Response": text or body.get("resultCode"), "Result": R.DECLINED}
    code = resolve(body.get("refusalReasonCode"), body.get("refusalReason"), text)
    if result_code in ("error", "notfound"):
        return {"Response": text or "Error", "Result": R.DECLINED}
    if result_code in ("cancelled", "canceled"):
        return {"Response": text or body.get("resultCode"), "Result": R.DECLINED}
    if not text:
        text = label(body.get("refusalReasonCode"), body.get("refusalReason"))
    return {"Response": text, "Result": R.status_of(code, "charge")}
