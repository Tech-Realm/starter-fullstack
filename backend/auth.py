"""Passwords, session tokens, rate limits and the error type. Read this file before you trust the app.

How auth works:
  1. Passwords are hashed with scrypt (stdlib) and a random per-user salt. We store the
     parameters in the string, so they can be raised later without breaking old hashes.
  2. Login creates a random 32-byte token. The browser gets the token; the database only
     gets its SHA-256, so a leaked database cannot be replayed as sessions.
  3. The browser sends `Authorization: Bearer <token>` on every call (kept in localStorage,
     because the API and the frontend live on different sites in production, so cookies
     would be third-party cookies).
  4. `current_user` turns that header into a user row. Every private route depends on it,
     and every query filters on `user_id`, so one user can never read another's rows.
  5. Logout deletes the session row; a password reset or account delete removes them all.
"""
import hashlib
import hmac
import os
import secrets
import time

from fastapi import Request

from db import connect

SESSION_TTL = 30 * 24 * 3600
RESET_TTL = 3600
SCRYPT = (2**14, 8, 1)  # n, r, p: ~16 MB and ~50 ms, fine for a 256 MB container


class ApiError(Exception):
    """Raised anywhere; main.py turns it into {"error": {"code", "message"}}."""

    def __init__(self, status: int, code: str, message: str, headers: dict | None = None):
        self.status, self.code, self.message, self.headers = status, code, message, headers or {}


# ---- passwords ---------------------------------------------------------------

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    n, r, p = SCRYPT
    digest = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p)
    return f"scrypt${n}${r}${p}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    # When the user does not exist we still burn the same time, so response time does
    # not reveal which emails have accounts.
    stored = stored or hash_password("not-a-real-password")
    _, n, r, p, salt, digest = stored.split("$")
    got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p))
    return hmac.compare_digest(got, bytes.fromhex(digest))


# ---- tokens ------------------------------------------------------------------

def new_token() -> tuple[str, str]:
    """(token for the browser, hash for the database)"""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db, user_id: int) -> str:
    token, hashed = new_token()
    db.execute("DELETE FROM sessions WHERE expires_at < ?", (time.time(),))  # lazy cleanup
    db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (hashed, user_id, time.time() + SESSION_TTL))
    return token


def bearer(request: Request) -> str | None:
    head = request.headers.get("authorization", "")
    return head[7:] if head.lower().startswith("bearer ") else None


def current_user(request: Request) -> dict:
    """FastAPI dependency: the signed-in user as a dict, or a 401."""
    token = bearer(request)
    if token:
        with connect() as db:
            row = db.execute(
                "SELECT u.id, u.email FROM sessions s JOIN users u ON u.id = s.user_id "
                "WHERE s.token_hash = ? AND s.expires_at > ?",
                (hash_token(token), time.time()),
            ).fetchone()
        if row:
            return dict(row)
    raise ApiError(401, "unauthorized", "Please log in.")


def is_admin(user: dict) -> bool:
    """ADMIN_EMAIL if set, otherwise the first account ever created."""
    admin = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    if admin:
        return user["email"] == admin
    with connect() as db:
        return db.execute("SELECT MIN(id) AS m FROM users").fetchone()["m"] == user["id"]


# ---- who is calling, and how often -------------------------------------------

def client_ip(request: Request) -> str:
    """Behind our platform the real IP is in a header. Trust it only when told to,
    otherwise anyone could pick their own IP and dodge the limits."""
    if os.environ.get("TRUST_PROXY") == "1":
        ip = request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for", "")
        if ip:
            return ip.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(kind: str, ip: str, limit: int, window: int, what: str) -> None:
    """Allow `limit` events per `window` seconds per IP, else raise a 429.
    Events live in SQLite, so the limit survives restarts and works with sleeping apps."""
    now = time.time()
    with connect() as db:
        db.execute("DELETE FROM hits WHERE ts < ?", (now - 24 * 3600,))
        count, oldest = db.execute(
            "SELECT COUNT(*), MIN(ts) FROM hits WHERE kind = ? AND ip = ? AND ts > ?",
            (kind, ip, now - window),
        ).fetchone()
        if count >= limit:
            wait = max(1, int(oldest + window - now))
            raise ApiError(429, "rate_limited", f"Too many {what}. Try again in {fmt_wait(wait)}.",
                           {"Retry-After": str(wait)})
        db.execute("INSERT INTO hits VALUES (?, ?, ?)", (kind, ip, now))


def fmt_wait(seconds: int) -> str:
    if seconds >= 3600:
        return f"{round(seconds / 3600)} h"
    return f"{round(seconds / 60)} min" if seconds >= 90 else f"{seconds} s"

