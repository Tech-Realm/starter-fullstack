"""AUTH STUB. Good enough to build on, not a finished auth system.

- Passwords: PBKDF2-HMAC-SHA256 with a per-user random salt (stdlib hashlib).
- Sessions: a signed cookie "<user_id>.<expiry>.<hmac>" keyed by SESSION_SECRET (stdlib hmac).
Before real users: add rate limiting, email verification, password reset and CSRF protection,
or swap this file for a hosted auth provider.
"""
import hashlib
import hmac
import logging
import os
import secrets
import time

log = logging.getLogger("auth")

SESSION_COOKIE = "session"
SESSION_TTL = 7 * 24 * 3600
ITERATIONS = 200_000

_secret = os.environ.get("SESSION_SECRET") or ""
if not _secret:
    _secret = secrets.token_hex(32)
    log.warning("SESSION_SECRET is empty: using a random per-process secret (sessions end when the server restarts).")
SECRET = _secret.encode()


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    return salt, digest.hex()


def verify_password(password: str, salt: str, expected: str) -> bool:
    return hmac.compare_digest(hash_password(password, salt)[1], expected)


def _sign(payload: str) -> str:
    return hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()


def make_session(user_id: int) -> str:
    payload = f"{user_id}.{int(time.time()) + SESSION_TTL}"
    return f"{payload}.{_sign(payload)}"


def read_session(token: str | None) -> int | None:
    if not token or token.count(".") != 2:
        return None
    uid, exp, sig = token.split(".")
    if not hmac.compare_digest(_sign(f"{uid}.{exp}"), sig):
        return None
    if not exp.isdigit() or int(exp) < time.time():
        return None
    return int(uid) if uid.isdigit() else None
