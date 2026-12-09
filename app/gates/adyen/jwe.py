import base64
import json
import os
import time

from cryptography.hazmat.primitives.asymmetric.padding import MGF1, OAEP
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256

from app.transport.http import CLIENT

HEADER = base64.urlsafe_b64encode(
    b'{"alg":"RSA-OAEP-256","enc":"A256GCM","version":"1"}'
).rstrip(b"=").decode()

KEY_URL = "https://checkoutshopper-live.adyen.com/checkoutshopper/v1/clientKeys/%s"

_cached = {}


def _b64u(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + ".000Z"


def seal(name, value, modulus, exponent):
    payload = json.dumps({name: value, "generationtime": _stamp()}, separators=(",", ":")).encode()
    public = RSAPublicNumbers(exponent, modulus).public_key()
    cek = os.urandom(32)
    iv = os.urandom(12)
    wrapped = public.encrypt(cek, OAEP(mgf=MGF1(SHA256()), algorithm=SHA256(), label=None))
    sealed = AESGCM(cek).encrypt(iv, payload, HEADER.encode())
    return ".".join([HEADER, _b64u(wrapped), _b64u(iv), _b64u(sealed[:-16]), _b64u(sealed[-16:])])


async def public_key(client_key, origin, referer):
    entry = _cached.get(client_key)
    if entry:
        return entry
    resp = await CLIENT.request(
        "GET",
        KEY_URL % client_key,
        headers={"origin": origin, "referer": referer, "accept": "*/*"},
    )
    if resp.status != 200:
        return None
    try:
        raw = json.loads(resp.text).get("publicKey") or ""
        exp_hex, mod_hex = raw.split("|", 1)
        entry = (int(mod_hex, 16), int(exp_hex, 16))
    except Exception:
        return None
    _cached[client_key] = entry
    return entry


FIELDS = (
    ("number", "encryptedCardNumber"),
    ("expiryMonth", "encryptedExpiryMonth"),
    ("expiryYear", "encryptedExpiryYear"),
)


async def encrypt_card(client_key, origin, referer, number, month, year):
    entry = await public_key(client_key, origin, referer)
    if entry is None:
        return None
    modulus, exponent = entry
    values = {"number": number, "expiryMonth": month, "expiryYear": year}
    out = {}
    for source, target in FIELDS:
        out[target] = seal(source, values[source], modulus, exponent)
    return out
