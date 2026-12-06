import time

import db
from conftest import signup


def err(r, status, code):
    assert r.status_code == status, r.text
    assert r.json()["error"]["code"] == code
    assert r.json()["error"]["message"]


def test_health_and_error_shape(client):
    assert client.get("/api/health").json() == {"ok": True}
    err(client.get("/api/nope"), 404, "not_found")
    err(client.get("/api/tasks"), 401, "unauthorized")
    err(client.post("/api/auth/login", json={"email": 1}), 422, "invalid_input")
    assert client.get("/api/health").headers["x-content-type-options"] == "nosniff"


def test_full_account_and_task_flow(client):
    # sign up (validation first)
    err(client.post("/api/auth/signup", json={"email": "nope", "password": "longenough"}), 422, "invalid_email")
    err(client.post("/api/auth/signup", json={"email": "a@b.co", "password": "short"}), 422, "weak_password")
    auth = signup(client)
    err(client.post("/api/auth/signup", json={"email": "ADA@example.com", "password": "correct horse"}), 409, "email_taken")
    assert client.get("/api/auth/me", headers=auth).json()["user"]["email"] == "ada@example.com"

    # the password is hashed with scrypt, and only a hash of the session token is stored
    with db.connect() as conn:
        assert conn.execute("SELECT pw_hash FROM users").fetchone()[0].startswith("scrypt$")
        assert auth["Authorization"][7:] not in conn.execute("SELECT token_hash FROM sessions").fetchone()[0]

    # create, edit, complete, filter, delete
    a = client.post("/api/tasks", json={"title": "  Write tests ", "details": "all of them"}, headers=auth).json()
    b = client.post("/api/tasks", json={"title": "Ship"}, headers=auth).json()
    assert a["title"] == "Write tests" and a["done"] is False
    err(client.post("/api/tasks", json={"title": "  "}, headers=auth), 422, "invalid_input")
    assert client.patch(f"/api/tasks/{a['id']}", json={"title": "Write more tests"}, headers=auth).json()["title"] == "Write more tests"
    assert client.patch(f"/api/tasks/{a['id']}", json={"done": True}, headers=auth).json()["done"] is True
    listing = client.get("/api/tasks?status=open", headers=auth).json()
    assert [t["id"] for t in listing["items"]] == [b["id"]]
    assert listing["counts"] == {"all": 2, "open": 1, "done": 1}
    assert [t["id"] for t in client.get("/api/tasks?status=done", headers=auth).json()["items"]] == [a["id"]]
    assert client.delete(f"/api/tasks/{a['id']}", headers=auth).json() == {"ok": True}
    err(client.delete(f"/api/tasks/{a['id']}", headers=auth), 404, "not_found")

    # log out kills the token; log in again gets a new one
    assert client.post("/api/auth/logout", headers=auth).json() == {"ok": True}
    err(client.get("/api/auth/me", headers=auth), 401, "unauthorized")
    err(client.post("/api/auth/login", json={"email": "ada@example.com", "password": "wrong password"}), 401, "bad_credentials")
    err(client.post("/api/auth/login", json={"email": "who@example.com", "password": "correct horse"}), 401, "bad_credentials")
    r = client.post("/api/auth/login", json={"email": "Ada@Example.com", "password": "correct horse"})
    auth = {"Authorization": f"Bearer {r.json()['token']}"}
    assert [t["title"] for t in client.get("/api/tasks", headers=auth).json()["items"]] == ["Ship"]

    # forgot + reset (outside demo mode no link is returned: it goes to send_reset_email)
    assert client.post("/api/auth/forgot", json={"email": "ada@example.com"}).json() == {"ok": True}
    with db.connect() as conn:  # grab a token the way an email link would carry it
        token, hashed = __import__("auth").new_token()
        conn.execute("INSERT INTO reset_tokens SELECT ?, id, ? FROM users", (hashed, time.time() + 60))
    err(client.post("/api/auth/reset", json={"token": "bogus", "password": "new password 1"}), 400, "bad_token")
    err(client.post("/api/auth/reset", json={"token": token, "password": "short"}), 422, "weak_password")
    assert client.post("/api/auth/reset", json={"token": token, "password": "new password 1"}).json() == {"ok": True}
    err(client.post("/api/auth/reset", json={"token": token, "password": "new password 2"}), 400, "bad_token")  # single use
    err(client.get("/api/auth/me", headers=auth), 401, "unauthorized")  # old sessions are gone
    r = client.post("/api/auth/login", json={"email": "ada@example.com", "password": "new password 1"})
    assert r.status_code == 200
    auth = {"Authorization": f"Bearer {r.json()['token']}"}

    # delete account needs the password, and removes everything
    err(client.request("DELETE", "/api/auth/account", json={"password": "nope nope"}, headers=auth), 403, "bad_password")
    assert client.request("DELETE", "/api/auth/account", json={"password": "new password 1"}, headers=auth).json() == {"ok": True}
    err(client.get("/api/auth/me", headers=auth), 401, "unauthorized")
    with db.connect() as conn:
        assert [conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("users", "tasks", "sessions")] == [0, 0, 0]


def test_users_cannot_touch_each_others_tasks(client):
    ada, bob = signup(client, "ada@example.com"), signup(client, "bob@example.com")
    task = client.post("/api/tasks", json={"title": "Ada's secret"}, headers=ada).json()
    assert client.get("/api/tasks", headers=bob).json()["items"] == []
    err(client.patch(f"/api/tasks/{task['id']}", json={"title": "mine now"}, headers=bob), 404, "not_found")
    err(client.delete(f"/api/tasks/{task['id']}", headers=bob), 404, "not_found")
    assert client.get("/api/tasks", headers=ada).json()["items"][0]["title"] == "Ada's secret"


def test_pagination(client):
    auth = signup(client)
    for i in range(25):
        client.post("/api/tasks", json={"title": f"t{i}"}, headers=auth)
    first = client.get("/api/tasks", headers=auth).json()
    assert len(first["items"]) == 20 and first["has_more"] and first["items"][0]["title"] == "t24"
    rest = client.get("/api/tasks?offset=20", headers=auth).json()
    assert len(rest["items"]) == 5 and not rest["has_more"]


def test_login_throttle_and_cors(make_client):
    client = make_client(ALLOWED_ORIGINS="https://app.example")
    for _ in range(10):
        client.post("/api/auth/login", json={"email": "x@example.com", "password": "whatever1"})
    r = client.post("/api/auth/login", json={"email": "x@example.com", "password": "whatever1"},
                    headers={"Origin": "https://app.example"})
    err(r, 429, "rate_limited")
    assert r.headers["retry-after"] and r.headers["access-control-allow-origin"] == "https://app.example"
    r = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers


def test_admin_normal_mode(make_client):
    client = make_client(ADMIN_EMAIL="boss@example.com")
    boss, other = signup(client, "boss@example.com"), signup(client, "x@example.com")
    err(client.get("/api/admin/stats", headers=other), 403, "forbidden")
    stats = client.get("/api/admin/stats", headers=boss).json()
    assert stats["users"] == 2 and not stats["read_only"] and stats["recent"][0]["email"] == "x@example.com"
    uid = stats["recent"][0]["id"]
    assert client.delete(f"/api/admin/users/{uid}", headers=boss).json() == {"ok": True}


def test_serves_built_frontend(make_client, tmp_path):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.html").write_text("<h1>app</h1>")
    (tmp_path / "secret.txt").write_text("no")
    client = make_client(DIST_DIR=str(tmp_path / "dist"))
    assert "<h1>app</h1>" in client.get("/").text
    assert "<h1>app</h1>" in client.get("/some/route").text
    assert client.get("/..%2fsecret.txt").text != "no"
    err(client.get("/api/missing"), 404, "not_found")
