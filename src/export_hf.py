"""Exporta un checkpoint del Modelo ROOT a carpeta Hugging Face Llama.

Como los nombres de pesos ya son los de ``LlamaForCausalLM``, exportar es
copiar el state_dict (sin ``lm_head.weight``, que va atado a los embeddings)
y escribir el ``config.json`` de Llama. La carpeta resultante sirve para:

    python llama.cpp/convert_hf_to_gguf.py <carpeta> --outtype f16
    llama-quantize modelo.gguf modelo-q8.gguf Q8_0   (o Q4_K_M)

Uso:
    python src/export_hf.py --checkpoint salida/ckpt-best.pt \
        --out export/root-hf --tokenizer datos/tokenizer.json
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import RootConfig  # noqa: E402


def config_hf(mcfg: RootConfig) -> dict:
    """config.json con los campos que esperan transformers y llama.cpp."""
    return {
        "architectures": ["LlamaForCausalLM"],
        "model_type": "llama",
        "vocab_size": mcfg.vocab_size,
        "hidden_size": mcfg.hidden_size,
        "intermediate_size": mcfg.intermediate_size,
        "num_hidden_layers": mcfg.num_hidden_layers,
        "num_attention_heads": mcfg.num_attention_heads,
        "num_key_value_heads": mcfg.num_key_value_heads,
        "max_position_embeddings": mcfg.max_position_embeddings,
        "rms_norm_eps": mcfg.rms_norm_eps,
        "rope_theta": mcfg.rope_theta,
        "tie_word_embeddings": mcfg.tie_word_embeddings,
        "hidden_act": "silu",
        "attention_bias": False,
        "mlp_bias": False,
        "bos_token_id": 0,
        "eos_token_id": 0,
        "pad_token_id": 4,
        "torch_dtype": "float16",
        "transformers_version": "4.44.0",
    }


def exportar(checkpoint: str, out_dir: str, tokenizer: str = "",
             dtype: str = "float16") -> dict:
    ckpt = torch.load(checkpoint, map_location="cpu", weights_only=False)
    if "model" in ckpt:  # checkpoint completo de entrenamiento
        estado, cfg_full = ckpt["model"], ckpt["config"]
        paso = ckpt.get("step")
    else:                # state_dict pelado
        estado, cfg_full, paso = ckpt, None, None
    if cfg_full is None:
        raise ValueError("El checkpoint no trae config; usa uno de train.py")
    mcfg = RootConfig.from_dict(cfg_full["model"])

    # Pesos en el dtype de exportación, sin lm_head (atado a embeddings).
    tipo = torch.float16 if dtype == "float16" else torch.float32
    pesos = {k: v.to(tipo).contiguous() for k, v in estado.items()
             if k != "lm_head.weight"}

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "config.json"), "w", encoding="utf-8") as f:
        json.dump(config_hf(mcfg), f, indent=2)
    with open(os.path.join(out_dir, "generation_config.json"), "w",
              encoding="utf-8") as f:
        json.dump({"bos_token_id": 0, "eos_token_id": 0, "pad_token_id": 4,
                   "do_sample": True, "temperature": 0.8, "top_k": 40}, f,
                  indent=2)

    formato = "safetensors"
    try:
        from safetensors.torch import save_file
        save_file(pesos, os.path.join(out_dir, "model.safetensors"),
                  metadata={"format": "pt"})
    except ImportError:
        # Sin safetensors (p. ej. esta VM) se guarda el .bin clásico, que
        # convert_hf_to_gguf también acepta.
        formato = "pytorch_model.bin"
        torch.save(pesos, os.path.join(out_dir, "pytorch_model.bin"))

    if tokenizer and os.path.exists(tokenizer):
        shutil.copy(tokenizer, os.path.join(out_dir, "tokenizer.json"))
    resumen = {"out_dir": out_dir, "formato": formato, "paso": paso,
               "tensores": len(pesos),
               "parametros": sum(v.numel() for v in pesos.values())}
    print(json.dumps(resumen, ensure_ascii=False))
    return resumen


def main() -> int:
    ap = argparse.ArgumentParser(description="Exporta ROOT a HF Llama")
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tokenizer", default="")
    ap.add_argument("--dtype", default="float16",
                    choices=["float16", "float32"])
    args = ap.parse_args()
    exportar(args.checkpoint, args.out, args.tokenizer, args.dtype)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
