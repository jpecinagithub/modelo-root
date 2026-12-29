"""Pruebas CPU del SFT de Modelo ROOT (sin pytest: ejecutor propio).

    ~/workspace/nanogpt-educativo/.venv/bin/python tests/test_sft.py

Usa el tokenizador definitivo real (verificado por hash) para la
plantilla/labels, datos sintéticos pequeños para los filtros y un
checkpoint diminuto generado con la config smoke para --init-from y la
reanudación exacta. Nunca el checkpoint real de 1,74 GB ni descargas.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time

import torch

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from model import RootConfig, RootForCausalLM  # noqa: E402
import sft_data  # noqa: E402
from sft_data import (  # noqa: E402
    CHAT_SYSTEM, HASH_TOKENIZADOR_ESPERADO, cargar_tokenizador,
    codificar_conversacion, collate_sft, filtrar_aya, ids_prompt,
    lotes_por_longitud, preparar, recortar_ingles, reconstruir_oasst2,
    renderizar_conversacion, renderizar_prompt,
    verificar_hash_tokenizador)

RUTA_TOK = os.path.join(RAIZ, "server", "data", "tokenizer.json")
_tok = None


def tok():
    global _tok
    if _tok is None:
        _tok = cargar_tokenizador(RUTA_TOK)
    return _tok


def _config(nombre: str) -> dict:
    with open(os.path.join(RAIZ, "configs", nombre), encoding="utf-8") as f:
        return json.load(f)


def test_hash_tokenizador():
    real = verificar_hash_tokenizador(RUTA_TOK)
    assert real == HASH_TOKENIZADOR_ESPERADO, real
    with tempfile.TemporaryDirectory() as tmp:
        falso = os.path.join(tmp, "tokenizer.json")
        with open(RUTA_TOK, "rb") as f:
            datos = f.read()
        with open(falso, "wb") as f:
            f.write(datos + b" ")
        try:
            verificar_hash_tokenizador(falso)
        except ValueError:
            pass
        else:
            raise AssertionError("un tokenizador alterado debe abortar")
    print(f"  sha256 definitivo OK ({real[:12]}…); alterado rechazado")


def test_plantilla_byte_a_byte():
    """Igual que render_chat_prompt del servidor tras <|end|> ->
    <|endoftext|>, con los CHAT_SYSTEM exactos."""
    assert CHAT_SYSTEM["es"] == (
        "Eres ROOT, un modelo de lenguaje bilingüe español-inglés de unos "
        "145 millones de parámetros, entrenado desde cero. Responde en "
        "español, con claridad y brevedad. Si no sabes algo, dilo.")
    assert CHAT_SYSTEM["en"] == (
        "You are ROOT, a bilingual Spanish-English language model of about "
        "145 million parameters, trained from scratch. Answer in English, "
        "clearly and briefly. If you do not know something, say so.")
    historial = [{"role": "user", "content": "Hola, ¿qué eres?"}]
    esperado_prompt = (
        "<|system|>\n" + CHAT_SYSTEM["es"] + "\n<|endoftext|>\n"
        "<|user|>\nHola, ¿qué eres?\n<|endoftext|>\n"
        "<|assistant|>\n")
    assert renderizar_prompt(historial, "es") == esperado_prompt
    completo = historial + [{"role": "assistant",
                             "content": "Soy ROOT, un modelo pequeño."}]
    esperado = esperado_prompt + "Soy ROOT, un modelo pequeño.\n<|endoftext|>"
    assert renderizar_conversacion(completo, "es") == esperado
    assert "<|end|>" not in esperado
    # Los ids del prompt empiezan por system y acaban en assistant+\n.
    ids = ids_prompt(historial, "es", tok())
    assert ids[0] == 1 and ids[-2:] == [3, 203], ids
    print("  plantilla ES byte a byte OK; prompt acaba en [3, 203]")


def test_labels_exactos_y_prefijo():
    casos = [
        ("es", [{"role": "user", "content": "Hola, ¿qué eres?"},
                {"role": "assistant",
                 "content": "Soy ROOT, un modelo bilingüe pequeño."}]),
        ("en", [{"role": "user", "content": "What is a token?\nExplain it."},
                {"role": "assistant",
                 "content": "A token is a piece of text."},
                {"role": "user", "content": "And why pieces?"},
                {"role": "assistant",
                 "content": "Because pieces repeat across words."}]),
    ]
    for lang, mensajes in casos:
        cod = codificar_conversacion(mensajes, lang, tok())
        ids, labels = cod["input_ids"], cod["labels"]
        assert len(ids) == len(labels)
        assert ids[-1] == 0 and labels[-1] == 0  # fin supervisado
        # Supervisado = contenido assistant + \n (203) + fin (0), por turno.
        esperado_sup = []
        for m in mensajes:
            if m["role"] == "assistant":
                esperado_sup += tok().encode(m["content"]).ids + [203, 0]
        supervisados = [i for i, l in zip(ids, labels) if l != -100]
        assert supervisados == esperado_sup, (supervisados, esperado_sup)
        assert all(l == i for i, l in zip(ids, labels) if l != -100)
        # Invariante prefijo: ids(prompt con historial) ⊂ ids(completo)
        # y todo el prompt enmascarado.
        prompt = ids_prompt(mensajes[:-1], lang, tok())
        assert ids[:len(prompt)] == prompt
        if len(mensajes) == 2:
            # Un turno: todo el prompt enmascarado. En multiturno el
            # prompt contiene assistant anteriores, que sí se supervisan.
            assert all(l == -100 for l in labels[:len(prompt)])
        # Marcas de rol nunca supervisadas.
        for i, l in zip(ids, labels):
            if i in (1, 2, 3):
                assert l == -100
    # Descarte por longitud: no se recorta, se devuelve None.
    largo = [{"role": "user", "content": "palabra " * 600},
             {"role": "assistant", "content": "respuesta " * 600}]
    assert codificar_conversacion(largo, "es", tok(), max_tokens=1024) is None
    print("  labels exactos (prompt -100, fin supervisado, multiturno) "
          "y prefijo OK")


def test_ce_por_trozos_con_mascaras():
    cfg = RootConfig.from_dict(_config("smoke-cpu.json")["model"])
    torch.manual_seed(11)
    modelo = RootForCausalLM(cfg)
    x = torch.randint(0, cfg.vocab_size, (2, 64))
    y = x.clone()
    y[:, :40] = -100          # prompt enmascarado, como en SFT
    y[0, 50:] = -100
    _, perdida = modelo(x, y)
    modelo.ce_chunk = 37      # trozo que no divide el total
    logits, perdida_trozos = modelo(x, y)
    assert logits is None
    assert abs(perdida.item() - perdida_trozos.item()) < 1e-5, \
        (perdida.item(), perdida_trozos.item())
    perdida_trozos.backward()
    assert modelo.lm_head.weight.grad is not None
    print(f"  CE trozos ≡ CE normal con máscaras: {perdida.item():.4f}")


def test_padding_derecho_y_lotes():
    ejemplos = [
        {"input_ids": [1, 10, 11, 3, 12, 0],
         "labels": [-100, -100, -100, -100, 12, 0], "lang": "es"},
        {"input_ids": [1, 10, 3, 12, 13, 203, 0],
         "labels": [-100, -100, -100, 12, 13, 203, 0], "lang": "en"},
    ]
    lote = collate_sft(ejemplos)
    x, y = lote["input_ids"], lote["targets"]
    assert x.shape == y.shape == (2, 6)
    # Desplazado: targets = labels[1:]; padding derecho pad=4 / -100.
    assert x[0].tolist() == [1, 10, 11, 3, 12, 4], x[0].tolist()
    assert y[0].tolist() == [-100, -100, -100, 12, 0, -100], y[0].tolist()
    assert lote["lengths"].tolist() == [5, 6]
    # Agrupación por longitud determinista por (semilla, época).
    longitudes = [10, 200, 12, 190, 11, 205, 13, 195]
    a = lotes_por_longitud(longitudes, 2, semilla=5, epoca=0)
    b = lotes_por_longitud(longitudes, 2, semilla=5, epoca=0)
    assert a == b
    assert sorted(i for lote_ in a for i in lote_) == list(range(8))
    for lote_ in a:  # cortos con cortos y largos con largos
        ls = [longitudes[i] for i in lote_]
        assert max(ls) - min(ls) < 30, ls
    print("  padding derecho (pad 4 / -100) y lotes por longitud OK")


def _msg(mid, padre, rol, texto, lang="es", rank=None, **extra):
    m = {"message_id": mid, "parent_id": padre, "message_tree_id": "t1",
         "role": rol, "text": texto, "lang": lang, "rank": rank,
         "deleted": False, "review_result": True, "synthetic": False,
         "detoxify": {"toxicity": 0.01}}
    m.update(extra)
    return m


def test_filtros_oasst_aya_y_pipeline():
    mensajes = [
        _msg("r1", None, "prompter", "¿Qué es un token?"),
        _msg("a-mala", "r1", "assistant", "Respuesta peor.", rank=1),
        _msg("a-buena", "r1", "assistant", "Un trozo de texto.", rank=0),
        _msg("u2", "a-buena", "prompter", "¿Y por qué trozos?"),
        _msg("a2", "u2", "assistant", "Porque se repiten.", rank=0),
        # Árbol tóxico: se corta la rama y no queda conversación útil.
        _msg("r2", None, "prompter", "Pregunta dos válida"),
        _msg("a-tox", "r2", "assistant", "Respuesta tóxica.", rank=0,
             detoxify={"toxicity": 0.99}),
        # Árbol sintético / borrado / idioma no soportado.
        _msg("r3", None, "prompter", "Pregunta tres", synthetic=True),
        _msg("a3", "r3", "assistant", "Respuesta.", rank=0),
        _msg("r4", None, "prompter", "Question four", lang="fr"),
        _msg("a4", "r4", "assistant", "Réponse.", lang="fr", rank=0),
        _msg("r5", None, "prompter", "Hello, what are you?", lang="en"),
        _msg("a5", "r5", "assistant", "I am ROOT.", lang="en", rank=0,
             review_result=False),
    ]
    ejemplos, stats = reconstruir_oasst2(mensajes)
    assert len(ejemplos) == 1, (ejemplos, stats)
    contenidos = [m["content"] for m in ejemplos[0]["messages"]]
    assert contenidos == ["¿Qué es un token?", "Un trozo de texto.",
                          "¿Y por qué trozos?", "Porque se repiten."], contenidos

    filas_aya = [
        {"inputs": "Traduce hola", "targets": "Hello", "language_code": "spa"},
        {"inputs": "Say hello", "targets": "Hello", "language_code": "eng"},
        {"inputs": "Bonjour", "targets": "Hello", "language_code": "fra"},
        {"inputs": "Igual", "targets": "Igual", "language_code": "spa"},
        {"inputs": "", "targets": "Nada", "language_code": "eng"},
    ]
    aya, _ = filtrar_aya(filas_aya, max_por_idioma=10)
    assert sorted(e["lang"] for e in aya) == ["en", "es"], aya

    # Suelo de español: 3 ES + 10 EN -> EN recortado a 4 (ES = 3/7 ≈ 43 %;
    # con suelo 40 % el máximo EN es floor(1,5*3)=4). Identidad intacta.
    mezcla = ([{"lang": "es", "source": "aya"}] * 3
              + [{"lang": "en", "source": "aya"}] * 9
              + [{"lang": "en", "source": "identidad"}])
    recortada, fuera = recortar_ingles(mezcla, semilla=1)
    assert fuera == 6 and len(recortada) == 7
    assert any(e["source"] == "identidad" for e in recortada)

    # Pipeline completo con texto sintético: identidad a train, split y
    # conteos del manifiesto.
    texto = []
    for i in range(40):
        lang = "es" if i % 2 == 0 else "en"
        texto.append({"lang": lang, "source": "aya", "messages": [
            {"role": "user", "content": f"Pregunta número {i} de prueba"},
            {"role": "assistant",
             "content": f"Respuesta número {i} con algo de texto."}]})
    texto.append({"lang": "es", "source": "identidad", "messages": [
        {"role": "user", "content": "¿Qué eres?"},
        {"role": "assistant", "content": "Soy ROOT."}]})
    train, val, stats_p = preparar(texto, tok(), val_total=800, semilla=3)
    assert len(train) + len(val) == 41
    assert any(e["source"] == "identidad" for e in train)
    assert all(e["source"] != "identidad" for e in val)
    assert stats_p["train"]["tokens"] > 0
    assert stats_p["train"]["tokens_supervisados"] > 0
    assert set(stats_p["train"]["por_idioma"]) == {"es", "en"}
    print(f"  OASST2 rank=0/filtros, Aya, suelo ES y pipeline OK "
          f"(train {len(train)} val {len(val)})")


def test_config_sft():
    base = _config("root-146m.json")
    sft = _config("root-sft.json")
    assert sft["model"] == base["model"]
    t = sft["train"]
    assert t["learning_rate"] == 5e-5 and t["epochs"] == 2
    assert t["micro_batch_size"] * t["grad_accum"] * 2 == 64
    assert t["effective_batch_examples"] == 64
    assert t["warmup_ratio"] == 0.03 and t["min_lr_ratio"] == 0.1
    assert t["eval_every_steps"] == 50
    print("  configs/root-sft.json: model idéntico, hiperparámetros §3 OK")


def _ejemplo_sintetico(i: int, lang: str) -> dict:
    """Ids < 512 (vocab smoke) con la forma de la plantilla real."""
    usuario = [20 + ((i * 7 + j) % 100) for j in range(4 + i % 5)]
    respuesta = [150 + ((i * 11 + j) % 100) for j in range(5 + i % 4)]
    ids = ([1, 203, 30, 31, 0, 203, 2, 203] + usuario + [203, 0, 203, 3, 203]
           + respuesta + [203, 0])
    labels = [-100] * (len(ids) - len(respuesta) - 2) + respuesta + [203, 0]
    return {"input_ids": ids, "labels": labels, "lang": lang,
            "source": "sintetico", "n_tokens": len(ids),
            "n_supervisados": len(respuesta) + 2}


def test_init_from_y_reanudacion_exacta():
    cfg_full = _config("smoke-cpu.json")
    cfg_full["train"] = {
        "learning_rate": 5e-5, "min_lr_ratio": 0.1, "warmup_ratio": 0.03,
        "epochs": 1, "micro_batch_size": 2, "grad_accum": 1,
        "effective_batch_examples": 2, "beta1": 0.9, "beta2": 0.95,
        "weight_decay": 0.0, "grad_clip": 1.0, "eval_every_steps": 2,
        "log_every_steps": 1, "seed": 4242, "max_len": 256}
    with tempfile.TemporaryDirectory() as tmp:
        datos = os.path.join(tmp, "datos")
        os.makedirs(datos)
        for nombre, n in (("sft_train.jsonl", 32), ("sft_val.jsonl", 8)):
            with open(os.path.join(datos, nombre), "w") as f:
                for i in range(n):
                    e = _ejemplo_sintetico(i, "es" if i % 2 == 0 else "en")
                    f.write(json.dumps(e) + "\n")
        ruta_cfg = os.path.join(tmp, "config.json")
        with open(ruta_cfg, "w") as f:
            json.dump(cfg_full, f)
        # Checkpoint base diminuto con paso/optimizador «viejos»: el SFT
        # debe ignorarlos y arrancar de cero.
        torch.manual_seed(999)
        modelo_base = RootForCausalLM(
            RootConfig.from_dict(cfg_full["model"]))
        ruta_base = os.path.join(tmp, "ckpt-base.pt")
        torch.save({"model": modelo_base.state_dict(),
                    "optimizer": {"state": {}, "param_groups": []},
                    "step": 999, "tokens_seen": 123456,
                    "config": cfg_full}, ruta_base)
        # Variante state_dict pelado bajo clave, vía lector lista blanca.
        from train_sft import cargar_pesos_base
        ruta_sd = os.path.join(tmp, "ckpt-sd.pt")
        torch.save({"state_dict": modelo_base.state_dict()}, ruta_sd)
        copia = RootForCausalLM(RootConfig.from_dict(cfg_full["model"]))
        cargar_pesos_base(copia, ruta_sd)
        assert torch.equal(copia.model.embed_tokens.weight,
                           modelo_base.model.embed_tokens.weight)

        def correr(out_dir, pasos, extra):
            env = {k: v for k, v in os.environ.items()
                   if k not in ("RANK", "WORLD_SIZE", "LOCAL_RANK")}
            cmd = [sys.executable, os.path.join(RAIZ, "src", "train_sft.py"),
                   "--config", ruta_cfg, "--data-dir", datos,
                   "--out-dir", out_dir, "--micro-batch", "2",
                   "--grad-accum", "1", "--ce-chunk", "37",
                   "--tokenizer", RUTA_TOK,
                   "--max-steps", str(pasos)] + extra
            r = subprocess.run(cmd, capture_output=True, text=True, env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            return r.stdout

        # Continua: 4 pasos de una vez.
        out_cont = os.path.join(tmp, "cont")
        correr(out_cont, 4, ["--init-from", ruta_base, "--resume", "no"])
        # Interrumpida: 2 + reanudar 2 (sin --init-from la segunda vez).
        out_int = os.path.join(tmp, "int")
        correr(out_int, 2, ["--init-from", ruta_base, "--resume", "no"])
        ckpt2 = torch.load(os.path.join(out_int, "ckpt-last.pt"),
                           map_location="cpu", weights_only=False)
        assert ckpt2["fase"] == "sft" and ckpt2["paso"] == 2, ckpt2["paso"]
        assert ckpt2["init"]["base_step"] == 999  # metadato, no paso SFT
        assert ckpt2["ejemplos_vistos"] == 4
        pasos_opt = [float(s["step"]) for s in
                     ckpt2["optimizer"]["state"].values() if "step" in s]
        assert pasos_opt and max(pasos_opt) == 2, pasos_opt
        correr(out_int, 2, ["--resume", "auto", "--expect-resume"])

        ckpt_cont = torch.load(os.path.join(out_cont, "ckpt-last.pt"),
                               map_location="cpu", weights_only=False)
        ckpt_int = torch.load(os.path.join(out_int, "ckpt-last.pt"),
                              map_location="cpu", weights_only=False)
        assert ckpt_cont["paso"] == ckpt_int["paso"] == 4
        assert ckpt_cont["ejemplos_vistos"] == ckpt_int["ejemplos_vistos"]
        assert ckpt_cont["tokens_vistos"] == ckpt_int["tokens_vistos"]
        for nombre, tensor in ckpt_cont["model"].items():
            assert torch.equal(tensor, ckpt_int["model"][nombre]), nombre
        for clave in ("exp_avg", "exp_avg_sq"):
            for pid, estado in ckpt_cont["optimizer"]["state"].items():
                assert torch.equal(
                    estado[clave],
                    ckpt_int["optimizer"]["state"][pid][clave]), (pid, clave)
        assert os.path.exists(os.path.join(out_int, "ckpt-best.pt"))
        metricas = [json.loads(l) for l in open(
            os.path.join(out_int, "metrics-sft.jsonl"))]
        con_val = [m for m in metricas if m.get("val_es") is not None]
        assert con_val and con_val[-1]["val_en"] is not None, metricas
        print(f"  init-from resetea (base 999 -> SFT paso 2, optimizador "
              f"nuevo); 2+2 reanudado ≡ 4 continuo, pesos y optimizador "
              f"idénticos; val_es {con_val[-1]['val_es']} "
              f"val_en {con_val[-1]['val_en']}")


def test_cli_ayuda():
    for script, claves in (("sft_data.py", ("--out-dir", "--tokenizer",
                                            "--limite")),
                           ("train_sft.py", ("--config", "--data-dir",
                                             "--out-dir", "--init-from",
                                             "--resume", "--max-minutes",
                                             "--micro-batch", "--grad-accum",
                                             "--ce-chunk", "--compile",
                                             "--tokenizer"))):
        r = subprocess.run(
            [sys.executable, os.path.join(RAIZ, "src", script), "--help"],
            capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        for clave in claves:
            assert clave in r.stdout, (script, clave)
    print("  CLI --help de sft_data.py y train_sft.py OK")


def main() -> int:
    pruebas = [(n, f) for n, f in sorted(globals().items())
               if n.startswith("test_") and callable(f)]
    fallos = 0
    for nombre, funcion in pruebas:
        t0 = time.time()
        try:
            funcion()
            print(f"OK   {nombre} ({time.time()-t0:.1f} s)")
        except Exception as e:  # noqa: BLE001
            fallos += 1
            import traceback
            traceback.print_exc()
            print(f"FALLO {nombre}: {type(e).__name__}: {e}")
    print(f"\n{len(pruebas)-fallos}/{len(pruebas)} pruebas OK")
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
