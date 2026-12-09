from app.core import result as R

STATUS_SUB = {
    "SUCCESS": R.CHARGED,
    "CHARGED": R.CHARGED,
    "CAPTURED": R.CHARGED,
    "AUTHORIZED": R.APPROVED,
    "AUTHORISED": R.APPROVED,
}

DESCRIPTIONS = {
    "PAYMENT_SUCCESSFUL": R.CHARGED,
    "PAYMENT_SUCCESS": R.CHARGED,
    "TRANSACTION_SUCCESSFUL": R.CHARGED,
    "PAYMENT_PAID": R.CHARGED,
    "INSUFFICIENT_FUNDS": R.INSUFFICIENT_FUNDS,
    "NOT_ENOUGH_BALANCE": R.INSUFFICIENT_FUNDS,
    "INSUFFICIENT_BALANCE": R.INSUFFICIENT_FUNDS,
    "INVALID_CARD_NUMBER": R.INVALID_CC_FORMAT,
    "INCORRECT_NUMBER": R.INVALID_CC_FORMAT,
    "INCORRECT_CARD_NUMBER": R.INVALID_CC_FORMAT,
    "INVALID_CARD": R.INVALID_CC_FORMAT,
    "CARD_DECLINED": R.DECLINED,
    "CARD_BLOCKED": R.BLOCKED_CARD,
    "BLOCKED_CARD": R.BLOCKED_CARD,
    "RESTRICTED_CARD": R.RESTRICTED_CARD,
    "EXPIRED_CARD": R.EXPIRED_CARD,
    "CARD_EXPIRED": R.EXPIRED_CARD,
    "INVALID_EXPIRY": R.INVALID_EXPIRY,
    "CVV_DECLINED": R.CVV_DECLINED,
    "INCORRECT_CVV": R.CVV_DECLINED,
    "INVALID_CVV": R.CVV_DECLINED,
    "DO_NOT_HONOR": R.DO_NOT_HONOR,
    "FRAUD_SUSPECTED": R.FRAUD_SUSPECTED,
    "FRAUD": R.FRAUD_SUSPECTED,
    "SUSPECTED_FRAUD": R.FRAUD_SUSPECTED,
    "PICKUP_CARD": R.PICKUP_CARD,
    "LOST_CARD": R.PICKUP_CARD,
    "STOLEN_CARD": R.PICKUP_CARD,
    "NOT_SUPPORTED": R.NOT_SUPPORTED,
    "TRANSACTION_NOT_PERMITTED": R.NOT_SUPPORTED,
    "CALL_ISSUER": R.CALL_ISSUER,
    "TRY_AGAIN": R.TRY_AGAIN,
    "TRY_AGAIN_LATER": R.TRY_AGAIN,
    "WITHDRAWAL_AMOUNT_EXCEEDED": R.WITHDRAWAL_AMOUNT_EXCEEDED,
    "WITHDRAWAL_COUNT_EXCEEDED": R.WITHDRAWAL_COUNT_EXCEEDED,
    "INVALID_PIN": R.INVALID_PIN,
    "PIN_TRIES_EXCEEDED": R.PIN_TRIES_EXCEEDED,
    "CARD_REQUIRES_ONLINE_PIN": R.CARD_REQUIRES_ONLINE_PIN,
    "ONLINE_PIN_REQUIRED": R.CARD_REQUIRES_ONLINE_PIN,
    "MOBILE_PIN_REQUIRED": R.MOBILE_PIN_REQUIRED,
    "AVS_DECLINED": R.AVS_DECLINED,
    "AUTHENTICATION_FAILED": R.CHALLENGE,
    "3DS_FAILED": R.CHALLENGE,
    "OTP_REQUIRED": R.CARD_REQUIRES_ONLINE_PIN,
    "INVALID_OTP": R.INVALID_PIN,
}

REASONS = {
    "bad_request_error": R.DECLINED,
    "payment_cancelled": R.DECLINED,
    "gateway_error": R.GATEWAY_UNAVAILABLE,
    "server_error": R.PROCESSING_ERROR,
    "invalid_card": R.INVALID_CC_FORMAT,
    "insufficient_funds": R.INSUFFICIENT_FUNDS,
    "authorization_failed": R.DECLINED,
    "card_declined": R.DECLINED,
    "payment_failed": R.DECLINED,
    "authentication_failed": R.CHALLENGE,
    "authentication_required": R.CHALLENGE,
    "3ds_required": R.CHALLENGE,
    "otp_required": R.CARD_REQUIRES_ONLINE_PIN,
    "network_error": R.PROCESSING_ERROR,
    "timeout": R.TIMEOUT,
    "input_validation_failed": R.DECLINED,
}


def normalize(value):
    text = str(value or "").strip().upper()
    for token in (" ", "-", "/"):
        text = text.replace(token, "_")
    return text


def describe(description=None, reason=None):
    key = normalize(description)
    if key in DESCRIPTIONS:
        return DESCRIPTIONS[key]
    for token, code in DESCRIPTIONS.items():
        if token in key:
            return code
    key = str(reason or "").strip().lower()
    if key in REASONS:
        return REASONS[key]
    return None


def settle(description=None, reason=None, status=None):
    if status:
        mapped = STATUS_SUB.get(normalize(status))
        if mapped:
            return mapped
    mapped = describe(description, reason)
    return mapped or R.DECLINED


def label(description=None, reason=None):
    text = normalize(description)
    if text:
        return text
    text = normalize(reason)
    return text or R.DECLINED