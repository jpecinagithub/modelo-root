"""Modelo ROOT: Transformer decoder bilingüe ES/EN entrenado desde cero.

Implementación PyTorch propia, legible y comentada en español, pero con los
nombres de pesos EXACTAMENTE iguales a los de Hugging Face
``LlamaForCausalLM``. Así, exportar a HF (y de ahí a GGUF con llama.cpp) es
copiar el ``state_dict``, sin renombrar ni transponer nada:

    model.embed_tokens.weight
    model.layers.{i}.input_layernorm.weight
    model.layers.{i}.self_attn.q_proj.weight   (y k_proj, v_proj, o_proj)
    model.layers.{i}.post_attention_layernorm.weight
    model.layers.{i}.mlp.gate_proj.weight      (y up_proj, down_proj)
    model.norm.weight
    lm_head.weight  -> atado (tied) a model.embed_tokens.weight

Arquitectura: RMSNorm, RoPE, atención con GQA (menos cabezas KV que Q),
MLP SwiGLU, sin sesgos en ninguna proyección.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, fields

import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class RootConfig:
    vocab_size: int = 32768
    hidden_size: int = 896
    num_hidden_layers: int = 12
    num_attention_heads: int = 14
    num_key_value_heads: int = 7
    intermediate_size: int = 2688
    max_position_embeddings: int = 1024
    rms_norm_eps: float = 1e-5
    rope_theta: float = 10000.0
    tie_word_embeddings: bool = True

    @property
    def head_dim(self) -> int:
        assert self.hidden_size % self.num_attention_heads == 0
        return self.hidden_size // self.num_attention_heads

    @classmethod
    def from_json_file(cls, path: str) -> "RootConfig":
        """Lee la sección ``model`` de un fichero de configs/ (o el JSON entero)."""
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data.get("model", data))

    @classmethod
    def from_dict(cls, data: dict) -> "RootConfig":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def to_dict(self) -> dict:
        return {f.name: getattr(self, f.name) for f in fields(self)}


class RMSNorm(nn.Module):
    """Normalización RMS (como Llama): sin media, sin sesgo, solo escala."""

    def __init__(self, dim: int, eps: float = 1e-5):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Se calcula en fp32 por estabilidad aunque el resto vaya en fp16.
        dtype = x.dtype
        x32 = x.float()
        x32 = x32 * torch.rsqrt(x32.pow(2).mean(-1, keepdim=True) + self.eps)
        return (x32 * self.weight.float()).to(dtype)


def _rotate_half(x: torch.Tensor) -> torch.Tensor:
    """Gira la segunda mitad de cada par de dimensiones (truco RoPE de HF)."""
    x1, x2 = x.chunk(2, dim=-1)
    return torch.cat((-x2, x1), dim=-1)


class RotaryEmbedding(nn.Module):
    """Tablas cos/sin de RoPE precalculadas (buffers no persistentes: no se
    guardan en el checkpoint porque se regeneran desde la config)."""

    def __init__(self, config: RootConfig):
        super().__init__()
        head_dim = config.head_dim
        inv_freq = 1.0 / (
            config.rope_theta
            ** (torch.arange(0, head_dim, 2).float() / head_dim)
        )
        positions = torch.arange(config.max_position_embeddings).float()
        freqs = torch.outer(positions, inv_freq)          # (ctx, head_dim/2)
        emb = torch.cat((freqs, freqs), dim=-1)           # (ctx, head_dim)
        self.register_buffer("cos_cached", emb.cos(), persistent=False)
        self.register_buffer("sin_cached", emb.sin(), persistent=False)

    def forward(self, seq_len: int, device) -> tuple[torch.Tensor, torch.Tensor]:
        return (
            self.cos_cached[:seq_len].to(device),
            self.sin_cached[:seq_len].to(device),
        )


def apply_rope(q, k, cos, sin):
    """Aplica RoPE a Q y K. Formas: (lote, cabezas, tiempo, head_dim)."""
    cos = cos[None, None, :, :]
    sin = sin[None, None, :, :]
    q = q * cos + _rotate_half(q) * sin
    k = k * cos + _rotate_half(k) * sin
    return q, k


class Attention(nn.Module):
    """Atención causal con GQA: varias cabezas Q comparten cada cabeza KV,
    lo que ahorra memoria y cómputo en inferencia (importante en CPU ARM)."""

    def __init__(self, config: RootConfig):
        super().__init__()
        self.num_heads = config.num_attention_heads
        self.num_kv_heads = config.num_key_value_heads
        self.head_dim = config.head_dim
        dim = config.hidden_size
        self.q_proj = nn.Linear(dim, self.num_heads * self.head_dim, bias=False)
        self.k_proj = nn.Linear(dim, self.num_kv_heads * self.head_dim, bias=False)
        self.v_proj = nn.Linear(dim, self.num_kv_heads * self.head_dim, bias=False)
        self.o_proj = nn.Linear(self.num_heads * self.head_dim, dim, bias=False)
        # ROOT_SDPA_REPEAT_KV=1: repetir cabezas KV a mano antes de SDPA.
        # Con enable_gqa algunos backends (mem-efficient en Turing) no
        # aceptan la llamada y PyTorch cae al backend matemático, que
        # materializa la matriz de atención (memoria y tiempo). Repetir
        # es matemáticamente idéntico; se mide en el humo 2 (27-12-2026).
        self.repetir_kv = os.environ.get("ROOT_SDPA_REPEAT_KV") == "1"

    def forward(self, x, cos, sin):
        lote, tiempo, _ = x.shape
        q = self.q_proj(x).view(lote, tiempo, self.num_heads, self.head_dim)
        k = self.k_proj(x).view(lote, tiempo, self.num_kv_heads, self.head_dim)
        v = self.v_proj(x).view(lote, tiempo, self.num_kv_heads, self.head_dim)
        q, k, v = (t.transpose(1, 2) for t in (q, k, v))  # (lote, cabezas, t, d)
        q, k = apply_rope(q, k, cos, sin)
        if self.repetir_kv and self.num_kv_heads != self.num_heads:
            rep = self.num_heads // self.num_kv_heads
            k = k.repeat_interleave(rep, dim=1)
            v = v.repeat_interleave(rep, dim=1)
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        else:
            # SDPA con enable_gqa repite las cabezas KV sin materializar copias.
            y = F.scaled_dot_product_attention(
                q, k, v, is_causal=True, enable_gqa=True)
        y = y.transpose(1, 2).contiguous().view(lote, tiempo, -1)
        return self.o_proj(y)


class MLP(nn.Module):
    """SwiGLU: down( silu(gate(x)) * up(x) )."""

    def __init__(self, config: RootConfig):
        super().__init__()
        self.gate_proj = nn.Linear(config.hidden_size, config.intermediate_size, bias=False)
        self.up_proj = nn.Linear(config.hidden_size, config.intermediate_size, bias=False)
        self.down_proj = nn.Linear(config.intermediate_size, config.hidden_size, bias=False)

    def forward(self, x):
        return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))


class DecoderLayer(nn.Module):
    """Bloque pre-norm: x += attn(norm(x)); x += mlp(norm(x))."""

    def __init__(self, config: RootConfig):
        super().__init__()
        self.self_attn = Attention(config)
        self.mlp = MLP(config)
        self.input_layernorm = RMSNorm(config.hidden_size, config.rms_norm_eps)
        self.post_attention_layernorm = RMSNorm(config.hidden_size, config.rms_norm_eps)

    def forward(self, x, cos, sin):
        x = x + self.self_attn(self.input_layernorm(x), cos, sin)
        x = x + self.mlp(self.post_attention_layernorm(x))
        return x


class RootModel(nn.Module):
    """El cuerpo del Transformer; en HF esto es ``model`` dentro de
    ``LlamaForCausalLM``, de ahí los nombres ``model.embed_tokens`` etc."""

    def __init__(self, config: RootConfig):
        super().__init__()
        self.embed_tokens = nn.Embedding(config.vocab_size, config.hidden_size)
        self.layers = nn.ModuleList(
            DecoderLayer(config) for _ in range(config.num_hidden_layers)
        )
        self.norm = RMSNorm(config.hidden_size, config.rms_norm_eps)
        self.rotary_emb = RotaryEmbedding(config)

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        x = self.embed_tokens(input_ids)
        cos, sin = self.rotary_emb(input_ids.shape[1], input_ids.device)
        cos, sin = cos.to(x.dtype), sin.to(x.dtype)
        for layer in self.layers:
            x = layer(x, cos, sin)
        return self.norm(x)


class RootForCausalLM(nn.Module):
    """Modelo completo: cuerpo + cabeza de lenguaje atada a los embeddings
    (comparten la misma matriz: ahorra vocab*dim parámetros)."""

    def __init__(self, config: RootConfig):
        super().__init__()
        self.config = config
        self.model = RootModel(config)
        self.lm_head = nn.Linear(config.hidden_size, config.vocab_size, bias=False)
        if config.tie_word_embeddings:
            self.lm_head.weight = self.model.embed_tokens.weight
        self.apply(self._init_weights)
        # Escalado residual tipo GPT-2: las proyecciones que escriben en el
        # flujo residual arrancan más pequeñas según la profundidad.
        scale = 0.02 / math.sqrt(2 * config.num_hidden_layers)
        for name, p in self.named_parameters():
            if name.endswith(("o_proj.weight", "down_proj.weight")):
                nn.init.normal_(p, mean=0.0, std=scale)

    @staticmethod
    def _init_weights(module: nn.Module):
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    # >0: pérdida por trozos de N posiciones sin materializar los logits
    # completos (micro×1024×32768) ni su copia fp32: ahorra ~1 GB en
    # micro=4 y el doble en micro=8. Lo activa train.py con --ce-chunk.
    ce_chunk = 0

    def forward(self, input_ids: torch.Tensor, targets: torch.Tensor | None = None):
        """Devuelve (logits, pérdida). La pérdida es entropía cruzada media
        sobre todas las posiciones (los targets ya vienen desplazados).
        Con ce_chunk>0 y targets, logits vuelve None (no se materializa)."""
        hidden = self.model(input_ids)
        if targets is not None and self.ce_chunk > 0:
            plano = hidden.view(-1, hidden.size(-1))
            destino = targets.view(-1)
            total = plano.new_zeros((), dtype=torch.float32)
            for i in range(0, plano.size(0), self.ce_chunk):
                logits_trozo = self.lm_head(plano[i:i + self.ce_chunk])
                total = total + F.cross_entropy(
                    logits_trozo.float(), destino[i:i + self.ce_chunk],
                    reduction="sum")
            # Con máscaras (SFT) la media es sobre los targets != -100,
            # igual que F.cross_entropy en la rama normal; sin máscaras
            # coincide con destino.numel() (preentrenamiento).
            n_supervisados = int((destino != -100).sum().item())
            return None, total / max(1, n_supervisados)
        logits = self.lm_head(hidden)
        loss = None
        if targets is not None:
            loss = F.cross_entropy(
                logits.float().view(-1, logits.size(-1)), targets.view(-1)
            )
        return logits, loss

    def num_parameters(self) -> int:
        """Parámetros únicos (los atados cuentan una vez)."""
        seen, total = set(), 0
        for p in self.parameters():
            if id(p) not in seen:
                seen.add(id(p))
                total += p.numel()
        return total

    @torch.no_grad()
    def generate(self, input_ids: torch.Tensor, max_new_tokens: int = 64,
                 temperature: float = 0.8, top_k: int = 40,
                 generator: torch.Generator | None = None) -> torch.Tensor:
        """Generación simple sin caché KV (suficiente para muestras fijas y
        para la cabina educativa; la inferencia seria va por llama.cpp)."""
        self.eval()
        ctx = self.config.max_position_embeddings
        for _ in range(max_new_tokens):
            logits, _ = self(input_ids[:, -ctx:])
            next_logits = logits[:, -1, :]
            if temperature <= 0:
                next_id = next_logits.argmax(dim=-1, keepdim=True)
            else:
                next_logits = next_logits / temperature
                if top_k:
                    valores, _ = torch.topk(next_logits, min(top_k, next_logits.size(-1)))
                    next_logits[next_logits < valores[:, [-1]]] = -float("inf")
                probs = F.softmax(next_logits.float(), dim=-1)
                next_id = torch.multinomial(probs, 1, generator=generator)
            input_ids = torch.cat((input_ids, next_id), dim=1)
        return input_ids
