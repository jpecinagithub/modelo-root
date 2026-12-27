#!/usr/bin/env python3
"""Modelo ROOT — aula web server.

Pure Python standard library (http.server). No third-party dependencies,
so it deploys on the Oracle ARM host with a plain python:3.12-slim image.

Serves the static classroom in ../web and a small JSON API:

  GET  /api/health
  GET  /api/status        real state read from files in ROOT_DATA_DIR
  GET  /api/metrics       metrics.jsonl series (loss ES/EN, tokens, ...)
  GET  /api/checkpoints   checkpoints.json diary (with samples)
  GET  /api/tokenizer     tokenizer.json from ROOT_DATA_DIR (404 if absent)
  POST /api/generate      proxies to a local llama.cpp server (queue of 1,
                          per-IP rate limits); 503 while no model is deployed
  POST /api/chat          chat with the model. Body: {"messages":
                          [{"role": "user"|"assistant", "content": str}],
                          "lang": "es"|"en", "temperature": float,
                          "max_tokens": int, "stream": bool (default true)}.
                          Streaming replies are Server-Sent Events relayed
                          from llama.cpp (meta / token / done / error); if
                          llama.cpp answers without streaming, the full text
                          is sent as a single token event. With
                          "stream": false the reply is one JSON object.
                          Same queue of 1 and per-IP limits as /api/generate
                          (shared lock and counters); 503 while no model.
  POST /api/translate     free ES<->EN translation proxy for the tokenizer
                          tester (MyMemory, then Google gtx fallback; no
                          key, short timeout, in-memory cache, per-IP
                          limits); honest 502 when both providers fail
  POST /api/attention     prepared interface; 501 until first checkpoint
  GET  /api/embeddings/neighbors?word=   prepared interface; 501 for now

Environment:
  ROOT_HOST            bind host            (default 127.0.0.1)
  ROOT_PORT            bind port            (default 3970)
  ROOT_WEB_DIR         static web directory (default ../web next to server/)
  ROOT_DATA_DIR        data directory with status.json / metrics.jsonl /
                       checkpoints.json / tokenizer.json (default ./data)
  ROOT_LLAMA_URL       llama.cpp completion URL, e.g.
                       http://127.0.0.1:3971/completion (unset = no model)
  ROOT_API_KEY         optional; if set, POST /api/generate requires the
                       X-API-Key header. Never hard-code it.
  ROOT_RATE_PER_HOUR   generations per IP per hour   (default 30)
  ROOT_RATE_PER_DAY    generations per IP per day    (default 120)
  ROOT_MAX_TOKENS      max tokens per generation     (default 300)
  ROOT_LLAMA_TIMEOUT   seconds to wait for llama.cpp  (default 180)
  ROOT_TRANSLATE_TIMEOUT  seconds per translation provider (default 6)
  ROOT_TRANSLATE_MAX_CHARS  max characters per translation (default 500)
  ROOT_TRANSLATE_RATE_PER_HOUR  translations per IP per hour (default 120)

Chat prompt formats (the contract the training phases must honour)
------------------------------------------------------------------
The context window is 1,024 tokens. Before calling llama.cpp the oldest
turns are dropped until the estimated prompt fits in
1024 - max_tokens - 16 tokens; the reply always reports
"context_trimmed" and "dropped_messages" so the UI can say so honestly.
Token counts here are estimates (chars/3, deliberately conservative for
ES/EN BPE); the generated-token count and tokens/s in the reply are the
real numbers reported by llama.cpp / measured on this server.

Base model (status.json without "instruction_tuned": true) — the model
only continues text, so the conversation is rendered as a plain
transcript for it to continue, with stop sequences at the next turn:

    Conversación con ROOT, un modelo de lenguaje bilingüe español-inglés.

    Usuario: <turn>
    ROOT: <turn>
    Usuario: <turn>
    ROOT:
    (stop: "\\nUsuario:", "\\nUser:", "\\nROOT:")

    English UI language uses "Conversation with ROOT, ..." and
    "User:" / "ROOT:" labels instead.

Instruction-tuned model (status.json "instruction_tuned": true, set by
the tuning phase) — marker format; the tuning dataset MUST be built
with exactly these markers so training and serving agree:

    <|system|>
    Eres ROOT, un modelo de lenguaje bilingüe español-inglés de unos
    145 millones de parámetros, entrenado desde cero. Responde en
    español, con claridad y brevedad. Si no sabes algo, dilo.
    <|end|>
    <|user|>
    <turn>
    <|end|>
    <|assistant|>
    <turn>
    <|end|>
    <|user|>
    <turn>
    <|end|>
    <|assistant|>
    (stop: "<|end|>", "<|user|>", "<|system|>", "<|assistant|>")
"""

import json
import mimetypes
import os
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse

HERE = Path(__file__).resolve().parent

HOST = os.environ.get("ROOT_HOST", "127.0.0.1")
PORT = int(os.environ.get("ROOT_PORT", "3970"))
WEB_DIR = Path(os.environ.get("ROOT_WEB_DIR", HERE.parent / "web")).resolve()
DATA_DIR = Path(os.environ.get("ROOT_DATA_DIR", HERE / "data")).resolve()
LLAMA_URL = os.environ.get("ROOT_LLAMA_URL", "").strip()
API_KEY = os.environ.get("ROOT_API_KEY", "").strip()
RATE_PER_HOUR = int(os.environ.get("ROOT_RATE_PER_HOUR", "30"))
RATE_PER_DAY = int(os.environ.get("ROOT_RATE_PER_DAY", "120"))
MAX_TOKENS = int(os.environ.get("ROOT_MAX_TOKENS", "300"))
LLAMA_TIMEOUT = float(os.environ.get("ROOT_LLAMA_TIMEOUT", "180"))
TRANSLATE_TIMEOUT = float(os.environ.get("ROOT_TRANSLATE_TIMEOUT", "6"))
TRANSLATE_MAX_CHARS = int(os.environ.get("ROOT_TRANSLATE_MAX_CHARS", "500"))
TRANSLATE_RATE_PER_HOUR = int(
    os.environ.get("ROOT_TRANSLATE_RATE_PER_HOUR", "120"))

# One generation at a time: the Oracle box is shared with other services.
GENERATE_LOCK = threading.Lock()
# Per-IP generation timestamps for rate limiting.
RATE_LOG = defaultdict(deque)
RATE_LOCK = threading.Lock()
# Translation cache: (text, source, target) -> (translated, provider).
# Bounded FIFO so a public endpoint cannot grow memory without limit.
TRANSLATE_CACHE = {}
TRANSLATE_CACHE_LOCK = threading.Lock()
TRANSLATE_CACHE_MAX = 500
TRANSLATE_RATE_LOG = defaultdict(deque)

MODEL_CARD = {
    "name": "Modelo ROOT",
    "params_exact": 144_988_032,
    "vocab": 32768,
    "dim": 896,
    "layers": 12,
    "heads_q": 14,
    "heads_kv": 7,
    "context": 1024,
    "mlp": 2688,
    "architecture": "Llama-compatible decoder (GQA, SwiGLU, tied embeddings)",
    "languages": ["es", "en"],
}

CONTEXT_TOKENS = MODEL_CARD["context"]  # 1024, hard window of the model
CHAT_RESERVE_TOKENS = 16  # slack for BOS / format markers llama.cpp adds

CHAT_SYSTEM = {
    "es": (
        "Eres ROOT, un modelo de lenguaje bilingüe español-inglés de unos "
        "145 millones de parámetros, entrenado desde cero. Responde en "
        "español, con claridad y brevedad. Si no sabes algo, dilo."
    ),
    "en": (
        "You are ROOT, a bilingual Spanish-English language model of about "
        "145 million parameters, trained from scratch. Answer in English, "
        "clearly and briefly. If you do not know something, say so."
    ),
}
CHAT_TRANSCRIPT_HEAD = {
    "es": "Conversación con ROOT, un modelo de lenguaje bilingüe español-inglés.",
    "en": "Conversation with ROOT, a bilingual Spanish-English language model.",
}
CHAT_USER_LABEL = {"es": "Usuario", "en": "User"}
CHAT_STOP_BASE = ["\nUsuario:", "\nUser:", "\nROOT:"]
CHAT_STOP_INSTRUCTION = ["<|end|>", "<|user|>", "<|system|>", "<|assistant|>"]


def estimate_tokens(text):
    """Conservative token estimate for ES/EN BPE (~3 chars/token).

    Only used to trim the chat context to the 1,024-token window; it is
    labelled as an estimate wherever it is reported.
    """
    return max(1, -(-len(text) // 3))


def render_chat_prompt(messages, lang, instruction_tuned):
    """Render the conversation in the format for the model's phase.

    See the module docstring for the two formats (base transcript vs
    instruction markers). The prompt always ends open, ready for the
    model to continue as ROOT / assistant.
    """
    if instruction_tuned:
        parts = [f"<|system|>\n{CHAT_SYSTEM[lang]}\n<|end|>\n"]
        for msg in messages:
            role = "user" if msg["role"] == "user" else "assistant"
            parts.append(f"<|{role}|>\n{msg['content']}\n<|end|>\n")
        parts.append("<|assistant|>\n")
        return "".join(parts)
    user_label = CHAT_USER_LABEL[lang]
    parts = [CHAT_TRANSCRIPT_HEAD[lang] + "\n\n"]
    for msg in messages:
        label = user_label if msg["role"] == "user" else "ROOT"
        parts.append(f"{label}: {msg['content']}\n")
    parts.append("ROOT:")
    return "".join(parts)


def build_chat_prompt(messages, lang, instruction_tuned, max_tokens):
    """Trim oldest turns until the prompt fits the 1,024-token window.

    Budget: 1024 - max_tokens (room for the reply) - reserve. The last
    user turn is never dropped; if it alone overflows, its beginning is
    cut (keeping the end, where the actual question usually is).
    Returns (prompt, context_trimmed, dropped_messages, est_tokens).
    """
    budget = max(64, CONTEXT_TOKENS - max_tokens - CHAT_RESERVE_TOKENS)
    kept = list(messages)
    dropped = 0
    prompt = render_chat_prompt(kept, lang, instruction_tuned)
    while len(kept) > 1 and estimate_tokens(prompt) > budget:
        kept.pop(0)
        dropped += 1
        # Never leave the transcript starting with a ROOT/assistant turn
        # whose question was dropped.
        while len(kept) > 1 and kept[0]["role"] == "assistant":
            kept.pop(0)
            dropped += 1
        prompt = render_chat_prompt(kept, lang, instruction_tuned)
    trimmed = dropped > 0
    if estimate_tokens(prompt) > budget:
        # Single oversized turn: cut its beginning to fit the budget.
        overhead = estimate_tokens(
            render_chat_prompt([{"role": "user", "content": ""}],
                               lang, instruction_tuned))
        allowed_chars = max(32, (budget - overhead) * 3)
        last = dict(kept[-1])
        if len(last["content"]) > allowed_chars:
            last["content"] = last["content"][-allowed_chars:]
            kept[-1] = last
            trimmed = True
            prompt = render_chat_prompt(kept, lang, instruction_tuned)
    return prompt, trimmed, dropped, estimate_tokens(prompt)


def instruction_tuned_declared(declared):
    """True only when status.json says the tuning phase has happened."""
    if not isinstance(declared, dict):
        return False
    return bool(declared.get("instruction_tuned")) or (
        declared.get("chat_format") == "instruction"
    )


def checkpoint_header(checkpoint):
    """Version/step/loss of a checkpoint, only fields that really exist."""
    if not isinstance(checkpoint, dict):
        return None
    header = {}
    for key in ("id", "name", "step", "tokens_seen",
                "loss", "loss_es", "loss_en"):
        if checkpoint.get(key) is not None:
            header[key] = checkpoint[key]
    return header or None


def read_json_file(name):
    path = DATA_DIR / name
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_metrics():
    """Return list of metric dicts from metrics.jsonl (empty if absent)."""
    path = DATA_DIR / "metrics.jsonl"
    if not path.is_file():
        return []
    rows = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        return []
    return rows


def build_status():
    """Honest status: only what the files on disk actually say."""
    declared = read_json_file("status.json") or {}
    metrics = read_metrics()
    checkpoints = read_json_file("checkpoints.json")
    if isinstance(checkpoints, dict):
        checkpoints = checkpoints.get("checkpoints", [])
    if not isinstance(checkpoints, list):
        checkpoints = []

    last_metric = metrics[-1] if metrics else {}
    last_checkpoint = checkpoints[-1] if checkpoints else None

    training = declared.get("training")
    if training not in ("pending", "running", "finished"):
        if metrics:
            training = "running"
        else:
            training = "pending"

    status = {
        "model": MODEL_CARD,
        "phase": declared.get("phase", "preparation"),
        "training": training,
        "model_available": bool(LLAMA_URL),
        "tokenizer_available": (DATA_DIR / "tokenizer.json").is_file(),
        "tokens_seen": declared.get(
            "tokens_seen", last_metric.get("tokens_seen")
        ),
        "loss_es": last_metric.get("loss_es"),
        "loss_en": last_metric.get("loss_en"),
        "step": last_metric.get("step"),
        "last_checkpoint": last_checkpoint,
        "checkpoints_count": len(checkpoints),
        "metrics_points": len(metrics),
        "diary": declared.get("diary", []),
        "updated_at": declared.get("updated_at"),
        "message": declared.get("message"),
        # Chat header data: honest availability, whether the instruction
        # tuning phase has happened (flag in status.json), and the real
        # version/step/loss of the last checkpoint when published.
        "chat": {
            "available": bool(LLAMA_URL),
            "instruction_tuned": instruction_tuned_declared(declared),
            "checkpoint": checkpoint_header(last_checkpoint),
        },
    }
    return status


# -- free ES<->EN translation (tokenizer tester) --------------------------
# No API key anywhere: MyMemory's free anonymous endpoint first, Google's
# public gtx endpoint as fallback. Both are rate-limited by provider and
# by source IP, so results are cached and failures are reported honestly
# (502) instead of inventing a translation. The visitor's text leaves
# this server only to be translated; the UI says so.

ES_HINT_WORDS = {
    "el", "la", "los", "las", "un", "una", "de", "en", "y", "que", "es",
    "no", "me", "te", "se", "con", "por", "para", "del", "al", "lo",
    "como", "pero", "más", "muy", "ya", "este", "esta", "esto", "son",
    "está", "hola", "gracias", "raíz", "modelo",
}
EN_HINT_WORDS = {
    "the", "a", "an", "of", "in", "and", "that", "is", "not", "me",
    "you", "with", "for", "to", "it", "as", "but", "more", "very",
    "this", "are", "hello", "thanks", "root", "model", "do", "does",
}


def detect_language(text):
    """Very small ES/EN detector: accents first, then stopword counts."""
    lowered = text.lower()
    if any(ch in lowered for ch in "áéíóúñü¿¡"):
        return "es"
    words = [w.strip(".,;:!?()[]\"") for w in lowered.split()]
    es = sum(1 for w in words if w in ES_HINT_WORDS)
    en = sum(1 for w in words if w in EN_HINT_WORDS)
    return "es" if es >= en else "en"


def _fetch_json(url):
    request = urllib.request.Request(
        url, headers={"User-Agent": "ModeloROOT-aula/1.0"})
    with urllib.request.urlopen(request, timeout=TRANSLATE_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def translate_mymemory(text, source, target):
    url = "https://api.mymemory.translated.net/get?" + urlencode(
        {"q": text, "langpair": f"{source}|{target}"})
    data = _fetch_json(url)
    if str(data.get("responseStatus")) != "200":
        raise ValueError(f"mymemory status {data.get('responseStatus')}")
    translated = (data.get("responseData") or {}).get("translatedText", "")
    translated = translated.strip()
    # MyMemory reports quota/length problems inside translatedText.
    if not translated or "MYMEMORY WARNING" in translated.upper() \
            or "QUERY LENGTH LIMIT" in translated.upper() \
            or "INVALID" in translated.upper()[:40]:
        raise ValueError("mymemory quota or invalid response")
    return translated


def translate_google(text, source, target):
    url = "https://translate.googleapis.com/translate_a/single?" + urlencode(
        {"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text})
    data = _fetch_json(url)
    segments = data[0] if isinstance(data, list) and data else None
    if not segments:
        raise ValueError("google empty response")
    translated = "".join(seg[0] for seg in segments if seg and seg[0]).strip()
    if not translated:
        raise ValueError("google empty translation")
    return translated


TRANSLATE_PROVIDERS = (
    ("mymemory", translate_mymemory),
    ("google", translate_google),
)


def translate_text(text, source, target):
    """Return (translated, provider, cached). Raise ValueError if all fail."""
    key = (text, source, target)
    with TRANSLATE_CACHE_LOCK:
        hit = TRANSLATE_CACHE.get(key)
    if hit:
        return hit[0], hit[1], True
    errors = []
    for name, fn in TRANSLATE_PROVIDERS:
        try:
            translated = fn(text, source, target)
        except Exception as exc:  # provider down/rate-limited: try next
            errors.append(f"{name}: {exc}")
            continue
        with TRANSLATE_CACHE_LOCK:
            while len(TRANSLATE_CACHE) >= TRANSLATE_CACHE_MAX:
                TRANSLATE_CACHE.pop(next(iter(TRANSLATE_CACHE)))
            TRANSLATE_CACHE[key] = (translated, name)
        return translated, name, False
    raise ValueError("; ".join(errors))


def translate_rate_limit_ok(ip):
    now = time.time()
    with RATE_LOCK:
        log = TRANSLATE_RATE_LOG[ip]
        while log and log[0] < now - 3600:
            log.popleft()
        if len(log) >= TRANSLATE_RATE_PER_HOUR:
            return False
        log.append(now)
        return True


def rate_limit_ok(ip):
    now = time.time()
    with RATE_LOCK:
        log = RATE_LOG[ip]
        while log and log[0] < now - 86400:
            log.popleft()
        last_hour = sum(1 for t in log if t >= now - 3600)
        if last_hour >= RATE_PER_HOUR or len(log) >= RATE_PER_DAY:
            return False
        log.append(now)
        return True


class Handler(BaseHTTPRequestHandler):
    server_version = "ModeloROOT/1.0"

    # -- helpers ---------------------------------------------------------
    def log_message(self, fmt, *args):  # keep logs short
        print("%s %s" % (self.address_string(), fmt % args), flush=True)

    def send_json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_body_json(self, max_bytes=64_000):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > max_bytes:
            return None
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

    def client_ip(self):
        # Behind the local nginx proxy the real visitor is in X-Forwarded-For.
        forwarded = self.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return self.client_address[0]

    # -- routing ---------------------------------------------------------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if path == "/api/health":
            return self.send_json(200, {"ok": True, "service": "modelo-root"})
        if path == "/api/status":
            return self.send_json(200, build_status())
        if path == "/api/metrics":
            return self.send_json(200, {"metrics": read_metrics()})
        if path == "/api/checkpoints":
            data = read_json_file("checkpoints.json")
            if isinstance(data, dict):
                data = data.get("checkpoints", [])
            if not isinstance(data, list):
                data = []
            return self.send_json(200, {"checkpoints": data})
        if path == "/api/tokenizer":
            return self.serve_tokenizer()
        if path == "/api/embeddings/neighbors":
            return self.send_json(501, {
                "error": "not_available_yet",
                "message_es": "El explorador de embeddings se activará con el primer checkpoint del modelo.",
                "message_en": "The embeddings explorer will be enabled with the first model checkpoint.",
            })
        if path.startswith("/api/"):
            return self.send_json(404, {"error": "not_found"})
        return self.serve_static(path)

    def do_POST(self):
        path = unquote(urlparse(self.path).path)
        if path == "/api/generate":
            return self.handle_generate()
        if path == "/api/chat":
            return self.handle_chat()
        if path == "/api/translate":
            return self.handle_translate()
        if path == "/api/attention":
            return self.send_json(501, {
                "error": "not_available_yet",
                "message_es": "El visor de atención se activará con el primer checkpoint del modelo.",
                "message_en": "The attention viewer will be enabled with the first model checkpoint.",
            })
        return self.send_json(404, {"error": "not_found"})

    # -- endpoints -------------------------------------------------------
    def serve_tokenizer(self):
        path = DATA_DIR / "tokenizer.json"
        if not path.is_file():
            return self.send_json(404, {
                "error": "tokenizer_not_available",
                "message_es": "El tokenizador aún no está publicado; se entrenará con el corpus bilingüe.",
                "message_en": "The tokenizer is not published yet; it will be trained on the bilingual corpus.",
            })
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()
        self.wfile.write(body)

    def handle_translate(self):
        payload = self.read_body_json()
        if not isinstance(payload, dict):
            return self.send_json(400, {"error": "invalid_json"})
        text = str(payload.get("text", "")).strip()
        if not text:
            return self.send_json(400, {"error": "empty_text"})
        if len(text) > TRANSLATE_MAX_CHARS:
            return self.send_json(400, {
                "error": "text_too_long",
                "max_chars": TRANSLATE_MAX_CHARS,
                "message_es": "La traducción automática admite hasta "
                              f"{TRANSLATE_MAX_CHARS} caracteres; "
                              "puedes escribir la traducción a mano.",
                "message_en": "Automatic translation accepts up to "
                              f"{TRANSLATE_MAX_CHARS} characters; "
                              "you can type the translation by hand.",
            })
        source = payload.get("source", "auto")
        if source not in ("es", "en", "auto"):
            return self.send_json(400, {"error": "invalid_source"})
        if source == "auto":
            source = detect_language(text)
        target = "en" if source == "es" else "es"
        if payload.get("target") not in (None, target):
            return self.send_json(400, {"error": "invalid_target"})
        # Cache hits are free and do not consume the visitor's quota.
        with TRANSLATE_CACHE_LOCK:
            cached = (text, source, target) in TRANSLATE_CACHE
        if not cached and not translate_rate_limit_ok(self.client_ip()):
            return self.send_json(429, {
                "error": "rate_limited",
                "message_es": "Límite de traducciones alcanzado. "
                              "Puedes escribir la traducción a mano.",
                "message_en": "Translation limit reached. "
                              "You can type the translation by hand.",
            })
        try:
            translated, provider, was_cached = translate_text(
                text, source, target)
        except ValueError as exc:
            return self.send_json(502, {
                "error": "translation_unavailable",
                "detail": str(exc)[:300],
                "message_es": "La traducción automática no está disponible "
                              "ahora; puedes escribirla a mano.",
                "message_en": "Automatic translation is not available "
                              "right now; you can type it by hand.",
            })
        return self.send_json(200, {
            "text": translated,
            "source": source,
            "target": target,
            "provider": provider,
            "cached": was_cached,
        })

    def handle_generate(self):
        if API_KEY and self.headers.get("X-API-Key", "") != API_KEY:
            return self.send_json(401, {"error": "invalid_api_key"})
        payload = self.read_body_json()
        if not isinstance(payload, dict):
            return self.send_json(400, {"error": "invalid_json"})
        prompt = str(payload.get("prompt", "")).strip()
        if not prompt:
            return self.send_json(400, {"error": "empty_prompt"})
        if len(prompt) > 4000:
            return self.send_json(400, {"error": "prompt_too_long"})
        try:
            max_tokens = int(payload.get("max_tokens", 160))
            temperature = float(payload.get("temperature", 0.8))
        except (TypeError, ValueError):
            return self.send_json(400, {"error": "invalid_parameters"})
        max_tokens = max(1, min(max_tokens, MAX_TOKENS))
        temperature = max(0.0, min(temperature, 2.0))

        if not LLAMA_URL:
            return self.send_json(503, {
                "error": "model_not_deployed",
                "message_es": "El modelo aún no está desplegado: el entrenamiento está pendiente.",
                "message_en": "The model is not deployed yet: training is still pending.",
            })
        if not rate_limit_ok(self.client_ip()):
            return self.send_json(429, {
                "error": "rate_limited",
                "message_es": "Límite de generaciones alcanzado. Inténtalo más tarde.",
                "message_en": "Generation limit reached. Please try again later.",
            })
        if not GENERATE_LOCK.acquire(blocking=False):
            return self.send_json(429, {
                "error": "busy",
                "message_es": "El modelo está generando para otra persona (cola de 1). Espera unos segundos.",
                "message_en": "The model is generating for someone else (queue of 1). Wait a few seconds.",
            })
        try:
            request_body = json.dumps({
                "prompt": prompt,
                "n_predict": max_tokens,
                "temperature": temperature,
                "cache_prompt": True,
            }).encode("utf-8")
            request = urllib.request.Request(
                LLAMA_URL,
                data=request_body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            started = time.time()
            with urllib.request.urlopen(request, timeout=LLAMA_TIMEOUT) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            elapsed = time.time() - started
            text = result.get("content", "")
            tokens = result.get("tokens_predicted")
            return self.send_json(200, {
                "text": text,
                "tokens_predicted": tokens,
                "elapsed_s": round(elapsed, 2),
                "tokens_per_second": (
                    round(tokens / elapsed, 1) if tokens and elapsed > 0 else None
                ),
            })
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return self.send_json(502, {
                "error": "model_unreachable",
                "detail": str(exc),
            })
        finally:
            GENERATE_LOCK.release()

    # -- chat ------------------------------------------------------------
    def send_sse(self, event, payload):
        chunk = (
            f"event: {event}\n"
            f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
        ).encode("utf-8")
        self.wfile.write(chunk)
        self.wfile.flush()

    def handle_chat(self):
        if API_KEY and self.headers.get("X-API-Key", "") != API_KEY:
            return self.send_json(401, {"error": "invalid_api_key"})
        payload = self.read_body_json(max_bytes=128_000)
        if not isinstance(payload, dict):
            return self.send_json(400, {"error": "invalid_json"})

        raw_messages = payload.get("messages")
        if not isinstance(raw_messages, list) or not raw_messages:
            return self.send_json(400, {"error": "empty_messages"})
        if len(raw_messages) > 100:
            return self.send_json(400, {"error": "too_many_messages"})
        messages = []
        for item in raw_messages:
            if not isinstance(item, dict):
                return self.send_json(400, {"error": "invalid_message"})
            role = item.get("role")
            content = str(item.get("content", "")).strip()
            if role not in ("user", "assistant") or not content:
                return self.send_json(400, {"error": "invalid_message"})
            if len(content) > 8000:
                return self.send_json(400, {"error": "message_too_long"})
            messages.append({"role": role, "content": content})
        if messages[-1]["role"] != "user":
            return self.send_json(400, {"error": "last_message_must_be_user"})

        lang = payload.get("lang") if payload.get("lang") in ("es", "en") else "es"
        stream = payload.get("stream", True) is not False
        try:
            max_tokens = int(payload.get("max_tokens", 200))
            temperature = float(payload.get("temperature", 0.8))
        except (TypeError, ValueError):
            return self.send_json(400, {"error": "invalid_parameters"})
        max_tokens = max(1, min(max_tokens, MAX_TOKENS))
        temperature = max(0.0, min(temperature, 2.0))

        if not LLAMA_URL:
            return self.send_json(503, {
                "error": "model_not_deployed",
                "message_es": "ROOT aún no ha nacido: el chat se activa con el primer checkpoint.",
                "message_en": "ROOT has not been born yet: chat switches on with the first checkpoint.",
            })

        declared = read_json_file("status.json") or {}
        tuned = instruction_tuned_declared(declared)
        checkpoints = read_json_file("checkpoints.json")
        if isinstance(checkpoints, dict):
            checkpoints = checkpoints.get("checkpoints", [])
        last_checkpoint = (
            checkpoints[-1]
            if isinstance(checkpoints, list) and checkpoints else None
        )
        prompt, trimmed, dropped, prompt_tokens = build_chat_prompt(
            messages, lang, tuned, max_tokens)
        meta = {
            "context_trimmed": trimmed,
            "dropped_messages": dropped,
            "prompt_tokens_estimated": prompt_tokens,
            "context_tokens": CONTEXT_TOKENS,
            "instruction_tuned": tuned,
            "checkpoint": checkpoint_header(last_checkpoint),
            "lang": lang,
        }

        # Queue of 1, shared with /api/generate. The lock is taken before
        # the rate check so a "busy" reply does not burn visitor quota.
        if not GENERATE_LOCK.acquire(blocking=False):
            return self.send_json(429, {
                "error": "busy",
                "message_es": "El modelo está generando para otra persona (cola de 1). Espera unos segundos.",
                "message_en": "The model is generating for someone else (queue of 1). Wait a few seconds.",
            })
        try:
            if not rate_limit_ok(self.client_ip()):
                return self.send_json(429, {
                    "error": "rate_limited",
                    "message_es": "Límite de generaciones alcanzado. Inténtalo más tarde.",
                    "message_en": "Generation limit reached. Please try again later.",
                })
            request_body = json.dumps({
                "prompt": prompt,
                "n_predict": max_tokens,
                "temperature": temperature,
                "cache_prompt": True,
                "stream": stream,
                "stop": CHAT_STOP_INSTRUCTION if tuned else CHAT_STOP_BASE,
            }).encode("utf-8")
            request = urllib.request.Request(
                LLAMA_URL,
                data=request_body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            started = time.time()
            try:
                resp = urllib.request.urlopen(request, timeout=LLAMA_TIMEOUT)
            except (urllib.error.URLError, OSError) as exc:
                return self.send_json(502, {
                    "error": "model_unreachable",
                    "detail": str(exc),
                })
            with resp:
                content_type = resp.headers.get("Content-Type", "")
                if stream and "text/event-stream" in content_type:
                    return self.relay_chat_stream(resp, meta, started)
                # llama.cpp answered in one piece (or stream was not
                # requested): honest full reply, no fake token drip.
                try:
                    result = json.loads(resp.read().decode("utf-8"))
                except (OSError, ValueError) as exc:
                    return self.send_json(502, {
                        "error": "model_unreachable",
                        "detail": str(exc),
                    })
            elapsed = time.time() - started
            done = self.chat_done_payload(
                result.get("content", ""),
                result.get("tokens_predicted"), elapsed, meta)
            if not stream:
                return self.send_json(200, done)
            self.begin_sse()
            try:
                self.send_sse("meta", meta)
                if done["text"]:
                    self.send_sse("token", {"text": done["text"]})
                self.send_sse("done", done)
            except (BrokenPipeError, ConnectionResetError):
                pass
            return None
        finally:
            GENERATE_LOCK.release()

    @staticmethod
    def chat_done_payload(text, tokens, elapsed, meta):
        # The transcript format ends "ROOT:" so the continuation usually
        # starts with a space or newline; that is formatting, not content.
        text = (text or "").lstrip(" \n")
        for stop in CHAT_STOP_BASE + CHAT_STOP_INSTRUCTION:
            marker = stop.strip()
            if marker and marker in text:
                text = text.split(marker)[0].rstrip()
        return {
            **meta,
            "text": text,
            "tokens_predicted": tokens,
            "elapsed_s": round(elapsed, 2),
            "tokens_per_second": (
                round(tokens / elapsed, 1) if tokens and elapsed > 0 else None
            ),
        }

    def begin_sse(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")  # nginx: do not buffer
        self.end_headers()

    def relay_chat_stream(self, resp, meta, started):
        """Relay llama.cpp SSE token by token as our own SSE events."""
        self.begin_sse()
        full_text = ""
        tokens = None
        chunks = 0
        try:
            self.send_sse("meta", meta)
            for raw_line in resp:
                line = raw_line.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if not data or data == "[DONE]":
                    continue
                try:
                    chunk = json.loads(data)
                except ValueError:
                    continue
                piece = chunk.get("content", "")
                if piece:
                    chunks += 1
                    full_text += piece
                    # Hold back nothing: the first piece may carry the
                    # formatting space after "ROOT:"; the UI trims the
                    # leading whitespace of the assembled bubble.
                    self.send_sse("token", {"text": piece})
                if chunk.get("tokens_predicted") is not None:
                    tokens = chunk["tokens_predicted"]
                if chunk.get("stop"):
                    break
            elapsed = time.time() - started
            if tokens is None:
                tokens = chunks or None  # llama.cpp normally reports it
            self.send_sse("done", self.chat_done_payload(
                full_text, tokens, elapsed, meta))
        except (BrokenPipeError, ConnectionResetError):
            pass  # visitor closed the tab; the lock is released by caller
        except (OSError, ValueError) as exc:
            try:
                self.send_sse("error", {
                    "error": "model_unreachable",
                    "detail": str(exc),
                    "message_es": "Se cortó la generación a mitad. Inténtalo de nuevo.",
                    "message_en": "Generation was cut off midway. Please try again.",
                })
            except (BrokenPipeError, ConnectionResetError):
                pass
        return None

    def serve_static(self, path):
        if path in ("/", ""):
            path = "/index.html"
        candidate = (WEB_DIR / path.lstrip("/")).resolve()
        if WEB_DIR not in candidate.parents and candidate != WEB_DIR:
            return self.send_json(403, {"error": "forbidden"})
        if not candidate.is_file():
            # SPA fallback for extensionless paths; honest 404 for files.
            if "." not in Path(path).name:
                candidate = WEB_DIR / "index.html"
            else:
                return self.send_json(404, {"error": "not_found"})
        body = candidate.read_bytes()
        content_type = (
            mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        )
        if candidate.suffix in (".html", ".js", ".css", ".json", ".webmanifest"):
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if candidate.name in ("sw.js", "index.html"):
            self.send_header("Cache-Control", "no-cache")
        else:
            self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()
        self.wfile.write(body)


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(
        f"Modelo ROOT aula en http://{HOST}:{PORT}  web={WEB_DIR}  data={DATA_DIR}"
        f"  model={'llama.cpp' if LLAMA_URL else 'not deployed'}",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
