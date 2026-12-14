from __future__ import annotations

import hashlib
import hmac
import secrets
import time
import uuid
from typing import Any

import jwt

from app.core.config import settings

# Safe 32-char Crockford-like alphabet excluding 0, O, 1, I, L to prevent misreading
SAFE_CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=16384, r=8, p=1)
    return f"scrypt${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        alg, salt, digest_hex = stored_hash.split("$", 2)
        if alg != "scrypt":
            return False
        dk = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=16384, r=8, p=1)
        return hmac.compare_digest(dk.hex(), digest_hex)
    except Exception:
        return False


def hash_device_id(raw_did: str) -> str:
    return hashlib.sha256(f"{settings.app_secret}:did:{raw_did}".encode("utf-8")).hexdigest()[:32]


def hash_magic_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sign_device_id(did: str | None = None) -> str:
    raw_did = did or uuid.uuid4().hex[:16]
    ts = str(int(time.time()))
    payload = f"{raw_did}.{ts}"
    sig = hmac.new(
        settings.app_secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:20]
    return f"{payload}.{sig}"


def verify_device_id(token: str | None) -> str | None:
    if not token:
        return None
    parts = token.split(".")
    if len(parts) != 3:
        return None
    raw_did, ts, sig = parts
    payload = f"{raw_did}.{ts}"
    expected = hmac.new(
        settings.app_secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:20]
    if hmac.compare_digest(sig, expected):
        return raw_did
    return None


def issue_session_token(
    *,
    session_id: str,
    short_code: str,
    tenant_id: str,
    product_id: str,
    guide_id: str,
    did_hash: str,
    compliance_profile: str,
) -> str:
    now = int(time.time())
    payload = {
        "typ": "buyer",
        "sid": session_id,
        "sc": short_code,
        "tid": tenant_id,
        "pid": product_id,
        "gid": guide_id,
        "did": did_hash,
        "cp": compliance_profile,
        "iat": now,
        "exp": now + settings.session_ttl_seconds,
    }
    return jwt.encode(payload, settings.app_secret, algorithm="HS256")


def issue_merchant_token(*, tenant_id: str, account: str, name: str) -> str:
    now = int(time.time())
    payload = {
        "typ": "merchant",
        "tid": tenant_id,
        "acc": account,
        "name": name,
        "iat": now,
        "exp": now + settings.merchant_ttl_seconds,
    }
    return jwt.encode(payload, settings.app_secret, algorithm="HS256")


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.app_secret, algorithms=["HS256"])


def generate_short_voucher_code(existing_codes: set[str] | None = None) -> str:
    existing = existing_codes or set()
    for _ in range(80):
        code = "".join(secrets.choice(SAFE_CODE_ALPHABET) for _ in range(4))
        if code not in existing:
            return code
    return uuid.uuid4().hex[:4].upper()


def sign_voucher_hmac(voucher_no: str, product_id: str, guide_id: str, spare_sku: str | None) -> str:
    msg = f"{voucher_no}|{product_id}|{guide_id}|{spare_sku or ''}"
    return hmac.new(
        settings.app_secret.encode("utf-8"),
        msg.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:32]
