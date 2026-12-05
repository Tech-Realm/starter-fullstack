"""Smoke test of the main flow against a real server: sign up, notes CRUD, sign out, sign in.
Run: .venv/bin/python -m unittest discover -s backend/tests -t ."""
import http.cookiejar
import json
import os
import socket
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

os.environ["SQLITE_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")

import uvicorn  # noqa: E402

from backend.main import app  # noqa: E402


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class FlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=cls.port, log_level="warning"))
        threading.Thread(target=cls.server.run, daemon=True).start()
        while not cls.server.started:
            time.sleep(0.05)

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True

    def setUp(self):
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method, path, body=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api{path}", method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
        try:
            with self.opener.open(req) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_flow(self):
        self.assertEqual(self.call("GET", "/health"), (200, {"ok": True}))
        self.assertEqual(self.call("GET", "/notes")[0], 401)
        self.assertEqual(self.call("POST", "/signup", {"email": "demo@example.com", "password": "demo-pass-123"})[0], 200)
        st, n = self.call("POST", "/notes", {"title": "First note"})
        self.assertEqual(st, 201)
        self.assertTrue(self.call("PATCH", f"/notes/{n['id']}", {"done": True})[1]["done"])
        self.assertEqual(len(self.call("GET", "/notes")[1]), 1)
        self.assertEqual(self.call("DELETE", f"/notes/{n['id']}")[0], 200)
        self.call("POST", "/logout")
        self.setUp()  # fresh cookie jar
        self.assertEqual(self.call("POST", "/login", {"email": "demo@example.com", "password": "wrong-pass"})[0], 401)
        self.assertEqual(self.call("POST", "/login", {"email": "demo@example.com", "password": "demo-pass-123"})[0], 200)
        self.assertEqual(self.call("GET", "/me")[1]["email"], "demo@example.com")


if __name__ == "__main__":
    unittest.main()
