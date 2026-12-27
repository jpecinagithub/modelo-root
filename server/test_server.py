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
    last_payload = None
    stream_pieces = [" Hola", " desde", " ROOT"]

    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length) or b"{}")
        StubLlama.last_payload = payload
        if StubLlama.delay:
            time.sleep(StubLlama.delay)
        if payload.get("stream"):
            # llama.cpp /completion SSE: one JSON chunk per token, the
            # last one with stop=true and the real tokens_predicted.
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for piece in StubLlama.stream_pieces:
                chunk = {"content": piece, "stop": False}
                self.wfile.write(
                    f"data: {json.dumps(chunk)}\n\n".encode())
                self.wfile.flush()
            final = {"content": "", "stop": True,
                     "tokens_predicted": len(StubLlama.stream_pieces)}
            self.wfile.write(f"data: {json.dumps(final)}\n\n".encode())
            self.wfile.flush()
            return
        body = json.dumps({
            "content": " continuación de prueba",
            "tokens_predicted": payload.get("n_predict", 0),
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def parse_sse(body):
    """Return [(event, data_dict), ...] from an SSE response body."""
    events = []
    for block in body.strip().split("\n\n"):
        event, data = None, None
        for line in block.splitlines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data = json.loads(line[5:].strip())
        if event:
            events.append((event, data))
    return events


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
        self.server_mod.TRANSLATE_CACHE.clear()
        self.server_mod.TRANSLATE_RATE_LOG.clear()
        self._orig_providers = self.server_mod.TRANSLATE_PROVIDERS
        StubLlama.delay = 0.0
        StubLlama.last_payload = None
        for name in ("status.json", "metrics.jsonl", "checkpoints.json",
                     "tokenizer.json"):
            (self.data_dir / name).unlink(missing_ok=True)

    def tearDown(self):
        self.server_mod.TRANSLATE_PROVIDERS = self._orig_providers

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

    # -- translation proxy (tokenizer tester) ---------------------------
    def test_translate_with_stub_and_cache(self):
        calls = []

        def fake(text, source, target):
            calls.append((text, source, target))
            return "The root grows" if target == "en" else "La raíz crece"

        self.server_mod.TRANSLATE_PROVIDERS = (("stub", fake),)
        code, body = http("POST", self.base + "/api/translate",
                          {"text": "La raíz crece", "source": "auto"})
        data = json.loads(body)
        self.assertEqual(code, 200)
        self.assertEqual(data["text"], "The root grows")
        self.assertEqual((data["source"], data["target"]), ("es", "en"))
        self.assertEqual(data["provider"], "stub")
        self.assertFalse(data["cached"])
        # Second identical request: cache hit, provider not called again.
        code, body = http("POST", self.base + "/api/translate",
                          {"text": "La raíz crece", "source": "es"})
        data = json.loads(body)
        self.assertEqual(code, 200)
        self.assertTrue(data["cached"])
        self.assertEqual(len(calls), 1)
        # English input detects en and targets es.
        code, body = http("POST", self.base + "/api/translate",
                          {"text": "The root grows under the ground",
                           "source": "auto"})
        data = json.loads(body)
        self.assertEqual((data["source"], data["target"]), ("en", "es"))
        self.assertEqual(data["text"], "La raíz crece")

    def test_translate_fallback_and_honest_failure(self):
        def boom(text, source, target):
            raise ValueError("provider down")

        def fake(text, source, target):
            return "fallback translation"

        self.server_mod.TRANSLATE_PROVIDERS = (
            ("down", boom), ("stub", fake))
        code, body = http("POST", self.base + "/api/translate",
                          {"text": "Hola mundo", "source": "es"})
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["provider"], "stub")
        # All providers down: honest 502, no invented translation.
        self.server_mod.TRANSLATE_PROVIDERS = (("down", boom),)
        code, body = http("POST", self.base + "/api/translate",
                          {"text": "Otra frase distinta", "source": "es"})
        data = json.loads(body)
        self.assertEqual(code, 502)
        self.assertEqual(data["error"], "translation_unavailable")
        self.assertIn("a mano", data["message_es"])

    def test_translate_validation(self):
        code, _ = http("POST", self.base + "/api/translate",
                       {"text": "  ", "source": "es"})
        self.assertEqual(code, 400)
        code, body = http("POST", self.base + "/api/translate",
                          {"text": "x" * 501, "source": "es"})
        self.assertEqual(code, 400)
        self.assertEqual(json.loads(body)["error"], "text_too_long")
        code, _ = http("POST", self.base + "/api/translate",
                       {"text": "Hola", "source": "fr"})
        self.assertEqual(code, 400)

    def test_detect_language(self):
        d = self.server_mod.detect_language
        self.assertEqual(d("La raíz crece bajo la tierra"), "es")
        self.assertEqual(d("No me toques los cojones"), "es")
        self.assertEqual(d("The root grows under the ground"), "en")
        self.assertEqual(d("Do not touch my balls"), "en")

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

    # -- chat -------------------------------------------------------------
    def use_stub(self):
        self.server_mod.LLAMA_URL = (
            f"http://127.0.0.1:{self.stub_port}/completion")

    def test_chat_503_honest_without_model(self):
        code, body = http("POST", self.base + "/api/chat",
                          {"messages": [{"role": "user", "content": "Hola"}]})
        data = json.loads(body)
        self.assertEqual(code, 503)
        self.assertEqual(data["error"], "model_not_deployed")
        self.assertIn("ROOT aún no ha nacido", data["message_es"])
        self.assertIn("has not been born yet", data["message_en"])
        # status says the same, honestly, for the chat header
        _, body = http("GET", self.base + "/api/status")
        chat = json.loads(body)["chat"]
        self.assertFalse(chat["available"])
        self.assertFalse(chat["instruction_tuned"])
        self.assertIsNone(chat["checkpoint"])

    def test_chat_validation(self):
        self.use_stub()
        for payload in (
            {"messages": []},
            {"messages": [{"role": "assistant", "content": "hola"}]},
            {"messages": [{"role": "user", "content": "  "}]},
            {"messages": [{"role": "system", "content": "hola"}]},
        ):
            code, _ = http("POST", self.base + "/api/chat", payload)
            self.assertEqual(code, 400, payload)

    def test_chat_streaming_base_format_and_metrics(self):
        self.use_stub()
        code, body = http("POST", self.base + "/api/chat", {
            "messages": [
                {"role": "user", "content": "¿Qué eres?"},
                {"role": "assistant", "content": "Soy ROOT."},
                {"role": "user", "content": "Saluda"},
            ],
            "lang": "es", "temperature": 0.7, "max_tokens": 64,
        })
        self.assertEqual(code, 200)
        events = parse_sse(body)
        kinds = [kind for kind, _ in events]
        self.assertEqual(kinds[0], "meta")
        self.assertEqual(kinds[-1], "done")
        self.assertEqual(kinds.count("token"), 3)
        streamed = "".join(d["text"] for k, d in events if k == "token")
        self.assertEqual(streamed.strip(), "Hola desde ROOT")
        meta = events[0][1]
        self.assertFalse(meta["context_trimmed"])
        self.assertFalse(meta["instruction_tuned"])
        done = events[-1][1]
        self.assertEqual(done["text"], "Hola desde ROOT")
        self.assertEqual(done["tokens_predicted"], 3)
        self.assertIsNotNone(done["tokens_per_second"])
        self.assertGreaterEqual(done["elapsed_s"], 0)
        # base model: plain transcript prompt + turn stop sequences
        sent = StubLlama.last_payload
        self.assertTrue(sent["stream"])
        self.assertIn("Usuario: ¿Qué eres?", sent["prompt"])
        self.assertIn("ROOT: Soy ROOT.", sent["prompt"])
        self.assertTrue(sent["prompt"].endswith("ROOT:"))
        self.assertIn("\nUsuario:", sent["stop"])
        self.assertEqual(sent["n_predict"], 64)

    def test_chat_non_streaming_json(self):
        self.use_stub()
        code, body = http("POST", self.base + "/api/chat", {
            "messages": [{"role": "user", "content": "Hello"}],
            "lang": "en", "stream": False, "max_tokens": 10,
        })
        data = json.loads(body)
        self.assertEqual(code, 200)
        self.assertEqual(data["text"], "continuación de prueba")
        self.assertEqual(data["tokens_predicted"], 10)
        self.assertIsNotNone(data["tokens_per_second"])
        self.assertIn("User: Hello", StubLlama.last_payload["prompt"])

    def test_chat_context_trimmed_to_1024(self):
        self.use_stub()
        long_turn = "palabra " * 220  # ~1,760 chars ≈ 587 est. tokens
        messages = []
        for i in range(4):
            messages.append({"role": "user",
                             "content": f"turno-{i} " + long_turn})
            messages.append({"role": "assistant",
                             "content": f"respuesta-{i} " + long_turn})
        messages.append({"role": "user", "content": "pregunta final"})
        code, body = http("POST", self.base + "/api/chat", {
            "messages": messages, "lang": "es", "max_tokens": 200,
        })
        self.assertEqual(code, 200)
        events = parse_sse(body)
        meta, done = events[0][1], events[-1][1]
        self.assertTrue(meta["context_trimmed"])
        self.assertGreater(meta["dropped_messages"], 0)
        self.assertTrue(done["context_trimmed"])
        # prompt estimate + reply room fits the 1,024 window
        self.assertLessEqual(
            meta["prompt_tokens_estimated"] + 200, 1024)
        sent_prompt = StubLlama.last_payload["prompt"]
        self.assertIn("pregunta final", sent_prompt)
        self.assertNotIn("turno-0", sent_prompt)  # oldest dropped first

    def test_chat_instruction_format_and_header(self):
        self.use_stub()
        (self.data_dir / "status.json").write_text(json.dumps({
            "phase": "deployment", "training": "finished",
            "instruction_tuned": True,
        }))
        (self.data_dir / "checkpoints.json").write_text(json.dumps([
            {"id": "root-v1", "step": 42000,
             "loss_es": 2.31, "loss_en": 2.05},
        ]))
        _, body = http("GET", self.base + "/api/status")
        chat = json.loads(body)["chat"]
        self.assertTrue(chat["available"])
        self.assertTrue(chat["instruction_tuned"])
        self.assertEqual(chat["checkpoint"]["id"], "root-v1")
        self.assertEqual(chat["checkpoint"]["step"], 42000)
        self.assertEqual(chat["checkpoint"]["loss_es"], 2.31)

        code, body = http("POST", self.base + "/api/chat", {
            "messages": [{"role": "user", "content": "Hola"}],
            "lang": "es",
        })
        self.assertEqual(code, 200)
        events = parse_sse(body)
        self.assertTrue(events[0][1]["instruction_tuned"])
        self.assertEqual(events[0][1]["checkpoint"]["id"], "root-v1")
        sent = StubLlama.last_payload
        self.assertIn("<|system|>", sent["prompt"])
        self.assertIn("Responde en español", sent["prompt"])
        self.assertIn("<|user|>\nHola\n<|end|>", sent["prompt"])
        self.assertTrue(sent["prompt"].endswith("<|assistant|>\n"))
        self.assertIn("<|end|>", sent["stop"])

    def test_chat_queue_of_one(self):
        self.use_stub()
        StubLlama.delay = 1.0
        results = []
        t = threading.Thread(target=lambda: results.append(http(
            "POST", self.base + "/api/chat",
            {"messages": [{"role": "user", "content": "uno"}]})[0]))
        t.start()
        time.sleep(0.3)
        code, body = http("POST", self.base + "/api/chat",
                          {"messages": [{"role": "user",
                                         "content": "dos"}]})
        self.assertEqual(code, 429)
        self.assertEqual(json.loads(body)["error"], "busy")
        # /api/generate shares the same queue of 1
        code, _ = http("POST", self.base + "/api/generate",
                       {"prompt": "tres"})
        self.assertEqual(code, 429)
        t.join()
        self.assertEqual(results, [200])

    def test_chat_shares_rate_limit(self):
        self.use_stub()
        codes = [http("POST", self.base + "/api/chat",
                      {"messages": [{"role": "user", "content": "x"}],
                       "stream": False})[0] for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])  # 3/hour in this test

    # -- static ----------------------------------------------------------
    def test_static_index_and_traversal(self):
        code, body = http("GET", self.base + "/")
        self.assertEqual(code, 200)
        self.assertIn("Modelo ROOT", body)
        code, _ = http("GET", self.base + "/../server/server.py")
        self.assertIn(code, (403, 404))


if __name__ == "__main__":
    unittest.main()
