import json

from app.transport.http import CLIENT

from app.gates.shopify import headers as H

PCI_URL = "https://checkout.pci.shopifyinc.com/sessions"


def _scope(store):
    return store.replace("https://", "").replace("http://", "").split("/")[0]


def _money(amount, currency):
    return {"value": {"amount": str(amount), "currencyCode": currency}}


async def tokenize(store, card, signature, fingerprint, proxy=None):
    body = {
        "credit_card": {
            "number": card.number,
            "month": int(card.month),
            "year": int(card.year),
            "verification_value": card.cvv,
            "start_month": None,
            "start_year": None,
            "issue_number": "",
            "name": "roy carson",
        },
        "payment_session_scope": _scope(store),
    }
    resp = await CLIENT.request(
        "POST", PCI_URL, headers=H.pci(fingerprint, signature), json=body, proxy=proxy
    )
    if resp.status != 200:
        return None
    try:
        return json.loads(resp.text).get("id")
    except Exception:
        return None


def _seller_line_price(seller):
    merchandise = seller.get("merchandise") or {}
    for line in merchandise.get("merchandiseLines") or ():
        value = ((line.get("totalAmount") or {}).get("value") or {})
        if value.get("amount"):
            return value["amount"]
    return None


def _street(address):
    return {
        "address1": address["street"],
        "address2": address.get("address2") or "",
        "city": address["city"],
        "countryCode": address["country"],
        "postalCode": address["postcode"],
        "firstName": address["first_name"],
        "lastName": address["last_name"],
        "zoneCode": address["state"],
        "phone": address.get("phone") or "",
    }


def _delivery(state, address, shipping):
    handle = ((state.get("delivery_line") or {}).get("deliveryStrategy") or {}).get("handle")
    strategy = (
        {"deliveryStrategyByHandle": {"handle": handle, "customDeliveryRate": False}, "options": {}}
        if handle
        else {
            "deliveryStrategyMatchingConditions": {
                "estimatedTimeInTransit": {"any": True},
                "shipments": {"any": True},
            },
            "options": {},
        }
    )
    line = {
        "destination": {"streetAddress": _street(address)},
        "selectedDeliveryStrategy": strategy,
        "targetMerchandiseLines": {"lines": [{"stableId": state["stable_id"]}]},
        "deliveryMethodTypes": ["SHIPPING"] if shipping else ["NONE"],
        "expectedTotalPrice": {"any": True},
        "destinationChanged": True,
    }
    if address.get("latitude") is not None and address.get("longitude") is not None:
        line["destination"]["streetAddress"]["coordinates"] = {
            "latitude": address["latitude"],
            "longitude": address["longitude"],
        }
    return {
        "deliveryLines": [line],
        "noDeliveryRequired": [],
        "useProgressiveRates": False,
        "prefetchShippingRatesStrategy": None,
        "supportsSplitShipping": True,
    }


def build(state, address, token_id, currency, variant_number, shipping=True):
    seller = state.get("seller") or {}
    total = state.get("pay_total") or state.get("running_total") or "0.0"
    tax = ((seller.get("tax") or {}).get("totalTaxAmountV2") or {}).get("amount") or "0.0"
    line_price = _seller_line_price(seller) or state.get("price") or total
    variant_gid = "gid://shopify/ProductVariant/" + str(variant_number)
    merchandise_gid = "gid://shopify/ProductVariantMerchandise/" + str(variant_number)
    return {
        "sessionInput": {"sessionToken": state.get("session_token")},
        "queueToken": state.get("queue_token"),
        "discounts": {"lines": [], "acceptUnexpectedDiscounts": True},
        "delivery": _delivery(state, address, shipping),
        "deliveryExpectations": {"deliveryExpectationLines": []},
        "merchandise": {
            "merchandiseLines": [
                {
                    "stableId": state["stable_id"],
                    "merchandise": {
                        "productVariantReference": {
                            "id": merchandise_gid,
                            "variantId": variant_gid,
                            "properties": [],
                            "sellingPlanId": None,
                            "sellingPlanDigest": None,
                        }
                    },
                    "quantity": {"items": {"value": 1}},
                    "expectedTotalPrice": _money(line_price, currency),
                    "lineComponentsSource": None,
                    "lineComponents": [],
                }
            ]
        },
        "payment": {
            "totalAmount": {"any": True},
            "paymentLines": [
                {
                    "paymentMethod": {
                        "directPaymentMethod": {
                            "paymentMethodIdentifier": state.get("payment_identifier"),
                            "sessionId": token_id,
                            "billingAddress": {"streetAddress": _street(address)},
                            "cardSource": None,
                        },
                        "giftCardPaymentMethod": None,
                        "redeemablePaymentMethod": None,
                        "walletPaymentMethod": None,
                        "walletsPlatformPaymentMethod": None,
                        "localPaymentMethod": None,
                        "paymentOnDeliveryMethod": None,
                        "paymentOnDeliveryMethod2": None,
                        "manualPaymentMethod": None,
                        "customPaymentMethod": None,
                        "offsitePaymentMethod": None,
                        "customOnsitePaymentMethod": None,
                        "deferredPaymentMethod": None,
                        "customerCreditCardPaymentMethod": None,
                        "paypalBillingAgreementPaymentMethod": None,
                    },
                    "amount": _money(total, currency),
                    "dueAt": None,
                }
            ],
            "billingAddress": {"streetAddress": _street(address)},
        },
        "buyerIdentity": {
            "customer": {"presentmentCurrency": currency, "countryCode": address["country"]},
            "email": address["email"],
            "emailChanged": True,
            "phoneCountryCode": address["country"],
            "phone": address.get("phone") or "",
            "marketingConsent": [],
            "shopPayOptInPhone": {"countryCode": address["country"]},
        },
        "tip": {"tipLines": []},
        "taxes": {
            "proposedAllocations": None,
            "proposedTotalAmount": _money(tax, currency),
            "proposedTotalIncludedAmount": None,
            "proposedMixedStateTotalAmount": None,
            "proposedExemptions": [],
        },
        "note": {"message": None, "customAttributes": []},
        "localizationExtension": {"fields": []},
        "nonNegotiableTerms": None,
        "scriptFingerprint": {
            "signature": None,
            "signatureUuid": None,
            "lineItemScriptChanges": [],
            "paymentScriptChanges": [],
            "shippingScriptChanges": [],
        },
        "optionalDuties": {"buyerRefusesDuties": False},
    }
