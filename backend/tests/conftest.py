"""Each test gets a fresh app and a throwaway database folder."""
import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/ is not a package


@pytest.fixture
def make_client(tmp_path, monkeypatch):
    """make_client(DEMO_MODE="1", ...) -> a TestClient on a new empty database."""
    import auth
    monkeypatch.setattr(auth, "SCRYPT", (2**4, 8, 1))  # cheap hashing keeps the suite fast
    clients = []

    def make(**env):
        monkeypatch.setenv("DATA_DIR", str(tmp_path))
        monkeypatch.setenv("DIST_DIR", str(tmp_path / "no-dist"))
        for key in ("DEMO_MODE", "ALLOWED_ORIGINS", "ADMIN_EMAIL", "TRUST_PROXY"):
            monkeypatch.delenv(key, raising=False)
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        import main
        client = TestClient(importlib.reload(main).app)  # reload: CORS and DIST read env at import
        client.__enter__()  # runs the startup hook (creates tables)
        clients.append(client)
        return client

    yield make
    for c in clients:
        c.__exit__(None, None, None)


@pytest.fixture
def client(make_client):
    return make_client()


def signup(client, email="ada@example.com", password="correct horse", headers=None):
    r = client.post("/api/auth/signup", json={"email": email, "password": password}, headers=headers or {})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}
