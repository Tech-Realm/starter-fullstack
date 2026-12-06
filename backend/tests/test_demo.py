import time

import db
from conftest import signup
from test_api import err


def test_demo_banner_endpoint_and_sample_tasks(make_client):
    client = make_client(DEMO_MODE="1")
    info = client.get("/api/demo").json()
    assert info["demo"] and "resets every 24 hours" in info["message"]
    assert 23 * 3600 < info["next_reset"] - time.time() <= 24 * 3600
    auth = signup(client)
    assert client.get("/api/tasks", headers=auth).json()["counts"]["all"] == 3


def test_not_demo_by_default(client):
    assert client.get("/api/demo").json() == {"demo": False}


def test_forgot_returns_the_link_in_demo_mode(make_client):
    client = make_client(DEMO_MODE="1")
    signup(client)
    token = client.post("/api/auth/forgot", json={"email": "ada@example.com"}).json()["reset_token"]
    assert client.post("/api/auth/reset", json={"token": token, "password": "brand new pw"}).json() == {"ok": True}
    assert "reset_token" not in client.post("/api/auth/forgot", json={"email": "nobody@example.com"}).json()


def test_lazy_wipe_after_24_hours(make_client):
    client = make_client(DEMO_MODE="1")
    auth = signup(client)
    client.post("/api/tasks", json={"title": "temp"}, headers=auth)
    first_reset = client.get("/api/demo").json()["next_reset"]
    with db.connect() as conn:  # pretend the reset time passed while the app slept
        conn.execute("UPDATE meta SET value = ? WHERE key = 'next_reset'", (str(time.time() - 1),))
    err(client.get("/api/tasks", headers=auth), 401, "unauthorized")  # session was wiped with the data
    with db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0
    assert client.get("/api/demo").json()["next_reset"] > first_reset


def test_signup_cap_per_ip(make_client):
    client = make_client(DEMO_MODE="1")
    for i in range(5):
        signup(client, f"u{i}@example.com")
    r = client.post("/api/auth/signup", json={"email": "u9@example.com", "password": "correct horse"})
    err(r, 429, "rate_limited")
    assert int(r.headers["retry-after"]) > 0
    # a different visitor (trusted proxy header) is not affected
    c2 = make_client(DEMO_MODE="1", TRUST_PROXY="1")
    for i in range(5):
        signup(c2, f"v{i}@example.com", headers={"CF-Connecting-IP": "1.1.1.1"})
    signup(c2, "other@example.com", headers={"CF-Connecting-IP": "2.2.2.2"})


def test_proxy_header_ignored_without_trust(make_client):
    client = make_client(DEMO_MODE="1")
    for i in range(5):
        signup(client, f"u{i}@example.com", headers={"X-Forwarded-For": f"9.9.9.{i}"})
    err(client.post("/api/auth/signup", json={"email": "z@example.com", "password": "correct horse"},
                    headers={"X-Forwarded-For": "8.8.8.8"}), 429, "rate_limited")


def test_general_api_cap(make_client):
    client = make_client(DEMO_MODE="1")
    codes = [client.get("/api/health").status_code for _ in range(125)]
    assert codes[:120] == [200] * 120 and set(codes[120:]) == {429}


def test_global_and_row_and_size_caps(make_client, monkeypatch):
    client = make_client(DEMO_MODE="1", TRUST_PROXY="1")
    import main
    monkeypatch.setattr(main, "MAX_DEMO_USERS", 1)
    signup(client, "a@example.com", headers={"CF-Connecting-IP": "1.0.0.1"})
    err(client.post("/api/auth/signup", json={"email": "b@example.com", "password": "correct horse"},
                    headers={"CF-Connecting-IP": "1.0.0.2"}), 429, "demo_full")
    monkeypatch.setattr(main, "MAX_DEMO_USERS", 2000)

    auth = signup(client, "c@example.com", headers={"CF-Connecting-IP": "1.0.0.3"})
    err(client.post("/api/tasks", json={"title": "x" * 201}, headers=auth), 413, "too_long")
    err(client.post("/api/tasks", json={"title": "ok", "details": "y" * 2001}, headers=auth), 413, "too_long")
    err(client.post("/api/tasks", content=b"{" + b" " * 70000 + b"}", headers={**auth, "Content-Type": "application/json"}), 413, "too_large")
    for _ in range(97):  # 3 sample tasks + 97 = the 100-row cap
        assert client.post("/api/tasks", json={"title": "row"}, headers=auth).status_code == 201
    err(client.post("/api/tasks", json={"title": "one more"}, headers=auth), 429, "task_limit")


def test_demo_admin_is_read_only_and_masked(make_client):
    client = make_client(DEMO_MODE="1")
    auth = signup(client, "visible@example.com")
    stats = client.get("/api/admin/stats", headers=auth).json()
    assert stats["read_only"] and stats["users"] == 1
    assert stats["recent"][0]["email"] == "v***@e***" and "visible" not in str(stats)
    err(client.delete("/api/admin/users/1", headers=auth), 403, "forbidden")
