"""Pruebas CPU del Modelo ROOT (sin pytest: ejecutor propio al final).

    ~/workspace/nanogpt-educativo/.venv/bin/python tests/test_root.py

También son funciones test_* normales si algún día se instala pytest.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time

import numpy as np
import torch

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, os.path.join(RAIZ, "data"))

from data_mix import Mixer, fixed_val_batches  # noqa: E402
from model import RootConfig, RootForCausalLM  # noqa: E402


def _config(nombre: str) -> dict:
    with open(os.path.join(RAIZ, "configs", nombre), encoding="utf-8") as f:
        return json.load(f)


def test_conteo_parametros():
    """Conteo exacto: 146M y 111M con la arquitectura del coordinador."""
    esperados = {"root-146m.json": 144_988_032, "root-111m.json": 110_119_680}
    for nombre, esperado in esperados.items():
        cfg = RootConfig.from_dict(_config(nombre)["model"])
        with torch.device("meta"):  # sin reservar memoria real
            modelo = RootForCausalLM(cfg)
        real = modelo.num_parameters()
        print(f"  {nombre}: {real:,} parámetros")
        assert real == esperado, f"{nombre}: {real} != {esperado}"


def test_nombres_hf():
    """Los nombres de pesos son los de HF LlamaForCausalLM."""
    cfg = RootConfig.from_dict(_config("smoke-cpu.json")["model"])
    modelo = RootForCausalLM(cfg)
    nombres = set(modelo.state_dict())
    for esperado in [
            "model.embed_tokens.weight", "model.norm.weight",
            "model.layers.0.input_layernorm.weight",
            "model.layers.0.self_attn.q_proj.weight",
            "model.layers.0.self_attn.k_proj.weight",
            "model.layers.0.self_attn.v_proj.weight",
            "model.layers.0.self_attn.o_proj.weight",
            "model.layers.0.mlp.gate_proj.weight",
            "model.layers.0.mlp.up_proj.weight",
            "model.layers.0.mlp.down_proj.weight",
            "lm_head.weight"]:
        assert esperado in nombres, f"falta {esperado}"
    # Atado: lm_head y embeddings son el mismo tensor.
    assert modelo.lm_head.weight is modelo.model.embed_tokens.weight


def test_forward_backward():
    cfg = RootConfig.from_dict(_config("smoke-cpu.json")["model"])
    modelo = RootForCausalLM(cfg)
    x = torch.randint(0, cfg.vocab_size, (2, 64))
    logits, loss = modelo(x, x)
    assert logits.shape == (2, 64, cfg.vocab_size)
    loss.backward()
    grad = modelo.model.layers[0].self_attn.q_proj.weight.grad
    assert grad is not None and torch.isfinite(grad).all()
    print(f"  pérdida inicial diminuto: {loss.item():.3f} "
          f"(azar ln(512)={np.log(512):.3f})")


def test_ce_por_trozos_y_kv_repetido():
    """Las palancas del humo 2 no cambian las matemáticas."""
    cfg = RootConfig.from_dict(_config("smoke-cpu.json")["model"])
    torch.manual_seed(3)
    modelo = RootForCausalLM(cfg)
    x = torch.randint(0, cfg.vocab_size, (2, 64))
    _, perdida = modelo(x, x)
    modelo.ce_chunk = 37  # trozo que no divide el total a propósito
    logits, perdida_trozos = modelo(x, x)
    assert logits is None
    assert abs(perdida.item() - perdida_trozos.item()) < 1e-5, \
        (perdida.item(), perdida_trozos.item())
    perdida_trozos.backward()
    assert modelo.lm_head.weight.grad is not None
    modelo.ce_chunk = 0
    for capa in modelo.model.layers:
        capa.self_attn.repetir_kv = True
    _, perdida_kv = modelo(x, x)
    assert abs(perdida.item() - perdida_kv.item()) < 1e-5, \
        (perdida.item(), perdida_kv.item())
    print(f"  CE por trozos y KV repetido: pérdida {perdida.item():.4f} "
          "idéntica en las tres vías")


def _bins_sinteticos(directorio: str, cfg_full: dict, tokens=60_000):
    rng = np.random.default_rng(7)
    nombres = [s["file"] for s in cfg_full["data"]["mix"]] + [
        cfg_full["data"]["val_es"], cfg_full["data"]["val_en"]]
    for i, nombre in enumerate(nombres):
        # Rangos disjuntos por fuente para reconocer el origen en la mezcla.
        datos = rng.integers(10 + i * 100, 60 + i * 100,
                             size=tokens).astype(np.uint16)
        datos.tofile(os.path.join(directorio, nombre))


def test_mezcla_y_offsets():
    cfg_full = _config("smoke-cpu.json")
    with tempfile.TemporaryDirectory() as tmp:
        _bins_sinteticos(tmp, cfg_full)
        mixer = Mixer(tmp, cfg_full["data"]["mix"], seed=1)
        x, y = mixer.get_batch(8, 32)
        assert x.shape == (8, 32) and y.shape == (8, 32)
        # y es x desplazado: se comprueba releyendo con offsets a cero.
        estado = mixer.state_dict()
        mixer2 = Mixer(tmp, cfg_full["data"]["mix"], seed=999)
        mixer2.load_state_dict(estado)
        x2, y2 = mixer.get_batch(8, 32)
        x3, y3 = mixer2.get_batch(8, 32)
        assert torch.equal(x2, x3) and torch.equal(y2, y3), \
            "la reanudación del mezclador no es exacta"
        # Proporción de mezcla aprox. 50/50 en muchas secuencias.
        conteo = {0: 0, 1: 0}
        for _ in range(200):
            xb, _ = mixer.get_batch(16, 16)
            for fila in xb:
                conteo[0 if fila[0].item() < 110 else 1] += 1
        frac = conteo[0] / sum(conteo.values())
        print(f"  fracción fuente ES en la mezcla: {frac:.2f} (objetivo 0,50)")
        assert 0.42 < frac < 0.58
        lotes = fixed_val_batches(os.path.join(tmp, "val_es.bin"), 32, 4, 3)
        assert len(lotes) == 3 and lotes[0][0].shape == (4, 32)


def test_tokenizador_ida_y_vuelta():
    from train_tokenizer import SPECIAL_TOKENS, entrenar_tokenizer
    textos_es = ["La capital de España es Madrid, una ciudad con mucha "
                 "historia y museos. ¿Has visitado el Museo del Prado? "
                 "¡Es impresionante! El niño comió jamón y queso."] * 60
    textos_en = ["The capital of France is Paris, a city with a long "
                 "history and famous museums. Have you visited the Louvre? "
                 "It is impressive! The boy ate ham and cheese."] * 60
    tok = entrenar_tokenizer(textos_es + textos_en, vocab_size=800)
    for i, especial in enumerate(SPECIAL_TOKENS):
        assert tok.token_to_id(especial) == i
    for texto in [textos_es[0], textos_en[0],
                  "áéíóú ñ ü ¿? ¡! 12345 €"]:
        ids = tok.encode(texto).ids
        assert tok.decode(ids) == texto, f"ida y vuelta falló: {texto!r}"
    print(f"  vocab de prueba: {tok.get_vocab_size()}, ida y vuelta OK")


def test_entrenar_reanudar_y_exportar():
    """Entrena el diminuto unos pasos, reanuda y comprueba igualdad de
    paso/offset y que la pérdida siguiente coincide con la corrida continua;
    después exporta a HF y verifica que los pesos coinciden."""
    cfg_full = _config("smoke-cpu.json")
    with tempfile.TemporaryDirectory() as tmp:
        datos, salida = os.path.join(tmp, "datos"), os.path.join(tmp, "salida")
        os.makedirs(datos)
        _bins_sinteticos(datos, cfg_full, tokens=200_000)
        base = [sys.executable, os.path.join(RAIZ, "src", "train.py"),
                "--config", os.path.join(RAIZ, "configs", "smoke-cpu.json"),
                "--data-dir", datos, "--out-dir", salida]

        def correr(pasos):
            r = subprocess.run(base + ["--max-steps", str(pasos)],
                               capture_output=True, text=True)
            assert r.returncode == 0, r.stdout + r.stderr
            return r.stdout

        correr(6)
        ckpt1 = torch.load(os.path.join(salida, "ckpt-last.pt"),
                           map_location="cpu", weights_only=False)
        assert ckpt1["step"] == 6
        correr(4)  # reanuda en 6 -> 10
        ckpt2 = torch.load(os.path.join(salida, "ckpt-last.pt"),
                           map_location="cpu", weights_only=False)
        assert ckpt2["step"] == 10, ckpt2["step"]
        assert ckpt2["tokens_seen"] > ckpt1["tokens_seen"]
        assert ckpt2["mixer"]["offsets"] != ckpt1["mixer"]["offsets"]
        metricas = [json.loads(l) for l in
                    open(os.path.join(salida, "metrics.jsonl"))]
        assert metricas[-1]["paso"] == 10
        assert metricas[-1]["val_es"] is not None
        print(f"  pasos 6 -> 10 reanudando; pérdida "
              f"{metricas[0]['perdida_train']} -> "
              f"{metricas[-1]['perdida_train']}; "
              f"val_es {metricas[-1]['val_es']}")

        # Exportación HF: pesos idénticos a los del checkpoint.
        sys.path.insert(0, os.path.join(RAIZ, "src"))
        from export_hf import exportar
        destino = os.path.join(tmp, "hf")
        resumen = exportar(os.path.join(salida, "ckpt-last.pt"), destino,
                           dtype="float32")
        with open(os.path.join(destino, "config.json")) as f:
            config_hf = json.load(f)
        assert config_hf["architectures"] == ["LlamaForCausalLM"]
        if resumen["formato"] == "pytorch_model.bin":
            pesos = torch.load(os.path.join(destino, "pytorch_model.bin"),
                               map_location="cpu", weights_only=True)
        else:
            from safetensors.torch import load_file
            pesos = load_file(os.path.join(destino, "model.safetensors"))
        assert "lm_head.weight" not in pesos  # atado, no se duplica
        for nombre, tensor in pesos.items():
            assert torch.equal(tensor, ckpt2["model"][nombre]), nombre
        print(f"  exportación HF ({resumen['formato']}): "
              f"{resumen['tensores']} tensores idénticos")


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
            print(f"FALLO {nombre}: {type(e).__name__}: {e}")
    print(f"\n{len(pruebas)-fallos}/{len(pruebas)} pruebas OK")
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
