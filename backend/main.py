"""Starter Fullstack API: accounts, a per-user task list, a demo mode, and the built UI.

Request lifecycle, in the order the code runs:
  browser -> middleware (limits, headers) -> route -> Depends(current_user) -> SQL -> JSON
Routes live in this one file on purpose: it is short enough to read top to bottom.
"""
import os
import re
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from auth import (ApiError, bearer, client_ip, current_user, hash_password, hash_token, is_admin,
                  new_token, rate_limit, start_session, verify_password, RESET_TTL)
from db import connect, demo_maintenance, demo_mode, init_db, next_reset

DEMO_BANNER = "Demo: data resets every 24 hours. Do not enter real personal data."
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s.]{2,}$")
MAX_BODY = 64 * 1024  # bytes; bigger JSON bodies are refused with a 413
LIMITS = {"email": 254, "password": 200, "title": 200, "details": 2000}
MAX_DEMO_USERS = 2000
PAGE = 20


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Starter Fullstack", lifespan=lifespan, docs_url="/api/docs", redoc_url=None,
              openapi_url="/api/openapi.json")

# ---- errors: always {"error": {"code", "message"}} -----------------------------------

def error_response(status: int, code: str, message: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status, headers)


@app.exception_handler(ApiError)
async def _api_error(_, e: ApiError):
    return error_response(e.status, e.code, e.message, e.headers)


@app.exception_handler(StarletteHTTPException)
async def _http_error(_, e: StarletteHTTPException):
    return error_response(e.status_code, "not_found" if e.status_code == 404 else "http_error", str(e.detail))


@app.exception_handler(RequestValidationError)
async def _invalid(_, e: RequestValidationError):
    return error_response(422, "invalid_input", "Some fields are missing or have the wrong type.")


@app.exception_handler(Exception)
async def _crash(_, e: Exception):
    return error_response(500, "server_error", "Something went wrong on our side.")


# ---- middleware: demo upkeep, body size, general rate limit, security headers -------------

@app.middleware("http")
async def guard(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.method != "OPTIONS":
        try:
            if int(request.headers.get("content-length") or 0) > MAX_BODY:
                raise ApiError(413, "too_large", "That request is too large.")
            if demo_mode():
                demo_maintenance()  # wipes everything if the 24 h are up
                rate_limit("api", client_ip(request), 120, 60, "requests")
        except ApiError as e:
            return error_response(e.status, e.code, e.message, e.headers)
    resp = await call_next(request)
    resp.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                         "Referrer-Policy": "strict-origin-when-cross-origin",
                         "Permissions-Policy": "camera=(), microphone=(), geolocation=()"})
    if request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


# CORS goes last so it is the OUTERMOST layer: even a 429 from `guard` carries the CORS headers,
# otherwise the browser would hide our clean JSON error behind a generic network failure.
# The frontend is on another origin in production. ALLOWED_ORIGINS is a comma list;
# unset means "*" (fine locally: auth uses a header, not cookies, so no credentials are shared).
_origins = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=_origins, allow_methods=["*"],
                   allow_headers=["Authorization", "Content-Type"], expose_headers=["Retry-After"])


# ---- small helpers ---------------------------------------------------------------

def check_len(field: str, value: str) -> str:
    """Length caps are enforced by hand so the answer is a clean 413, not a generic 422."""
    if len(value) > LIMITS[field]:
        raise ApiError(413, "too_long", f"{field.capitalize()} is too long (max {LIMITS[field]} characters).")
    return value


def clean_email(email: str) -> str:
    email = check_len("email", email.strip().lower())
    if not EMAIL_RE.match(email):
        raise ApiError(422, "invalid_email", "Enter a valid email address.")
    return email


def clean_password(password: str) -> str:
    check_len("password", password)
    if len(password) < 8:
        raise ApiError(422, "weak_password", "Use at least 8 characters for the password.")
    return password


def public_user(user: dict) -> dict:
    return {"id": user["id"], "email": user["email"]}


def mask(email: str) -> str:
    name, _, host = email.partition("@")
    return f"{name[:1]}***@{host[:1]}***"


# ---- meta ------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/demo")
def demo():
    """The UI reads this to show the banner and the next reset time."""
    if not demo_mode():
        return {"demo": False}
    return {"demo": True, "message": DEMO_BANNER, "next_reset": next_reset()}


# ---- accounts --------------------------------------------------------------------

class Credentials(BaseModel):
    email: str
    password: str


@app.post("/api/auth/signup", status_code=201)
def signup(body: Credentials, request: Request):
    email, password = clean_email(body.email), clean_password(body.password)
    with connect() as db:
        if demo_mode():
            rate_limit("signup", client_ip(request), 5, 24 * 3600, "sign-ups from this network")
            if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] >= MAX_DEMO_USERS:
                raise ApiError(429, "demo_full", "The demo is full right now. It resets every 24 hours.")
        if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            raise ApiError(409, "email_taken", "That email already has an account. Try logging in.")
        user_id = db.execute("INSERT INTO users (email, pw_hash, created_at) VALUES (?, ?, ?)",
                             (email, hash_password(password), time.time())).lastrowid
        if demo_mode():  # a few sample rows so the board is not empty on the first visit
            for title, details in [("Read the README tour", "It follows one click down to SQLite and back."),
                                   ("Add a task of your own", ""), ("Tick this one off", "")]:
                db.execute("INSERT INTO tasks (user_id, title, details, created_at) VALUES (?, ?, ?, ?)",
                           (user_id, title, details, time.time()))
        token = start_session(db, user_id)
    return {"token": token, "user": {"id": user_id, "email": email}}


@app.post("/api/auth/login")
def login(body: Credentials, request: Request):
    rate_limit("login", client_ip(request), 10, 600, "login attempts")
    email = body.email.strip().lower()[: LIMITS["email"]]
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        ok = verify_password(body.password[: LIMITS["password"]], row["pw_hash"] if row else None)
        if not (row and ok):  # same answer for "no such user" and "wrong password"
            raise ApiError(401, "bad_credentials", "Wrong email or password.")
        return {"token": start_session(db, row["id"]), "user": public_user(dict(row))}


@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return {"user": public_user(user)}


@app.post("/api/auth/logout")
def logout(request: Request, user: dict = Depends(current_user)):
    with connect() as db:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (hash_token(bearer(request)),))
    return {"ok": True}


class Forgot(BaseModel):
    email: str


@app.post("/api/auth/forgot")
def forgot(body: Forgot, request: Request):
    """Always answers the same way, so it cannot be used to find out who has an account.
    Demo mode returns the reset link in the response (no email is sent anywhere).
    Otherwise the link goes through send_reset_email(), which you wire to your mail provider."""
    rate_limit("forgot", client_ip(request), 5, 3600, "reset requests")
    email = body.email.strip().lower()[: LIMITS["email"]]
    out = {"ok": True}
    with connect() as db:
        row = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if row:
            token, hashed = new_token()
            db.execute("DELETE FROM reset_tokens WHERE user_id = ?", (row["id"],))
            db.execute("INSERT INTO reset_tokens VALUES (?, ?, ?)", (hashed, row["id"], time.time() + RESET_TTL))
            if demo_mode():
                out["reset_token"] = token
            else:
                send_reset_email(email, token)
    return out


def send_reset_email(email: str, token: str) -> None:
    """Placeholder: connect SMTP or an email API here. For now it prints to the server log
    so the flow works locally (look for 'RESET LINK' in the terminal running ./dev.sh)."""
    print(f"RESET LINK for {email}: <your frontend>/#/reset/{token}", flush=True)


class Reset(BaseModel):
    token: str
    password: str


@app.post("/api/auth/reset")
def reset(body: Reset):
    password = clean_password(body.password)
    with connect() as db:
        row = db.execute("SELECT user_id FROM reset_tokens WHERE token_hash = ? AND expires_at > ?",
                         (hash_token(body.token), time.time())).fetchone()
        if not row:
            raise ApiError(400, "bad_token", "This reset link is invalid or has expired.")
        db.execute("UPDATE users SET pw_hash = ? WHERE id = ?", (hash_password(password), row["user_id"]))
        db.execute("DELETE FROM reset_tokens WHERE user_id = ?", (row["user_id"],))
        db.execute("DELETE FROM sessions WHERE user_id = ?", (row["user_id"],))  # sign out everywhere
    return {"ok": True}


class DeleteAccount(BaseModel):
    password: str


@app.delete("/api/auth/account")
def delete_account(body: DeleteAccount, user: dict = Depends(current_user)):
    with connect() as db:
        stored = db.execute("SELECT pw_hash FROM users WHERE id = ?", (user["id"],)).fetchone()["pw_hash"]
        if not verify_password(body.password[: LIMITS["password"]], stored):
            raise ApiError(403, "bad_password", "That password is not right.")
        db.execute("DELETE FROM users WHERE id = ?", (user["id"],))  # cascades to sessions, tasks, tokens
    return {"ok": True}


# ---- tasks: the example feature ------------------------------------------------------
# Every query below has `user_id = ?` with the id from current_user. That one habit is
# what keeps accounts apart.

class NewTask(BaseModel):
    title: str
    details: str = ""


class TaskPatch(BaseModel):
    title: str | None = None
    details: str | None = None
    done: bool | None = None


def task_json(row) -> dict:
    return {"id": row["id"], "title": row["title"], "details": row["details"], "done": bool(row["done"]),
            "created_at": row["created_at"]}


def counts(db, user_id: int) -> dict:
    total, done = db.execute("SELECT COUNT(*), COALESCE(SUM(done), 0) FROM tasks WHERE user_id = ?",
                             (user_id,)).fetchone()
    return {"all": total, "open": total - done, "done": done}


@app.get("/api/tasks")
def list_tasks(status: Literal["all", "open", "done"] = "all", offset: int = 0, limit: int = PAGE,
               user: dict = Depends(current_user)):
    limit, offset = max(1, min(limit, 50)), max(0, offset)
    where = {"all": "", "open": " AND done = 0", "done": " AND done = 1"}[status]
    with connect() as db:
        rows = db.execute(f"SELECT * FROM tasks WHERE user_id = ?{where} ORDER BY id DESC LIMIT ? OFFSET ?",
                          (user["id"], limit + 1, offset)).fetchall()  # one extra row = "is there more?"
        return {"items": [task_json(r) for r in rows[:limit]], "has_more": len(rows) > limit,
                "counts": counts(db, user["id"])}


@app.post("/api/tasks", status_code=201)
def create_task(body: NewTask, user: dict = Depends(current_user)):
    title = check_len("title", body.title.strip())
    details = check_len("details", body.details.strip())
    if not title:
        raise ApiError(422, "invalid_input", "Give the task a title.")
    cap = 100 if demo_mode() else 5000
    with connect() as db:
        if counts(db, user["id"])["all"] >= cap:
            raise ApiError(429, "task_limit", f"You reached the limit of {cap} tasks. Delete some to add more.")
        task_id = db.execute("INSERT INTO tasks (user_id, title, details, created_at) VALUES (?, ?, ?, ?)",
                             (user["id"], title, details, time.time())).lastrowid
        return task_json(db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone())


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: int, body: TaskPatch, user: dict = Depends(current_user)):
    changes = {}
    if body.title is not None:
        changes["title"] = check_len("title", body.title.strip())
        if not changes["title"]:
            raise ApiError(422, "invalid_input", "A task needs a title.")
    if body.details is not None:
        changes["details"] = check_len("details", body.details.strip())
    if body.done is not None:
        changes["done"] = int(body.done)
    with connect() as db:
        if changes:
            sets = ", ".join(f"{k} = ?" for k in changes)  # keys come from the code above, never from the client
            db.execute(f"UPDATE tasks SET {sets} WHERE id = ? AND user_id = ?", (*changes.values(), task_id, user["id"]))
        row = db.execute("SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user["id"])).fetchone()
        if not row:  # also what another user's task id looks like: not found, not forbidden
            raise ApiError(404, "not_found", "That task does not exist.")
        return task_json(row)


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, user: dict = Depends(current_user)):
    with connect() as db:
        gone = db.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user["id"])).rowcount
    if not gone:
        raise ApiError(404, "not_found", "That task does not exist.")
    return {"ok": True}


# ---- admin -----------------------------------------------------------------------------
# Demo mode: every signed-in visitor gets a READ-ONLY view with masked emails.
# Normal mode: only ADMIN_EMAIL (or the first account) sees it, with real emails and a delete action.

def stats(db) -> dict:
    day = time.time() - 24 * 3600
    return {"users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "tasks": db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
            "done": db.execute("SELECT COUNT(*) FROM tasks WHERE done = 1").fetchone()[0],
            "signups_24h": db.execute("SELECT COUNT(*) FROM users WHERE created_at > ?", (day,)).fetchone()[0]}


@app.get("/api/admin/stats")
def admin_stats(user: dict = Depends(current_user)):
    if not demo_mode() and not is_admin(user):
        raise ApiError(403, "forbidden", "Only the admin can see this.")
    with connect() as db:
        recent = db.execute("SELECT id, email, created_at FROM users ORDER BY id DESC LIMIT 5").fetchall()
        return {"read_only": demo_mode(), **stats(db),
                "recent": [{"id": r["id"], "email": mask(r["email"]) if demo_mode() else r["email"],
                            "created_at": r["created_at"]} for r in recent]}


@app.delete("/api/admin/users/{user_id}")
def admin_delete_user(user_id: int, user: dict = Depends(current_user)):
    if demo_mode() or not is_admin(user):
        raise ApiError(403, "forbidden", "Not allowed." if not demo_mode() else "The demo admin is read-only.")
    if user_id == user["id"]:
        raise ApiError(400, "invalid_input", "Use 'Delete account' for your own account.")
    with connect() as db:
        if not db.execute("DELETE FROM users WHERE id = ?", (user_id,)).rowcount:
            raise ApiError(404, "not_found", "No such user.")
    return {"ok": True}


# ---- serve the built UI (single-container mode) ---------------------------------------------
# Only active when frontend/dist exists. In production with a separate frontend host it is simply unused.

DIST = Path(os.environ.get("DIST_DIR", Path(__file__).parent.parent / "frontend" / "dist")).resolve()


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    if path.startswith("api/") or not (DIST / "index.html").is_file():
        raise ApiError(404, "not_found", "Not found.")
    target = (DIST / path).resolve()
    if path and target.is_file() and DIST in target.parents:  # never serve outside dist/
        return FileResponse(target)
    return FileResponse(DIST / "index.html")
