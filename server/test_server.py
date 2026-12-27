#!/usr/bin/env python3
"""Verification tests for the Modelo ROOT classroom server.

Run:  python3 -m unittest test_server -v      (from this directory)
Uses only the standard library. Starts the real server on an ephemeral
port with a temporary data directory, plus a stub llama.cpp endpoint to
prove the generation path, the queue-of-1 and the rate limit.
"""

import importlib
import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def http(method, url, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


class StubLlama(BaseHTTPRequestHandler):
    delay = 0.0

    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length) or b"{}")
        if StubLlama.delay:
            time.sleep(StubLlama.delay)
        body = json.dumps({
            "content": " continuación de prueba",
            "tokens_predicted": payload.get("n_predict", 0),
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.data_dir = Path(cls.tmp.name)
        os.environ["ROOT_DATA_DIR"] = str(cls.data_dir)
        os.environ.pop("ROOT_LLAMA_URL", None)
        os.environ.pop("ROOT_API_KEY", None)
        os.environ["ROOT_RATE_PER_HOUR"] = "3"
        os.environ["ROOT_RATE_PER_DAY"] = "5"
        import server
        cls.server_mod = importlib.reload(server)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), cls.server_mod.Handler)
        cls.port = cls.httpd.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

        cls.stub = ThreadingHTTPServer(("127.0.0.1", 0), StubLlama)
        cls.stub_port = cls.stub.server_address[1]
        threading.Thread(target=cls.stub.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.stub.shutdown()
        cls.tmp.cleanup()

    def setUp(self):
        self.server_mod.LLAMA_URL = ""
        self.server_mod.API_KEY = ""
        self.server_mod.RATE_LOG.clear()
        StubLlama.delay = 0.0
        for name in ("status.json", "metrics.jsonl", "checkpoints.json",
                     "tokenizer.json"):
            (self.data_dir / name).unlink(missing_ok=True)

    # -- honest empty state ---------------------------------------------
    def test_health(self):
        code, body = http("GET", self.base + "/api/health")
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_status_pending_without_files(self):
        code, body = http("GET", self.base + "/api/status")
        data = json.loads(body)
        self.assertEqual(code, 200)
        self.assertEqual(data["training"], "pending")
        self.assertFalse(data["model_available"])
        self.assertFalse(data["tokenizer_available"])
        self.assertIsNone(data["tokens_seen"])
        self.assertIsNone(data["loss_es"])
        self.assertEqual(data["model"]["vocab"], 32768)

    def test_metrics_and_checkpoints_empty(self):
        _, body = http("GET", self.base + "/api/metrics")
        self.assertEqual(json.loads(body)["metrics"], [])
        _, body = http("GET", self.base + "/api/checkpoints")
        self.assertEqual(json.loads(body)["checkpoints"], [])

    def test_tokenizer_404_honest(self):
        code, body = http("GET", self.base + "/api/tokenizer")
        self.assertEqual(code, 404)
        self.assertEqual(json.loads(body)["error"], "tokenizer_not_available")

    def test_generate_503_without_model(self):
        code, body = http("POST", self.base + "/api/generate",
                          {"prompt": "Hola"})
        self.assertEqual(code, 503)
        self.assertEqual(json.loads(body)["error"], "model_not_deployed")

    def test_attention_and_embeddings_501(self):
        code, _ = http("POST", self.base + "/api/attention", {"text": "hola"})
        self.assertEqual(code, 501)
        code, _ = http("GET", self.base + "/api/embeddings/neighbors?word=ra%C3%ADz")
        self.assertEqual(code, 501)

    # -- state from real files ------------------------------------------
    def test_status_reads_files(self):
        (self.data_dir / "status.json").write_text(json.dumps({
            "phase": "training", "training": "running",
            "tokens_seen": 123_000_000,
        }))
        (self.data_dir / "metrics.jsonl").write_text(
            '{"step": 10, "loss_es": 4.2, "loss_en": 3.9, "tokens_seen": 5000000}\n'
            '{"step": 20, "loss_es": 3.8, "loss_en": 3.5, "tokens_seen": 10000000}\n'
        )
        (self.data_dir / "checkpoints.json").write_text(json.dumps([
            {"id": "ckpt-20", "step": 20,
             "samples": [{"prompt": "La raíz", "text": " crece"}]},
        ]))
        (self.data_dir / "tokenizer.json").write_text('{"model": {"vocab": {}}}')

        _, body = http("GET", self.base + "/api/status")
        data = json.loads(body)
        self.assertEqual(data["training"], "running")
        self.assertEqual(data["tokens_seen"], 123_000_000)
        self.assertEqual(data["loss_es"], 3.8)
        self.assertEqual(data["loss_en"], 3.5)
        self.assertEqual(data["last_checkpoint"]["id"], "ckpt-20")
        self.assertTrue(data["tokenizer_available"])

        _, body = http("GET", self.base + "/api/metrics")
        self.assertEqual(len(json.loads(body)["metrics"]), 2)
        code, body = http("GET", self.base + "/api/tokenizer")
        self.assertEqual(code, 200)
        self.assertIn("vocab", body)

    # -- generation with stub llama.cpp ----------------------------------
    def test_generate_success_and_limits(self):
        self.server_mod.LLAMA_URL = f"http://127.0.0.1:{self.stub_port}/completion"
        code, body = http("POST", self.base + "/api/generate",
                          {"prompt": "La raíz", "max_tokens": 99999})
        data = json.loads(body)
        self.assertEqual(code, 200)
        self.assertIn("continuación", data["text"])
        # max_tokens clamped to ROOT_MAX_TOKENS default (300)
        self.assertEqual(data["tokens_predicted"], 300)

    def test_rate_limit(self):
        self.server_mod.LLAMA_URL = f"http://127.0.0.1:{self.stub_port}/completion"
        codes = [http("POST", self.base + "/api/generate",
                      {"prompt": "x"})[0] for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])  # 3/hour in this test

    def test_queue_of_one(self):
        self.server_mod.LLAMA_URL = f"http://127.0.0.1:{self.stub_port}/completion"
        StubLlama.delay = 1.0
        results = []
        t = threading.Thread(target=lambda: results.append(
            http("POST", self.base + "/api/generate", {"prompt": "uno"})[0]))
        t.start()
        time.sleep(0.3)
        code, body = http("POST", self.base + "/api/generate", {"prompt": "dos"})
        self.assertEqual(code, 429)
        self.assertEqual(json.loads(body)["error"], "busy")
        t.join()
        self.assertEqual(results, [200])

    def test_api_key(self):
        self.server_mod.LLAMA_URL = f"http://127.0.0.1:{self.stub_port}/completion"
        self.server_mod.API_KEY = "test-key"
        code, _ = http("POST", self.base + "/api/generate", {"prompt": "x"})
        self.assertEqual(code, 401)
        code, _ = http("POST", self.base + "/api/generate", {"prompt": "x"},
                       headers={"X-API-Key": "test-key"})
        self.assertEqual(code, 200)

    # -- static ----------------------------------------------------------
    def test_static_index_and_traversal(self):
        code, body = http("GET", self.base + "/")
        self.assertEqual(code, 200)
        self.assertIn("Modelo ROOT", body)
        code, _ = http("GET", self.base + "/../server/server.py")
        self.assertIn(code, (403, 404))


if __name__ == "__main__":
    unittest.main()
