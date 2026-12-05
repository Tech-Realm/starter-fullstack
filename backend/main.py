"""FastAPI app: auth stub + notes CRUD on SQLite. Serves frontend/dist when it is built."""
import os
import re
from pathlib import Path

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import auth, db

app = FastAPI(title="starter-fullstack")
db.init()

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SECURE_COOKIE = os.environ.get("COOKIE_SECURE", "") == "1"


class Credentials(BaseModel):
    email: str
    password: str


class NoteIn(BaseModel):
    title: str


class NotePatch(BaseModel):
    title: str | None = None
    done: bool | None = None


def current_user(session: str | None = Cookie(default=None)) -> dict:
    uid = auth.read_session(session)
    if uid is None:
        raise HTTPException(401, "Sign in first")
    with db.connect() as conn:
        row = conn.execute("SELECT id, email FROM users WHERE id = ?", (uid,)).fetchone()
    if not row:
        raise HTTPException(401, "Sign in first")
    return dict(row)


def _set_session(response: Response, user_id: int):
    response.set_cookie(auth.SESSION_COOKIE, auth.make_session(user_id), max_age=auth.SESSION_TTL,
                        httponly=True, samesite="lax", secure=SECURE_COOKIE)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/signup")
def signup(body: Credentials, response: Response):
    email = body.email.strip().lower()
    if not EMAIL.match(email):
        raise HTTPException(400, "Enter a valid email")
    if len(body.password) < 8:
        raise HTTPException(400, "Use at least 8 characters")
    salt, digest = auth.hash_password(body.password)
    with db.connect() as conn:
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            raise HTTPException(409, "That email already has an account")
        uid = conn.execute("INSERT INTO users (email, salt, password_hash) VALUES (?, ?, ?)",
                           (email, salt, digest)).lastrowid
    _set_session(response, uid)
    return {"id": uid, "email": email}


@app.post("/api/login")
def login(body: Credentials, response: Response):
    email = body.email.strip().lower()
    with db.connect() as conn:
        row = conn.execute("SELECT id, salt, password_hash FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not auth.verify_password(body.password, row["salt"], row["password_hash"]):
        raise HTTPException(401, "Wrong email or password")
    _set_session(response, row["id"])
    return {"id": row["id"], "email": email}


@app.post("/api/logout")
def logout(response: Response):
    response.delete_cookie(auth.SESSION_COOKIE)
    return {"ok": True}


@app.get("/api/me")
def me(user: dict = Depends(current_user)):
    return user


@app.get("/api/notes")
def list_notes(user: dict = Depends(current_user)):
    with db.connect() as conn:
        rows = conn.execute("SELECT id, title, done, created_at FROM notes WHERE user_id = ? ORDER BY id DESC",
                            (user["id"],)).fetchall()
    return [dict(r, done=bool(r["done"])) for r in rows]


@app.post("/api/notes", status_code=201)
def create_note(body: NoteIn, user: dict = Depends(current_user)):
    title = body.title.strip()
    if not title:
        raise HTTPException(400, "Write something first")
    with db.connect() as conn:
        nid = conn.execute("INSERT INTO notes (user_id, title) VALUES (?, ?)", (user["id"], title[:500])).lastrowid
        row = conn.execute("SELECT id, title, done, created_at FROM notes WHERE id = ?", (nid,)).fetchone()
    return dict(row, done=bool(row["done"]))


@app.patch("/api/notes/{note_id}")
def update_note(note_id: int, body: NotePatch, user: dict = Depends(current_user)):
    with db.connect() as conn:
        row = conn.execute("SELECT id FROM notes WHERE id = ? AND user_id = ?", (note_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(404, "Not found")
        if body.title is not None and body.title.strip():
            conn.execute("UPDATE notes SET title = ? WHERE id = ?", (body.title.strip()[:500], note_id))
        if body.done is not None:
            conn.execute("UPDATE notes SET done = ? WHERE id = ?", (int(body.done), note_id))
        row = conn.execute("SELECT id, title, done, created_at FROM notes WHERE id = ?", (note_id,)).fetchone()
    return dict(row, done=bool(row["done"]))


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int, user: dict = Depends(current_user)):
    with db.connect() as conn:
        n = conn.execute("DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user["id"])).rowcount
    if not n:
        raise HTTPException(404, "Not found")
    return {"ok": True}


# Production: serve the built frontend (frontend/dist) from the same port.
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")
    app.mount("/fonts", StaticFiles(directory=DIST / "fonts"), name="fonts")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        f = DIST / path
        if path and f.is_file() and DIST in f.resolve().parents:
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
