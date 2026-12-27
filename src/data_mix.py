"""Datos de entrenamiento del Modelo ROOT: binarios uint16 + mezcla.

Cada fuente es un fichero ``.bin`` de tokens uint16 (vocab 32.768 cabe de
sobra) mapeado en memoria (memmap): no se carga en RAM, el sistema operativo
trae las páginas que se leen. El mezclador elige fuente por secuencia según
los pesos de la mezcla y lee bloques contiguos desde un *offset* persistente
por fuente. Los offsets se guardan en el checkpoint, así que reanudar una
sesión continúa exactamente donde iba: ni repite ni salta datos.

Con DDP (2 GPU) todos los rangos comparten el mismo offset y el mismo RNG de
elección de fuente; cada rango lee su trozo desplazado ``rank*(seq+1)`` y el
offset avanza ``world_size*(seq+1)``. Resultado: datos disjuntos entre GPU y
reanudación exacta con un solo estado.
"""
from __future__ import annotations

import os

import numpy as np
import torch


class TokenBin:
    """Un .bin uint16 mapeado en memoria."""

    def __init__(self, path: str):
        if not os.path.exists(path):
            raise FileNotFoundError(f"No existe el binario de datos: {path}")
        self.path = path
        self.data = np.memmap(path, dtype=np.uint16, mode="r")
        if len(self.data) < 2:
            raise ValueError(f"Binario vacío o corrupto: {path}")

    def __len__(self) -> int:
        return len(self.data)

    def block(self, start: int, length: int) -> np.ndarray:
        return np.asarray(self.data[start:start + length], dtype=np.int64)


class Mixer:
    """Mezcla ponderada de fuentes con offsets persistentes.

    ``sources``: lista de dicts {name, file, weight, lang} (de la config).
    ``state_dict``/``load_state_dict`` guardan offsets + estado del RNG para
    reanudación exacta.
    """

    def __init__(self, data_dir: str, sources: list[dict], seed: int = 0):
        self.bins = {s["name"]: TokenBin(os.path.join(data_dir, s["file"]))
                     for s in sources}
        self.names = [s["name"] for s in sources]
        weights = np.array([s["weight"] for s in sources], dtype=np.float64)
        self.weights = weights / weights.sum()
        self.offsets = {name: 0 for name in self.names}
        self.epochs = {name: 0 for name in self.names}
        self.rng = np.random.default_rng(seed)

    def total_tokens(self) -> int:
        return sum(len(b) for b in self.bins.values())

    def get_batch(self, batch_size: int, seq_len: int,
                  rank: int = 0, world_size: int = 1):
        """Devuelve (x, y) int64 de forma (batch_size, seq_len); y es x
        desplazado un token. Avanza los offsets de forma determinista."""
        need = seq_len + 1
        xs = np.empty((batch_size, need), dtype=np.int64)
        elegidas = self.rng.choice(len(self.names), size=batch_size,
                                   p=self.weights)
        for i, idx in enumerate(elegidas):
            name = self.names[idx]
            binario = self.bins[name]
            start = self.offsets[name] + rank * need
            if start + need > len(binario):
                # Fin de la fuente: se rebobina (nueva época) en todos los
                # rangos a la vez, porque el offset es compartido.
                self.offsets[name] = 0
                self.epochs[name] += 1
                start = rank * need
            xs[i] = binario.block(start, need)
            self.offsets[name] += world_size * need
        x = torch.from_numpy(xs[:, :-1].copy())
        y = torch.from_numpy(xs[:, 1:].copy())
        return x, y

    def state_dict(self) -> dict:
        return {
            "offsets": dict(self.offsets),
            "epochs": dict(self.epochs),
            "rng_state": self.rng.bit_generator.state,
        }

    def load_state_dict(self, state: dict) -> None:
        self.offsets = {k: int(v) for k, v in state["offsets"].items()}
        self.epochs = {k: int(v) for k, v in state.get("epochs", {}).items()}
        self.rng.bit_generator.state = state["rng_state"]


def fixed_val_batches(path: str, seq_len: int, batch_size: int,
                      num_batches: int):
    """Lotes de validación fijos y deterministas: bloques equiespaciados por
    todo el binario, siempre los mismos. La pérdida val ES/EN es así
    comparable entre checkpoints y sesiones."""
    binario = TokenBin(path)
    need = seq_len + 1
    total_seqs = batch_size * num_batches
    max_start = len(binario) - need
    if max_start <= 0:
        raise ValueError(f"Binario de validación demasiado corto: {path}")
    starts = np.linspace(0, max_start, total_seqs).astype(np.int64)
    lotes = []
    for b in range(num_batches):
        xs = np.stack([binario.block(int(s), need)
                       for s in starts[b * batch_size:(b + 1) * batch_size]])
        lotes.append((torch.from_numpy(xs[:, :-1].copy()),
                      torch.from_numpy(xs[:, 1:].copy())))
    return lotes
