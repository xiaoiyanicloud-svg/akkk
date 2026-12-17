from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from typing import Any

import jwt

from app.core.config import settings

# Safe uppercase alphabet strictly excluding 0, O, 1, I, L to prevent misreading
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


def password_hash_fingerprint(password_hash: str) -> str:
    return hashlib.sha256((password_hash or "").encode("utf-8")).hexdigest()[:16]


def issue_merchant_token(
    *,
    user_id: str,
    merchant_id: str,
    username: str,
    role: str,
    password_hash: str = "",
) -> str:
    now = int(time.time())
    payload = {
        "typ": "merchant",
        "sub": user_id,
        "uid": user_id,
        "mid": merchant_id,
        "username": username,
        "role": role,
        "ph": password_hash_fingerprint(password_hash),
        "iat": now,
        "exp": now + settings.merchant_ttl_seconds,
    }
    return jwt.encode(payload, settings.app_secret, algorithm="HS256")


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.app_secret, algorithms=["HS256"])


def generate_short_code(existing_codes: set[str] | None = None) -> str:
    existing = existing_codes or set()
    for _ in range(200):
        code = "".join(secrets.choice(SAFE_CODE_ALPHABET) for _ in range(4))
        if code not in existing:
            return code
    # Deterministic safe fallback strictly within SAFE_CODE_ALPHABET
    while True:
        code = "".join(secrets.choice(SAFE_CODE_ALPHABET) for _ in range(4))
        if code not in existing:
            return code


def sign_claim_hmac(code: str, model_id: str, part_name: str) -> str:
    msg = f"{code}|{model_id}|{part_name}"
    return hmac.new(
        settings.app_secret.encode("utf-8"),
        msg.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:32]
