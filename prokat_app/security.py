"""Password hashing and token helpers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets


ITERATIONS = 120_000
TOKEN_BYTES = 32


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt_b64, digest_b64 = password_hash.split("$", 3)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    salt = base64.b64decode(salt_b64)
    expected = base64.b64decode(digest_b64)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
    return hmac.compare_digest(actual, expected)


def make_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def _b64(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")

