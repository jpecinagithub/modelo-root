"""Entrenamiento reanudable del Modelo ROOT (sesiones de Kaggle 2×T4).

Uso en Kaggle (2 GPU):
    torchrun --standalone --nproc_per_node=2 src/train.py \
        --config configs/root-146m.json --data-dir /kaggle/working/datos \
        --out-dir /kaggle/working/salida --resume auto --max-minutes 660

Uso en CPU (humo/tests): el mismo comando sin torchrun y con
configs/smoke-cpu.json (+ --synthetic para generar datos de juguete).

Garantías de diseño:
- fp16 + GradScaler en CUDA (la T4 no tiene bf16); fp32 en CPU.
- Acumulación de gradiente hasta ~0,5 M tokens por paso de optimizador
  (configurable; micro-lote configurable).
- Checkpoint atómico (tmp + rename) cada N minutos, al final, ante
  SIGTERM/SIGINT y al llegar a --max-minutes. Rotación: último + mejor
  (por val media ES/EN) + periódicos acotados.
- Reanudación EXACTA: modelo, optimizador, scaler, paso, tokens vistos,
  offsets de cada binario, RNG (torch/numpy/python) y mejor val.
- Métricas JSONL y muestras fijas ES/EN en JSON por checkpoint.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import signal
import sys
import time

import numpy as np
import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data_mix import Mixer, fixed_val_batches  # noqa: E402
from model import RootConfig, RootForCausalLM  # noqa: E402

# Prompts fijos de muestra: los mismos en cada checkpoint para comparar.
PROMPTS_FIJOS = [
    {"lang": "es", "prompt": "La capital de España es"},
    {"lang": "es", "prompt": "El agua hierve a una temperatura de"},
    {"lang": "es", "prompt": "Para hacer una tortilla de patatas primero hay que"},
    {"lang": "en", "prompt": "The capital of France is"},
    {"lang": "en", "prompt": "Water is made of hydrogen and"},
    {"lang": "en", "prompt": "To make a good omelette, first you need to"},
]

_parar = False


def _senal(signum, frame):  # SIGTERM/SIGINT: parar tras el paso en curso.
    global _parar
    _parar = True


def lr_en_paso(paso: int, total: int, warmup: int, lr_max: float,
               min_ratio: float) -> float:
    """Warmup lineal + coseno hasta lr_max*min_ratio."""
    if paso < warmup:
        return lr_max * (paso + 1) / max(1, warmup)
    progreso = min(1.0, (paso - warmup) / max(1, total - warmup))
    coseno = 0.5 * (1.0 + math.cos(math.pi * progreso))
    return lr_max * (min_ratio + (1.0 - min_ratio) * coseno)


def crear_optimizador(modelo, cfg: dict) -> torch.optim.Optimizer:
    """AdamW: decay 0,1 solo en matrices 2D (no en normas ni embeddings 1D…
    los embeddings son 2D y sí llevan decay, como en Llama/GPT)."""
    con_decay, sin_decay = [], []
    vistos = set()
    for nombre, p in modelo.named_parameters():
        if not p.requires_grad or id(p) in vistos:
            continue
        vistos.add(id(p))
        (con_decay if p.ndim >= 2 else sin_decay).append(p)
    grupos = [
        {"params": con_decay, "weight_decay": cfg["weight_decay"]},
        {"params": sin_decay, "weight_decay": 0.0},
    ]
    return torch.optim.AdamW(
        grupos, lr=cfg["learning_rate"],
        betas=(cfg["beta1"], cfg["beta2"]), eps=1e-8,
        fused=torch.cuda.is_available(),
    )


def guardar_atomico(obj, ruta: str) -> None:
    """Guarda en tmp y renombra: un corte a mitad nunca deja un checkpoint
    corrupto con el nombre bueno."""
    tmp = ruta + ".tmp"
    torch.save(obj, tmp)
    os.replace(tmp, ruta)


def rotar_periodicos(out_dir: str, keep: int) -> None:
    periodicos = sorted(
        f for f in os.listdir(out_dir)
        if f.startswith("ckpt-step") and f.endswith(".pt"))
    for sobra in periodicos[:-keep] if keep > 0 else periodicos:
        os.remove(os.path.join(out_dir, sobra))


@torch.no_grad()
def evaluar(modelo, lotes, device, autocast_dtype) -> float:
    modelo.eval()
    total, n = 0.0, 0
    for x, y in lotes:
        x, y = x.to(device), y.to(device)
        with torch.autocast(device.type, dtype=autocast_dtype,
                            enabled=device.type == "cuda"):
            _, loss = modelo(x, y)
        total += loss.item()
        n += 1
    modelo.train()
    return total / max(1, n)


@torch.no_grad()
def muestras_fijas(modelo_crudo, tokenizer_path, device, paso: int) -> dict:
    """Genera con prompts fijos y semilla fija; sin tokenizador guarda ids."""
    tok = None
    if tokenizer_path and os.path.exists(tokenizer_path):
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(tokenizer_path)
    salida = {"paso": paso, "muestras": []}
    generador = torch.Generator(device=device).manual_seed(777)
    for item in PROMPTS_FIJOS:
        if tok is not None:
            ids = tok.encode(item["prompt"]).ids
        else:
            ids = [1 + (sum(item["prompt"].encode()) % 100)]
        entrada = torch.tensor([ids], dtype=torch.long, device=device)
        with torch.autocast(device.type, dtype=torch.float16,
                            enabled=device.type == "cuda"):
            salida_ids = modelo_crudo.generate(
                entrada, max_new_tokens=60, temperature=0.8, top_k=40,
                generator=generador if device.type == "cpu" else None)
        ids_lista = salida_ids[0].tolist()
        salida["muestras"].append({
            "lang": item["lang"], "prompt": item["prompt"],
            "texto": tok.decode(ids_lista) if tok else None,
            "ids": ids_lista,
        })
    return salida


def datos_sinteticos(data_dir: str, cfg_full: dict, tokens_por_fuente: int,
                     vocab: int) -> None:
    """Bins de juguete con estructura (frases repetidas con variación) para
    el humo sin descargar corpus. Solo si faltan los ficheros."""
    os.makedirs(data_dir, exist_ok=True)
    rng = np.random.default_rng(42)
    nombres = [s["file"] for s in cfg_full["data"]["mix"]] + [
        cfg_full["data"]["val_es"], cfg_full["data"]["val_en"]]
    for nombre in nombres:
        ruta = os.path.join(data_dir, nombre)
        if os.path.exists(ruta):
            continue
        # Patrón pseudo-lingüístico: secuencias de un vocabulario pequeño con
        # transiciones fijas, para que la pérdida baje de verdad en el humo.
        base = rng.integers(5, min(vocab, 2000), size=4096)
        datos = np.tile(base, tokens_por_fuente // len(base) + 1)
        datos = datos[:tokens_por_fuente].astype(np.uint16)
        datos.tofile(ruta)
        print(f"[sintético] {ruta}: {len(datos)} tokens", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Entrena el Modelo ROOT")
    ap.add_argument("--config", required=True)
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--resume", default="auto",
                    help="'auto' (último en out-dir), ruta a .pt, o 'none'")
    ap.add_argument("--max-minutes", type=float, default=0,
                    help="parada limpia tras N minutos (0 = sin límite)")
    ap.add_argument("--max-steps", type=int, default=0,
                    help="pasos de optimizador en ESTA sesión (0 = sin límite)")
    ap.add_argument("--micro-batch", type=int, default=0)
    ap.add_argument("--grad-accum", type=int, default=0,
                    help="0 = calcular desde tokens_per_step")
    ap.add_argument("--tokenizer", default="")
    ap.add_argument("--synthetic", action="store_true",
                    help="crea bins sintéticos si faltan (humo)")
    ap.add_argument("--synthetic-tokens", type=int, default=2_000_000)
    ap.add_argument("--log-every-steps", type=int, default=0,
                    help="0 = el de la config; el humo usa 1 para medir "
                         "cada paso (con 10, el resumen solo veía el paso 10)")
    ap.add_argument("--ce-chunk", type=int, default=0,
                    help=">0: entropía cruzada por trozos de N posiciones, "
                         "sin materializar los logits completos")
    ap.add_argument("--compile", action="store_true",
                    help="torch.compile sobre el módulo DDP (medir en humo)")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg_full = json.load(f)
    cfg = cfg_full["train"]
    mcfg = RootConfig.from_dict(cfg_full["model"])
    seq_len = cfg["seq_len"]
    micro = args.micro_batch or cfg["micro_batch_size"]

    # --- DDP / dispositivo -------------------------------------------------
    ddp = "RANK" in os.environ and int(os.environ.get("WORLD_SIZE", 1)) > 1
    if ddp:
        dist.init_process_group("nccl" if torch.cuda.is_available() else "gloo")
        rank, world = dist.get_rank(), dist.get_world_size()
        local_rank = int(os.environ.get("LOCAL_RANK", 0))
        device = (torch.device(f"cuda:{local_rank}")
                  if torch.cuda.is_available() else torch.device("cpu"))
        if device.type == "cuda":
            torch.cuda.set_device(device)
    else:
        rank, world, device = 0, 1, torch.device(
            "cuda:0" if torch.cuda.is_available() else "cpu")
    es_principal = rank == 0

    semilla = cfg["seed"]
    random.seed(semilla)
    np.random.seed(semilla % (2 ** 32))
    torch.manual_seed(semilla)

    if args.synthetic and es_principal:
        datos_sinteticos(args.data_dir, cfg_full, args.synthetic_tokens,
                         mcfg.vocab_size)
    if ddp:
        dist.barrier()

    mixer = Mixer(args.data_dir, cfg_full["data"]["mix"], seed=semilla)
    val_es = fixed_val_batches(
        os.path.join(args.data_dir, cfg_full["data"]["val_es"]),
        seq_len, micro, cfg["eval_batches"])
    val_en = fixed_val_batches(
        os.path.join(args.data_dir, cfg_full["data"]["val_en"]),
        seq_len, micro, cfg["eval_batches"])

    if device.type == "cuda":
        torch.backends.cudnn.benchmark = True
    modelo = RootForCausalLM(mcfg).to(device)
    modelo.ce_chunk = args.ce_chunk
    if es_principal:
        print(f"Modelo ROOT: {modelo.num_parameters():,} parámetros, "
              f"dispositivo {device}, world={world}, "
              f"tokens de datos {mixer.total_tokens():,}", flush=True)
    optimizador = crear_optimizador(modelo, cfg)
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")

    # Tokens por paso de optimizador y acumulación necesaria.
    tokens_micro = micro * seq_len * world
    accum = args.grad_accum or max(
        1, round(cfg["tokens_per_step"] / tokens_micro))
    tokens_paso = tokens_micro * accum
    total_pasos = max(1, cfg["target_tokens"] // tokens_paso)
    if es_principal:
        print(f"micro={micro} accum={accum} tokens/paso={tokens_paso:,} "
              f"pasos totales previstos={total_pasos:,}", flush=True)

    # --- Reanudación exacta ------------------------------------------------
    os.makedirs(args.out_dir, exist_ok=True)
    paso, tokens_vistos, mejor_val = 0, 0, float("inf")
    ruta_resume = None
    if args.resume == "auto":
        candidato = os.path.join(args.out_dir, "ckpt-last.pt")
        ruta_resume = candidato if os.path.exists(candidato) else None
    elif args.resume != "none":
        ruta_resume = args.resume
    if ruta_resume:
        ckpt = torch.load(ruta_resume, map_location=device,
                          weights_only=False)
        modelo.load_state_dict(ckpt["model"])
        optimizador.load_state_dict(ckpt["optimizer"])
        scaler.load_state_dict(ckpt["scaler"])
        paso, tokens_vistos = ckpt["step"], ckpt["tokens_seen"]
        mejor_val = ckpt.get("best_val", float("inf"))
        mixer.load_state_dict(ckpt["mixer"])
        torch.set_rng_state(ckpt["rng_torch"].cpu())
        if device.type == "cuda" and ckpt.get("rng_cuda") is not None:
            torch.cuda.set_rng_state(ckpt["rng_cuda"].cpu(), device)
        random.setstate(ckpt["rng_python"])
        np.random.set_state(ckpt["rng_numpy"])
        if es_principal:
            print(f"Reanudado de {ruta_resume}: paso {paso}, "
                  f"tokens {tokens_vistos:,}", flush=True)

    modelo_ddp = DDP(modelo, device_ids=[device.index]
                     if device.type == "cuda" else None) if ddp else modelo
    if args.compile:
        # Compilar el envoltorio: guardar() usa `modelo` (sin compilar),
        # así el checkpoint no lleva prefijos _orig_mod y reanuda igual.
        modelo_ddp = torch.compile(modelo_ddp)
        if es_principal:
            print("torch.compile activado (los primeros pasos compilan)",
                  flush=True)

    signal.signal(signal.SIGTERM, _senal)
    signal.signal(signal.SIGINT, _senal)

    metricas_path = os.path.join(args.out_dir, "metrics.jsonl")

    def registrar(obj: dict) -> None:
        if es_principal:
            with open(metricas_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def guardar(motivo: str, val_media: float | None = None) -> None:
        if not es_principal:
            return
        estado = {
            "model": modelo.state_dict(),
            "optimizer": optimizador.state_dict(),
            "scaler": scaler.state_dict(),
            "step": paso, "tokens_seen": tokens_vistos,
            "best_val": mejor_val, "mixer": mixer.state_dict(),
            "config": cfg_full, "motivo": motivo,
            "rng_torch": torch.get_rng_state(),
            "rng_cuda": (torch.cuda.get_rng_state(device)
                         if device.type == "cuda" else None),
            "rng_python": random.getstate(),
            "rng_numpy": np.random.get_state(),
            "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        guardar_atomico(estado, os.path.join(args.out_dir, "ckpt-last.pt"))
        if val_media is not None and val_media < mejor_val:
            guardar_atomico(estado, os.path.join(args.out_dir, "ckpt-best.pt"))
        if cfg.get("checkpoint_every_steps") and paso > 0 and \
                paso % cfg["checkpoint_every_steps"] == 0:
            guardar_atomico(
                estado, os.path.join(args.out_dir, f"ckpt-step{paso:06d}.pt"))
            rotar_periodicos(args.out_dir, cfg.get("keep_periodic", 1))
        # Muestras fijas junto a cada checkpoint.
        muestras = muestras_fijas(modelo, args.tokenizer, device, paso)
        with open(os.path.join(args.out_dir, f"samples-step{paso:06d}.json"),
                  "w", encoding="utf-8") as f:
            json.dump(muestras, f, ensure_ascii=False, indent=2)
        print(f"[checkpoint] paso {paso} motivo={motivo}", flush=True)

    inicio = time.time()
    ultimo_ckpt = inicio
    pasos_sesion = 0
    modelo.train()
    while paso < total_pasos:
        if _parar:
            guardar("señal")
            break
        if args.max_minutes and (time.time() - inicio) / 60 >= args.max_minutes:
            guardar("max-minutes")
            break
        if args.max_steps and pasos_sesion >= args.max_steps:
            guardar("max-steps")
            break

        lr = lr_en_paso(paso, total_pasos, cfg["warmup_steps"],
                        cfg["learning_rate"], cfg["min_lr_ratio"])
        for grupo in optimizador.param_groups:
            grupo["lr"] = lr

        t0 = time.time()
        perdida_acum_t = None  # tensor: .item() por micro sincroniza la GPU
        optimizador.zero_grad(set_to_none=True)
        for micro_i in range(accum):
            x, y = mixer.get_batch(micro, seq_len, rank=rank, world_size=world)
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            sincroniza = ddp and micro_i == accum - 1
            contexto = (modelo_ddp.no_sync() if ddp and not sincroniza
                        else _contexto_nulo())
            with contexto:
                with torch.autocast(device.type, dtype=torch.float16,
                                    enabled=device.type == "cuda"):
                    _, loss = modelo_ddp(x, y)
                scaler.scale(loss / accum).backward()
            trozo = loss.detach() / accum
            perdida_acum_t = trozo if perdida_acum_t is None \
                else perdida_acum_t + trozo
        perdida_acum = perdida_acum_t.item()

        scaler.unscale_(optimizador)
        grad_norm = torch.nn.utils.clip_grad_norm_(
            modelo.parameters(), cfg["grad_clip"])
        scaler.step(optimizador)
        scaler.update()

        paso += 1
        pasos_sesion += 1
        tokens_vistos += tokens_paso
        dt = time.time() - t0
        tok_s = tokens_paso / max(dt, 1e-9)
        eta_h = (cfg["target_tokens"] - tokens_vistos) / max(tok_s, 1) / 3600

        es_eval = paso % cfg["eval_every_steps"] == 0 or paso == total_pasos
        val_es_loss = val_en_loss = None
        if es_eval:
            val_es_loss = evaluar(modelo, val_es, device, torch.float16)
            val_en_loss = evaluar(modelo, val_en, device, torch.float16)
            if ddp:  # media entre rangos (mismos lotes: valor idéntico)
                t = torch.tensor([val_es_loss, val_en_loss], device=device)
                dist.all_reduce(t)
                val_es_loss, val_en_loss = (t / world).tolist()
            val_media = 0.5 * (val_es_loss + val_en_loss)
            if val_media < mejor_val:
                mejor_val = val_media
        else:
            val_media = None

        if paso % (args.log_every_steps or cfg["log_every_steps"]) == 0 \
                or es_eval:
            registrar({
                "paso": paso, "tokens_vistos": tokens_vistos,
                "perdida_train": round(perdida_acum, 4),
                "val_es": None if val_es_loss is None else round(val_es_loss, 4),
                "val_en": None if val_en_loss is None else round(val_en_loss, 4),
                "tokens_s": round(tok_s), "eta_horas": round(eta_h, 2),
                "lr": lr, "grad_norm": float(grad_norm),
                "segundos_paso": round(dt, 2),
                "offsets": dict(mixer.offsets),
                "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
            })
            if es_principal:
                print(f"paso {paso}/{total_pasos} pérdida {perdida_acum:.4f} "
                      f"val_es={val_es_loss} val_en={val_en_loss} "
                      f"{tok_s:,.0f} tok/s ETA {eta_h:.1f} h lr {lr:.2e}",
                      flush=True)

        minutos_ckpt = cfg.get("checkpoint_minutes", 0)
        if es_eval or (minutos_ckpt and
                       (time.time() - ultimo_ckpt) / 60 >= minutos_ckpt):
            guardar("eval" if es_eval else "temporizador", val_media)
            ultimo_ckpt = time.time()
        if ddp:
            dist.barrier()

    if es_principal:
        print(f"Fin de sesión: paso {paso}, tokens {tokens_vistos:,}, "
              f"mejor val {mejor_val:.4f}", flush=True)
        if device.type == "cuda":
            print(f"Memoria GPU máxima (rango 0): "
                  f"{torch.cuda.max_memory_allocated(device) / 1e9:.2f} GB",
                  flush=True)
    if ddp:
        dist.destroy_process_group()
    return 0


class _contexto_nulo:
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


if __name__ == "__main__":
    raise SystemExit(main())
