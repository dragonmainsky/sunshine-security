import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tests.helpers import ROOT, run

CTF = ROOT / "scripts" / "ctf.py"


class Handler(BaseHTTPRequestHandler):
    records = []

    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.records.append(("GET", self.path,
                             self.headers.get("Authorization")))
        if self.path == "/api/v1/challenges":
            self._send(200, {"success": True, "data": [
                {"id": 1, "name": "demo", "category": "web", "value": 100}]})
        elif self.path == "/api/v1/challenges/1":
            self._send(200, {"success": True, "data": {
                "id": 1, "name": "demo",
                "files": [{"id": 1, "name": "a.txt",
                           "url": "/api/v1/files/1"}]}})
        elif self.path == "/api/v1/challenges/2":
            self._send(200, {"success": True, "data": {
                "id": 2, "name": "cross",
                "files": [{"id": 2, "name": "b.txt",
                           "url": self.server.cross_url + "/steal"}]}})
        elif self.path == "/api/v1/files/1":
            self._send(200, b"demo-file", "application/octet-stream")
        else:
            self._send(404, {"success": False})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        try:
            parsed = json.loads(body.decode())
        except Exception:
            parsed = None
        self.records.append(("POST", self.path,
                             self.headers.get("Authorization"), parsed))
        if self.path == "/api/v1/challenges/attempt":
            self._send(200, {"success": True, "data": {"status": "correct"}})
        else:
            self._send(404, {"success": False})


class CrossHandler(BaseHTTPRequestHandler):
    records = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.records.append(("GET", self.path,
                             self.headers.get("Authorization")))
        body = b"cross"
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class CtfdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.cross = ThreadingHTTPServer(("127.0.0.1", 0), CrossHandler)
        cls.server.cross_url = "http://127.0.0.1:%d" % cls.cross.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.cross_thread = threading.Thread(target=cls.cross.serve_forever, daemon=True)
        cls.thread.start()
        cls.cross_thread.start()
        cls.url = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.cross.shutdown()
        cls.server.server_close()
        cls.cross.server_close()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        self.env = {**os.environ, "SUNSHINE_SECURITY_HOME": str(self.home)}
        Handler.records = []
        CrossHandler.records = []

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *args):
        return run(CTF, *args, env=self.env)

    def configure(self):
        return self.cli("ctfd", "configure", "--url", self.url,
                        "--token", "secret-token-123")

    def test_configure_writes_private_config(self):
        r = self.configure()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("secret-token-123", r.stdout + r.stderr)
        cfg = json.loads((self.home / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["token"], "secret-token-123")
        self.assertEqual(cfg["url"], self.url)

    def test_list_uses_token_header(self):
        self.configure()
        r = self.cli("ctfd", "list", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["challenges"][0]["name"], "demo")
        self.assertTrue(any(rec[2] == "Token secret-token-123"
                            for rec in Handler.records if rec[0] == "GET"))

    def test_download_saves_file(self):
        self.configure()
        dest = self.base / "files"
        r = self.cli("ctfd", "download", "--id", "1", "--dest", str(dest))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((dest / "a.txt").read_bytes(), b"demo-file")
        self.assertTrue(any(rec[2] == "Token secret-token-123"
                            for rec in Handler.records
                            if rec[1] == "/api/v1/files/1"))

    def test_cross_origin_download_does_not_send_token(self):
        self.configure()
        dest = self.base / "cross-files"
        r = self.cli("ctfd", "download", "--id", "2", "--dest", str(dest))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((dest / "b.txt").read_bytes(), b"cross")
        self.assertTrue(any(rec[0] == "GET" for rec in CrossHandler.records))
        self.assertTrue(all(rec[2] is None for rec in CrossHandler.records))

    def test_submit_requires_confirmation(self):
        self.configure()
        r = self.cli("ctfd", "submit", "--id", "1", "--flag", "flag{secret}")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("flag{secret}", r.stdout + r.stderr)
        self.assertFalse(any(rec[0] == "POST" for rec in Handler.records))

    def test_submit_with_yes_and_no_secret_echo(self):
        self.configure()
        r = self.cli("ctfd", "submit", "--id", "1", "--flag", "flag{secret}",
                     "--yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("flag{secret}", r.stdout + r.stderr)
        self.assertNotIn("secret-token-123", r.stdout + r.stderr)
        posts = [rec for rec in Handler.records if rec[0] == "POST"]
        self.assertEqual(posts[0][3], {"challenge_id": 1,
                                       "submission": "flag{secret}"})

    def test_missing_config_returns_clean_error(self):
        r = self.cli("ctfd", "status")
        self.assertEqual(r.returncode, 2)
        self.assertIn("not configured", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
