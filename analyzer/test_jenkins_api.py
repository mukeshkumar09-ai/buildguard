"""Tests the Jenkins client against a small fake Jenkins server."""
import base64
import datetime
import http.server
import os
import pathlib
import tempfile
import threading
import unittest
import urllib.error
from unittest import mock

from analyze import analyze
from jenkins_api import get_build, load_env

SAMPLE = pathlib.Path(__file__).parent / "samples" / "test_failure.log"
LOGIN = "Basic " + base64.b64encode(b"user:token").decode()


class FakeJenkins(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Authorization") != LOGIN:
            self.send_response(401)
            self.end_headers()
        elif self.path == "/job/buildguard/lastFailedBuild/api/json?tree=number,timestamp":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"number": 2, "timestamp": 1798559126000}')
        elif self.path == "/job/buildguard/2/consoleText":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(SAMPLE.read_bytes())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass  # keep the test output quiet


class JenkinsApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.HTTPServer(("127.0.0.1", 0), FakeJenkins)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def error_code(self, token, build):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            get_build(self.url, "user", token, "buildguard", build)
        caught.exception.close()
        return caught.exception.code

    def test_download_and_analyze(self):
        number, started, log = get_build(self.url, "user", "token", "buildguard",
                                         "lastFailedBuild")
        self.assertEqual(number, 2)
        self.assertEqual(started.date(), datetime.date(2026, 12, 29))
        self.assertEqual(analyze(log).category, "test")

    def test_wrong_token(self):
        self.assertEqual(self.error_code("wrong", 2), 401)

    def test_missing_build(self):
        self.assertEqual(self.error_code("token", 99), 404)


class EnvFile(unittest.TestCase):
    def test_load_env(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / ".env"
            path.write_text("# comment\nBG_NEW=a=b\nBG_SET=file\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"BG_SET": "real"}):
                load_env(path)
                self.assertEqual(os.environ["BG_NEW"], "a=b")
                self.assertEqual(os.environ["BG_SET"], "real")


if __name__ == "__main__":
    unittest.main()
