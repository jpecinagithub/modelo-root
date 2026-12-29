"""Ajuste por instrucciones (SFT) de Modelo ROOT desde los pesos base.

Uso en Kaggle (2 GPU, primera sesión):

    torchrun --standalone --nproc_per_node=2 src/train_sft.py \
        --config configs/root-sft.json --data-dir /kaggle/working/datos-sft \
        --out-dir /kaggle/working/salida-sft \
        --init-from /kaggle/input/.../ckpt-final.pt \
        --tokenizer /kaggle/working/datos/tokenizer.json \
        --resume auto --max-minutes 180 --micro-batch 8 --grad-accum 4 \
        --ce-chunk 4096

Continuación entre sesiones: mismo comando con --resume auto (y
--expect-resume para abortar si no hay checkpoint SFT que reanudar);
--init-from se ignora si ya hay ckpt-last.pt en --out-dir.

Uso en CPU (tests/humo): sin torchrun; --micro-batch/--grad-accum pequeños
o --effective-batch para ajustar la acumulación automáticamente.

Garantías:
- --init-from carga SOLO pesos, con el lector de lista blanca de
  convert_gguf.py (no se ejecuta código del checkpoint). Paso, tokens y
  optimizador arrancan a cero/nuevos; el paso del base queda solo como
  metadato. Nunca se escribe sobre el checkpoint base ni en --data-dir.
- Reanudación EXACTA del propio SFT: modelo, optimizador, scaler, paso,
  época y posición de micro-lote (orden determinista semilla+época), RNG
  y mejor val. Salida separada con metadatos de fase SFT.
- DDP 2 GPU como train.py (reutiliza lr_en_paso/crear_optimizador/
  guardar_atomico), fp16+GradScaler en CUDA, fp32 en CPU.
- Lote efectivo en ejemplos (64 = micro 8 × accum 4 × 2 GPU). Sin
  --grad-accum, la acumulación se calcula desde --effective-batch /
  config para mantener el efectivo también en 1 GPU/CPU.
- Pérdida ponderada por tokens supervisados del paso completo (los
  micro-lotes no pesan igual si supervisan distinto nº de tokens).
- Eval cada --eval-every-steps (50) y al final de cada época: val SFT
  ES/EN por separado, muestras fijas de chat greedy con parada en id 0,
  métricas en out-dir/metrics-sft.jsonl, ckpt-last.pt atómico en cada
  eval y ckpt-best.pt cuando la val media mejora.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import signal
import sys
import time

import numpy as np
import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from convert_gguf import leer_checkpoint  # noqa: E402
from model import RootConfig, RootForCausalLM  # noqa: E402
from sft_data import (  # noqa: E402
    ID_FIN, SFTDataset, cargar_tokenizador, collate_sft, ids_prompt,
    lotes_por_longitud)
from train import crear_optimizador, guardar_atomico, lr_en_paso  # noqa: E402

# Muestras fijas de chat (subconjunto del examen del plan §6): las mismas
# en cada eval para comparar; greedy y parada en <|endoftext|> (id 0).
PROMPTS_CHAT_FIJOS = [
    {"lang": "es", "prompt": "Hola, ¿qué eres?"},
    {"lang": "es", "prompt": "¿Cuál es la capital de España? ¿Y la de Francia?"},
    {"lang": "en", "prompt": "Hello, what are you?"},
    {"lang": "en", "prompt": "What is the capital of Spain? And of France?"},
]

_parar = False


def _senal(signum, frame):  # SIGTERM/SIGINT: parar tras el paso en curso.
    global _parar
    _parar = True


class _contexto_nulo:
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


# ---------------------------------------------------------------------------
# Carga de solo pesos desde el checkpoint base (lista blanca)
# ---------------------------------------------------------------------------

def _extraer_state_dict(ckpt) -> dict:
    """Acepta el checkpoint de train.py ({"model": ...}), variantes con
    state_dict/model_state_dict, o un state_dict pelado."""
    if not isinstance(ckpt, dict):
        raise ValueError("el checkpoint base no es un dict")
    for clave in ("model", "state_dict", "model_state_dict"):
        valor = ckpt.get(clave)
        if isinstance(valor, dict) and valor:
            return valor
    if any(isinstance(k, str) and k.endswith("embed_tokens.weight")
           for k in ckpt):
        return ckpt
    raise ValueError(
        "no encuentro pesos en el checkpoint base (claves: "
        f"{sorted(str(k) for k in list(ckpt)[:10])})")


def cargar_pesos_base(modelo: RootForCausalLM, ruta: str) -> dict:
    """Carga SOLO los pesos de ``ruta`` en ``modelo`` y devuelve metadatos.

    Lector de lista blanca de convert_gguf: el pickle del fichero no se
    ejecuta. No toca paso/optimizador/RNG de nadie: eso lo resetea el
    llamante. Aborta si faltan pesos, sobran o las formas no cuadran
    (salvo lm_head.weight ausente con embeddings atados).
    """
    ckpt = leer_checkpoint(ruta)
    estado = _extraer_state_dict(ckpt)
    cfg_ckpt = None
    if isinstance(ckpt, dict) and isinstance(ckpt.get("config"), dict):
        cfg_ckpt = ckpt["config"].get("model")
    if isinstance(cfg_ckpt, dict):
        propia = modelo.config.to_dict()
        distintas = {k: (cfg_ckpt[k], propia[k]) for k in propia
                     if k in cfg_ckpt and cfg_ckpt[k] != propia[k]}
        if distintas:
            raise ValueError(
                f"la config del checkpoint base no coincide con la de "
                f"entrenamiento: {distintas}")
    destino = modelo.state_dict()
    tensores, inesperados = {}, []
    for nombre, valor in estado.items():
        if nombre not in destino:
            inesperados.append(nombre)
            continue
        if not isinstance(valor, np.ndarray):
            raise ValueError(f"peso {nombre} no es un array: {type(valor)}")
        tensor = torch.from_numpy(np.array(valor, copy=True))
        if tensor.shape != destino[nombre].shape:
            raise ValueError(
                f"peso {nombre}: forma {tuple(tensor.shape)} != "
                f"{tuple(destino[nombre].shape)}")
        tensores[nombre] = tensor.to(destino[nombre].dtype)
    faltan = [n for n in destino if n not in tensores
              and not (n == "lm_head.weight"
                       and modelo.config.tie_word_embeddings
                       and "model.embed_tokens.weight" in tensores)]
    if faltan or inesperados:
        raise ValueError(
            f"pesos base incompatibles: faltan {faltan[:5]} "
            f"sobran {inesperados[:5]}")
    modelo.load_state_dict(tensores, strict=False)
    return {"init_from": ruta,
            "base_step": ckpt.get("step") if isinstance(ckpt, dict) else None,
            "base_tokens_seen": (ckpt.get("tokens_seen")
                                 if isinstance(ckpt, dict) else None)}


# ---------------------------------------------------------------------------
# Evaluación val ES/EN y muestras de chat
# ---------------------------------------------------------------------------

@torch.no_grad()
def evaluar_sft(modelo, val: SFTDataset, device, micro: int,
                rank: int = 0, world: int = 1) -> dict:
    """Pérdida val ponderada por tokens supervisados, ES y EN separados."""
    modelo.eval()
    sumas = {"es": [0.0, 0], "en": [0.0, 0]}
    for lang in ("es", "en"):
        ejemplos = [e for e in val.ejemplos if e.get("lang") == lang]
        ejemplos.sort(key=lambda e: len(e["input_ids"]), reverse=True)
        lotes = [ejemplos[i:i + micro]
                 for i in range(0, len(ejemplos), micro)]
        for lote in lotes[rank::world]:
            datos = collate_sft(lote)
            x = datos["input_ids"].to(device)
            y = datos["targets"].to(device)
            n_sup = int((y != -100).sum().item())
            if n_sup == 0:
                continue
            with torch.autocast(device.type, dtype=torch.float16,
                                enabled=device.type == "cuda"):
                _, loss = modelo(x, y)
            sumas[lang][0] += loss.item() * n_sup
            sumas[lang][1] += n_sup
    if world > 1:
        t = torch.tensor([sumas["es"][0], sumas["es"][1],
                          sumas["en"][0], sumas["en"][1]],
                         dtype=torch.float64, device=device)
        dist.all_reduce(t)
        valores = t.tolist()
        sumas = {"es": [valores[0], int(valores[1])],
                 "en": [valores[2], int(valores[3])]}
    modelo.train()
    salida = {}
    for lang in ("es", "en"):
        total, n = sumas[lang]
        salida[lang] = (total / n) if n else None
    presentes = [v for v in salida.values() if v is not None]
    salida["media"] = sum(presentes) / len(presentes) if presentes else None
    return salida


@torch.no_grad()
def muestras_chat(modelo, tok, device, paso: int,
                  max_new_tokens: int = 80) -> dict:
    """Generación greedy de los prompts fijos, parada en id 0.

    Sin tokenizador (o con vocabulario distinto al del modelo, p. ej.
    tests diminutos) devuelve la lista vacía y el motivo: nunca se
    simula una muestra.
    """
    if tok is None:
        return {"paso": paso, "muestras": [],
                "nota": "sin --tokenizer: no hay muestras de chat"}
    if tok.get_vocab_size() != modelo.config.vocab_size:
        return {"paso": paso, "muestras": [],
                "nota": (f"tokenizador de {tok.get_vocab_size()} piezas != "
                         f"vocab del modelo {modelo.config.vocab_size}: "
                         "muestras omitidas")}
    modelo.eval()
    ce_chunk_previo = modelo.ce_chunk
    modelo.ce_chunk = 0  # hacen falta los logits para generar
    muestras = []
    try:
        for item in PROMPTS_CHAT_FIJOS:
            prompt_ids = ids_prompt(
                [{"role": "user", "content": item["prompt"]}],
                item["lang"], tok)
            ids = torch.tensor([prompt_ids], dtype=torch.long, device=device)
            generados, paro = [], False
            for _ in range(max_new_tokens):
                ctx = modelo.config.max_position_embeddings
                with torch.autocast(device.type, dtype=torch.float16,
                                    enabled=device.type == "cuda"):
                    logits, _ = modelo(ids[:, -ctx:])
                siguiente = int(logits[0, -1].argmax().item())
                generados.append(siguiente)
                if siguiente == ID_FIN:
                    paro = True
                    break
                ids = torch.cat(
                    (ids, torch.tensor([[siguiente]], device=device)), dim=1)
            texto_ids = generados[:-1] if paro else generados
            muestras.append({
                "lang": item["lang"], "prompt": item["prompt"],
                "texto": tok.decode(texto_ids).strip(),
                "ids_generados": generados, "paro_en_fin": paro})
    finally:
        modelo.ce_chunk = ce_chunk_previo
        modelo.train()
    return {"paso": paso, "muestras": muestras}


def _validar_ejemplos(ejemplos, vocab: int, max_len: int, nombre: str):
    malos = 0
    for e in ejemplos:
        ids, labels = e.get("input_ids"), e.get("labels")
        if not ids or not labels or len(ids) != len(labels) \
                or len(ids) > max_len or min(ids) < 0 or max(ids) >= vocab \
                or not any(x != -100 for x in labels[1:]):
            malos += 1
    if malos:
        raise ValueError(
            f"{nombre}: {malos} ejemplos inválidos (longitud > {max_len}, "
            f"ids fuera de vocab {vocab} o sin tokens supervisados). "
            "Regenera los datos con src/sft_data.py.")


# ---------------------------------------------------------------------------
# Entrenamiento
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Ajuste por instrucciones (SFT) de Modelo ROOT")
    ap.add_argument("--config", required=True)
    ap.add_argument("--data-dir", required=True,
                    help="dir con sft_train.jsonl y sft_val.jsonl")
    ap.add_argument("--out-dir", required=True,
                    help="salida SFT separada (nunca pisa el base)")
    ap.add_argument("--init-from", default="",
                    help="checkpoint base: se cargan SOLO los pesos")
    ap.add_argument("--resume", default="auto",
                    help="'auto' (ckpt-last.pt en out-dir si existe), "
                         "'no' (arranque nuevo) o ruta a un ckpt SFT")
    ap.add_argument("--expect-resume", action="store_true",
                    help="aborta si no hay checkpoint SFT que reanudar")
    ap.add_argument("--max-minutes", type=float, default=0,
                    help="parada limpia tras N minutos (0 = sin límite)")
    ap.add_argument("--max-steps", type=int, default=0,
                    help="pasos de optimizador en ESTA sesión (0 = sin límite)")
    ap.add_argument("--micro-batch", type=int, default=0,
                    help="0 = el de la config")
    ap.add_argument("--grad-accum", type=int, default=0,
                    help="0 = calcular desde el lote efectivo")
    ap.add_argument("--effective-batch", type=int, default=0,
                    help="ejemplos por paso (0 = el de la config, 64)")
    ap.add_argument("--epochs", type=int, default=0,
                    help="0 = las de la config")
    ap.add_argument("--eval-every-steps", type=int, default=0,
                    help="0 = el de la config")
    ap.add_argument("--log-every-steps", type=int, default=0,
                    help="0 = el de la config")
    ap.add_argument("--ce-chunk", type=int, default=4096,
                    help=">0: CE por trozos de N posiciones (0 = logits "
                         "completos)")
    ap.add_argument("--compile", action="store_true",
                    help="torch.compile sobre el módulo (DDP si lo hay)")
    ap.add_argument("--tokenizer", default="",
                    help="tokenizador definitivo (hash verificado); solo "
                         "para las muestras de chat")
    args = ap.parse_args(argv)

    with open(args.config, encoding="utf-8") as f:
        cfg_full = json.load(f)
    cfg = dict(cfg_full.get("train", {}))
    cfg.setdefault("learning_rate", 5e-5)
    cfg.setdefault("min_lr_ratio", 0.1)
    cfg.setdefault("warmup_ratio", 0.03)
    cfg.setdefault("epochs", 2)
    cfg.setdefault("micro_batch_size", 8)
    cfg.setdefault("effective_batch_examples", 64)
    cfg.setdefault("beta1", 0.9)
    cfg.setdefault("beta2", 0.95)
    cfg.setdefault("weight_decay", 0.0)
    cfg.setdefault("grad_clip", 1.0)
    cfg.setdefault("eval_every_steps", 50)
    cfg.setdefault("log_every_steps", 10)
    cfg.setdefault("seed", 20261229)
    mcfg = RootConfig.from_dict(cfg_full["model"])
    micro = args.micro_batch or cfg["micro_batch_size"]
    epocas = args.epochs or cfg["epochs"]
    eval_cada = args.eval_every_steps or cfg["eval_every_steps"]
    log_cada = args.log_every_steps or cfg["log_every_steps"]
    efectivo_objetivo = args.effective_batch \
        or cfg["effective_batch_examples"]

    if os.path.abspath(args.out_dir) == os.path.abspath(args.data_dir):
        print("ERROR: --out-dir y --data-dir deben ser directorios "
              "distintos.", file=sys.stderr)
        return 2
    if args.init_from:
        destino_ckpt = {os.path.abspath(os.path.join(args.out_dir, n))
                        for n in ("ckpt-last.pt", "ckpt-best.pt")}
        if os.path.abspath(args.init_from) in destino_ckpt:
            print("ERROR: --init-from apunta a un checkpoint de la propia "
                  "salida SFT; el base nunca se pisa.", file=sys.stderr)
            return 2

    # --- DDP / dispositivo (como train.py) --------------------------------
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

    # --- Datos -------------------------------------------------------------
    nombres = cfg_full.get("data", {})
    ruta_train = os.path.join(args.data_dir,
                              nombres.get("train_file", "sft_train.jsonl"))
    ruta_val = os.path.join(args.data_dir,
                            nombres.get("val_file", "sft_val.jsonl"))
    train_ds = SFTDataset.desde_jsonl(ruta_train)
    val_ds = SFTDataset.desde_jsonl(ruta_val)
    if len(train_ds) == 0 or len(val_ds) == 0:
        print(f"ERROR: train={len(train_ds)} val={len(val_ds)} en "
              f"{args.data_dir}", file=sys.stderr)
        return 2
    max_len = min(cfg.get("max_len", mcfg.max_position_embeddings),
                  mcfg.max_position_embeddings)
    _validar_ejemplos(train_ds.ejemplos, mcfg.vocab_size, max_len, "train")
    _validar_ejemplos(val_ds.ejemplos, mcfg.vocab_size, max_len, "val")
    longitudes = train_ds.longitudes()
    supervisados = [sum(1 for x in e["labels"][1:] if x != -100)
                    for e in train_ds.ejemplos]

    if args.grad_accum:
        accum = args.grad_accum
    else:
        accum = max(1, math.ceil(efectivo_objetivo / (micro * world)))
    efectivo = micro * accum * world
    pasos_por_epoca = (len(train_ds) // micro) // (accum * world)
    if pasos_por_epoca == 0:
        print(f"ERROR: {len(train_ds)} ejemplos no dan ni un paso con "
              f"micro={micro} accum={accum} world={world} "
              f"(efectivo {efectivo}). Baja --micro-batch/--effective-batch.",
              file=sys.stderr)
        return 2
    total_pasos = pasos_por_epoca * epocas
    warmup = cfg.get("warmup_steps") or max(
        1, math.ceil(cfg.get("warmup_ratio", 0.03) * total_pasos))

    tok = None
    if args.tokenizer:
        tok = cargar_tokenizador(args.tokenizer)  # hash verificado o aborta

    if device.type == "cuda":
        torch.backends.cudnn.benchmark = True
    modelo = RootForCausalLM(mcfg).to(device)
    modelo.ce_chunk = args.ce_chunk
    optimizador = crear_optimizador(modelo, cfg)
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")
    if es_principal:
        print(f"SFT ROOT: {modelo.num_parameters():,} parámetros, "
              f"dispositivo {device}, world={world}, "
              f"train {len(train_ds)} val {len(val_ds)} ejemplos, "
              f"micro={micro} accum={accum} efectivo={efectivo} "
              f"ejemplos/paso, {pasos_por_epoca} pasos/época × "
              f"{epocas} épocas = {total_pasos} pasos, warmup {warmup}, "
              f"LR pico {cfg['learning_rate']:.1e}", flush=True)
        if efectivo != efectivo_objetivo:
            print(f"  aviso: efectivo real {efectivo} != objetivo "
                  f"{efectivo_objetivo} (micro×accum×world)", flush=True)

    # --- Arranque: reanudar SFT o init-from (solo pesos) -------------------
    os.makedirs(args.out_dir, exist_ok=True)
    estado_run = {"paso": 0, "epoca": 0, "micro_pos": 0,
                  "ejemplos_vistos": 0, "tokens_vistos": 0,
                  "tokens_supervisados_vistos": 0,
                  "mejor_val": float("inf"), "init": None}
    ruta_resume = None
    if args.resume == "auto":
        candidato = os.path.join(args.out_dir, "ckpt-last.pt")
        ruta_resume = candidato if os.path.exists(candidato) else None
    elif args.resume not in ("no", "none"):
        ruta_resume = args.resume
    if args.expect_resume and not ruta_resume:
        print("ERROR: --expect-resume pero no hay checkpoint SFT en "
              f"{args.out_dir}", file=sys.stderr)
        if ddp:
            dist.destroy_process_group()
        return 2
    if ruta_resume:
        # Checkpoint propio de la salida SFT: reanudación exacta completa.
        ckpt = torch.load(ruta_resume, map_location=device,
                          weights_only=False)
        if ckpt.get("fase") != "sft":
            print(f"ERROR: {ruta_resume} no es un checkpoint SFT "
                  f"(fase={ckpt.get('fase')!r}); no se reanuda un base "
                  "como si fuera SFT. Usa --init-from para el base.",
                  file=sys.stderr)
            if ddp:
                dist.destroy_process_group()
            return 2
        modelo.load_state_dict(ckpt["model"])
        optimizador.load_state_dict(ckpt["optimizer"])
        scaler.load_state_dict(ckpt["scaler"])
        for clave in ("paso", "epoca", "micro_pos", "ejemplos_vistos",
                      "tokens_vistos", "tokens_supervisados_vistos",
                      "mejor_val", "init"):
            if clave in ckpt:
                estado_run[clave] = ckpt[clave]
        torch.set_rng_state(ckpt["rng_torch"].cpu())
        if device.type == "cuda" and ckpt.get("rng_cuda") is not None:
            torch.cuda.set_rng_state(ckpt["rng_cuda"].cpu(), device)
        random.setstate(ckpt["rng_python"])
        np.random.set_state(ckpt["rng_numpy"])
        if es_principal:
            print(f"Reanudado SFT de {ruta_resume}: paso "
                  f"{estado_run['paso']}/{total_pasos}, época "
                  f"{estado_run['epoca']}, micro_pos "
                  f"{estado_run['micro_pos']}", flush=True)
            if args.init_from:
                print("  --init-from ignorado: manda la reanudación.",
                      flush=True)
    elif args.init_from:
        estado_run["init"] = cargar_pesos_base(modelo, args.init_from)
        if es_principal:
            print(f"Pesos base cargados de {args.init_from} "
                  f"(paso base {estado_run['init']['base_step']}); "
                  "paso/tokens a 0 y optimizador nuevo.", flush=True)
    else:
        print("ERROR: ni checkpoint SFT que reanudar ni --init-from con "
              "los pesos base. No se entrena SFT desde cero por accidente.",
              file=sys.stderr)
        if ddp:
            dist.destroy_process_group()
        return 2

    modelo_ddp = DDP(modelo, device_ids=[device.index]
                     if device.type == "cuda" else None) if ddp else modelo
    if args.compile:
        modelo_ddp = torch.compile(modelo_ddp)
        if es_principal:
            print("torch.compile activado (los primeros pasos compilan)",
                  flush=True)

    signal.signal(signal.SIGTERM, _senal)
    signal.signal(signal.SIGINT, _senal)

    metricas_path = os.path.join(args.out_dir, "metrics-sft.jsonl")

    def registrar(obj: dict) -> None:
        if es_principal:
            with open(metricas_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def guardar(motivo: str, val_media=None, mejor_mejora: bool = False):
        if not es_principal:
            return
        micros_epoca = pasos_por_epoca * accum * world
        epoca, micro_pos = estado_run["epoca"], estado_run["micro_pos"]
        if micro_pos >= micros_epoca:
            epoca, micro_pos = epoca + 1, 0
        estado = {
            "fase": "sft",
            "model": modelo.state_dict(),
            "optimizer": optimizador.state_dict(),
            "scaler": scaler.state_dict(),
            "paso": estado_run["paso"], "step": estado_run["paso"],
            "epoca": epoca, "micro_pos": micro_pos,
            "ejemplos_vistos": estado_run["ejemplos_vistos"],
            "tokens_vistos": estado_run["tokens_vistos"],
            "tokens_supervisados_vistos":
                estado_run["tokens_supervisados_vistos"],
            "mejor_val": estado_run["mejor_val"],
            "best_val": estado_run["mejor_val"],
            "init": estado_run["init"],
            "total_pasos": total_pasos, "pasos_por_epoca": pasos_por_epoca,
            "efectivo_ejemplos": efectivo,
            "config": cfg_full, "motivo": motivo,
            "rng_torch": torch.get_rng_state(),
            "rng_cuda": (torch.cuda.get_rng_state(device)
                         if device.type == "cuda" else None),
            "rng_python": random.getstate(),
            "rng_numpy": np.random.get_state(),
            "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        ruta_last = os.path.join(args.out_dir, "ckpt-last.pt")
        guardar_atomico(estado, ruta_last)
        if mejor_mejora:
            ruta_best = os.path.join(args.out_dir, "ckpt-best.pt")
            tmp = ruta_best + ".tmp"
            shutil.copyfile(ruta_last, tmp)
            os.replace(tmp, ruta_best)
        muestras = muestras_chat(modelo, tok, device, estado_run["paso"])
        with open(os.path.join(
                args.out_dir, f"samples-sft-step{estado_run['paso']:06d}.json"),
                "w", encoding="utf-8") as f:
            json.dump(muestras, f, ensure_ascii=False, indent=2)
        print(f"[checkpoint SFT] paso {estado_run['paso']} "
              f"motivo={motivo} val_media={val_media}", flush=True)

    registrar({"evento": "inicio_sesion", "fase": "sft",
               "paso": estado_run["paso"], "total_pasos": total_pasos,
               "efectivo_ejemplos": efectivo, "micro": micro,
               "accum": accum, "world": world,
               "init": estado_run["init"],
               "fecha": time.strftime("%Y-%m-%dT%H:%M:%S")})

    inicio = time.time()
    pasos_sesion = 0
    modelo.train()
    terminar = estado_run["paso"] >= total_pasos
    if terminar and es_principal:
        print(f"SFT ya completo: paso {estado_run['paso']}/{total_pasos}.",
              flush=True)

    epoca = estado_run["epoca"]
    while not terminar and epoca < epocas:
        lotes = [lote for lote in lotes_por_longitud(
            longitudes, micro, semilla, epoca=epoca) if len(lote) == micro]
        lotes = lotes[:pasos_por_epoca * accum * world]
        micro_inicio = estado_run["micro_pos"] if epoca == estado_run["epoca"] else 0
        paso_en_epoca = micro_inicio // (accum * world)
        estado_run["epoca"] = epoca
        while paso_en_epoca < pasos_por_epoca and not terminar:
            if _parar:
                guardar("señal")
                terminar = True
                break
            if args.max_minutes and \
                    (time.time() - inicio) / 60 >= args.max_minutes:
                guardar("max-minutes")
                terminar = True
                break
            if args.max_steps and pasos_sesion >= args.max_steps:
                guardar("max-steps")
                terminar = True
                break

            lr = lr_en_paso(estado_run["paso"], total_pasos, warmup,
                            cfg["learning_rate"], cfg["min_lr_ratio"])
            for grupo in optimizador.param_groups:
                grupo["lr"] = lr

            t0 = time.time()
            base = paso_en_epoca * accum * world
            lotes_paso = lotes[base:base + accum * world]
            ejemplos_paso = [i for lote in lotes_paso for i in lote]
            total_sup = sum(supervisados[i] for i in ejemplos_paso)
            lotes_locales = [lotes_paso[i]
                             for i in range(rank, len(lotes_paso), world)]
            optimizador.zero_grad(set_to_none=True)
            perdida_ponderada_local = 0.0
            for micro_i, lote_idx in enumerate(lotes_locales):
                lote = [train_ds.ejemplos[i] for i in lote_idx]
                datos = collate_sft(lote)
                x = datos["input_ids"].to(device, non_blocking=True)
                y = datos["targets"].to(device, non_blocking=True)
                n_sup = sum(supervisados[i] for i in lote_idx)
                # DDP promedia gradientes entre rangos: el factor world
                # hace que el paso sea la media global por token
                # supervisado, no la media de medias por micro-lote.
                escala = world * n_sup / max(1, total_sup)
                sincroniza = ddp and micro_i == len(lotes_locales) - 1
                contexto = (modelo_ddp.no_sync() if ddp and not sincroniza
                            else _contexto_nulo())
                with contexto:
                    with torch.autocast(device.type, dtype=torch.float16,
                                        enabled=device.type == "cuda"):
                        _, loss = modelo_ddp(x, y)
                    scaler.scale(loss * escala).backward()
                perdida_ponderada_local += loss.item() * n_sup
            scaler.unscale_(optimizador)
            grad_norm = torch.nn.utils.clip_grad_norm_(
                modelo.parameters(), cfg["grad_clip"])
            scaler.step(optimizador)
            scaler.update()

            estado_run["paso"] += 1
            pasos_sesion += 1
            paso_en_epoca += 1
            estado_run["micro_pos"] = paso_en_epoca * accum * world
            estado_run["ejemplos_vistos"] += len(ejemplos_paso)
            estado_run["tokens_vistos"] += sum(
                longitudes[i] - 1 for i in ejemplos_paso)
            estado_run["tokens_supervisados_vistos"] += total_sup
            dt = time.time() - t0

            es_fin_epoca = paso_en_epoca == pasos_por_epoca
            es_eval = (estado_run["paso"] % eval_cada == 0
                       or estado_run["paso"] == total_pasos or es_fin_epoca)
            es_log = estado_run["paso"] % log_cada == 0 or es_eval
            perdida_train = perdida_ponderada_local / max(1, total_sup)
            if ddp and es_log:
                t = torch.tensor([perdida_ponderada_local],
                                 dtype=torch.float64, device=device)
                dist.all_reduce(t)
                perdida_train = t.item() / max(1, total_sup)

            val = None
            mejor_mejora = False
            if es_eval:
                val = evaluar_sft(modelo, val_ds, device, micro,
                                  rank=rank, world=world)
                if val["media"] is not None and \
                        val["media"] < estado_run["mejor_val"]:
                    estado_run["mejor_val"] = val["media"]
                    mejor_mejora = True
            if es_log:
                registrar({
                    "fase": "sft", "paso": estado_run["paso"],
                    "epoca": epoca, "total_pasos": total_pasos,
                    "ejemplos_vistos": estado_run["ejemplos_vistos"],
                    "tokens_vistos": estado_run["tokens_vistos"],
                    "tokens_supervisados_vistos":
                        estado_run["tokens_supervisados_vistos"],
                    "perdida_train": round(perdida_train, 4),
                    "val_es": None if not val or val["es"] is None
                    else round(val["es"], 4),
                    "val_en": None if not val or val["en"] is None
                    else round(val["en"], 4),
                    "val_media": None if not val or val["media"] is None
                    else round(val["media"], 4),
                    "lr": lr, "grad_norm": float(grad_norm),
                    "segundos_paso": round(dt, 2),
                    "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
                })
                if es_principal:
                    print(f"SFT paso {estado_run['paso']}/{total_pasos} "
                          f"época {epoca} pérdida {perdida_train:.4f} "
                          f"val_es={None if not val else val['es']} "
                          f"val_en={None if not val else val['en']} "
                          f"lr {lr:.2e}", flush=True)
            if es_eval:
                guardar("eval" if not es_fin_epoca else "fin_epoca",
                        None if not val else val["media"], mejor_mejora)
            if ddp:
                dist.barrier()
        epoca += 1
        estado_run["epoca"] = epoca
        estado_run["micro_pos"] = 0

    if es_principal:
        print(f"Fin de sesión SFT: paso {estado_run['paso']}/{total_pasos}, "
              f"ejemplos {estado_run['ejemplos_vistos']}, "
              f"mejor val {estado_run['mejor_val']:.4f}", flush=True)
        if device.type == "cuda":
            print(f"Memoria GPU máxima (rango 0): "
                  f"{torch.cuda.max_memory_allocated(device) / 1e9:.2f} GB",
                  flush=True)
    if ddp:
        dist.destroy_process_group()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
