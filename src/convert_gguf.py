"""Convierte un checkpoint de Modelo ROOT a GGUF para llama.cpp.

Sin torch ni transformers: el checkpoint de train.py es un zip de PyTorch
(data.pkl + storages crudos en data/N). Aquí se lee con un Unpickler de
lista blanca (solo se aceptan las funciones de reconstrucción de tensores
de torch y tipos básicos; cualquier otra clase aborta) y los pesos se
interpretan como arrays numpy float32. Nada del checkpoint se ejecuta.

Uso:
    pip install gguf numpy
    python src/convert_gguf.py \
        --checkpoint respaldo-ckpt-final.pt \
        --tokenizer server/data/tokenizer.json \
        --out modelo-root-Q8_0.gguf --quant Q8_0

Cuantización: la dimensión 896 (y el MLP 2.688) no son múltiplos de 256,
así que los K-quants (Q4_K_M y familia, bloque 256) no caben en casi
ningún tensor. Q8_0 (bloque 32) es casi sin pérdida y el fichero queda
en ~154 MB; Q4_0 es la alternativa de 4 bits comparable.

RoPE: el modelo se entrenó con el estilo HF (rotate_half, pares
mitad/mitad); llama.cpp usa pares entrelazados, así que q_proj y k_proj
se permutan igual que hace convert_hf_to_gguf.py para Llama.
"""
from __future__ import annotations

import argparse
import io
import json
import pickle
import zipfile

import numpy as np

# ---------------------------------------------------------------------------
# Lectura segura del checkpoint (zip de PyTorch) sin ejecutar su pickle
# ---------------------------------------------------------------------------

_DTYPES = {
    "FloatStorage": np.float32,
    "HalfStorage": np.float16,
    "BFloat16Storage": np.uint16,  # se convierte a float32 al leer
    "LongStorage": np.int64,
    "IntStorage": np.int32,
    "ShortStorage": np.int16,
    "CharStorage": np.int8,
    "ByteStorage": np.uint8,
    "BoolStorage": np.bool_,
    "DoubleStorage": np.float64,
}


class _Storage:
    """Referencia a un storage crudo dentro del zip (data/<clave>)."""

    def __init__(self, dtype, key, numel):
        self.dtype, self.key, self.numel = dtype, key, numel


class _TensorRef:
    def __init__(self, storage, offset, size, stride):
        self.storage, self.offset = storage, offset
        self.size, self.stride = tuple(size), tuple(stride) if stride else None


def _rebuild_tensor_v2(storage, offset, size, stride, *args, **kwargs):
    return _TensorRef(storage, offset, size, stride)


def _rebuild_parameter(data, *args, **kwargs):
    return data


def _rebuild_meta_tensor_no_storage(*args, **kwargs):
    raise ValueError("tensor meta sin storage en el checkpoint")


class _DictConAtributos(dict):
    """OrderedDict de torch: dict normal pero admite __dict__ (BUILD).

    El state_dict de PyTorch es un OrderedDict con atributo _metadata;
    mapearlo a dict a secas rompe el BUILD del pickle. Esta subclase
    solo guarda pares clave/valor y atributos inertes.
    """


class _Inerte:
    """Marcador inerte para estado que no necesitamos (RNG de numpy).

    Captura argumentos sin ejecutar nada del checkpoint; el conversor
    solo usa model/config/step, así que estos objetos se descartan.
    """

    def __init__(self, *args, **kwargs):
        self.args, self.kwargs = args, kwargs

    def __call__(self, *args, **kwargs):
        return _Inerte(*args, **kwargs)

    def __setstate__(self, estado):
        self.estado = estado


def _inerte(*args, **kwargs):
    return _Inerte(*args, **kwargs)


class _UnpicklerSeguro(pickle.Unpickler):
    """Solo funciones conocidas de reconstrucción; el resto aborta."""

    _PERMITIDAS = {
        ("torch._utils", "_rebuild_tensor_v2"): _rebuild_tensor_v2,
        ("torch._utils", "_rebuild_tensor"): _rebuild_tensor_v2,
        ("torch._utils", "_rebuild_parameter"): _rebuild_parameter,
        ("torch._utils", "_rebuild_parameter_with_state"): _rebuild_parameter,
        ("torch._utils", "_rebuild_meta_tensor_no_storage"):
            _rebuild_meta_tensor_no_storage,
        ("collections", "OrderedDict"): _DictConAtributos,
        # Estado RNG / metadatos numpy: marcadores inertes, nunca se
        # instancian clases reales ni se ejecuta código del fichero.
        ("numpy", "dtype"): _inerte,
        ("numpy", "ndarray"): _inerte,
        ("numpy._core.multiarray", "_reconstruct"): _inerte,
        ("numpy.core.multiarray", "_reconstruct"): _inerte,
        ("_codecs", "encode"): _inerte,
    }

    def find_class(self, module, name):
        fn = self._PERMITIDAS.get((module, name))
        if fn is None:
            raise pickle.UnpicklingError(
                f"clase no permitida en el checkpoint: {module}.{name}")
        return fn

    def persistent_load(self, pid):
        # pid de torch: ('storage', tipo_storage, clave, 'cpu', numel)
        if not (isinstance(pid, tuple) and len(pid) == 5
                and pid[0] == "storage"):
            raise pickle.UnpicklingError(f"persistent_id inesperado: {pid!r}")
        _, tipo, clave, _device, numel = pid
        nombre = tipo.__name__ if hasattr(tipo, "__name__") else str(tipo)
        # tipo llega como clase torch.*Storage vía find_class... pero no
        # está en la lista blanca: torch lo serializa como referencia a la
        # clase; ver _find_storage_class abajo.
        dtype = _DTYPES.get(nombre)
        if dtype is None:
            raise pickle.UnpicklingError(f"storage no soportado: {nombre}")
        return _Storage(dtype, str(clave), int(numel))


class _ClaseStorage:
    """Marcador para las clases torch.*Storage citadas en el pickle."""

    def __init__(self, nombre):
        self.__name__ = nombre


# Las clases de storage aparecen como GLOBAL en el pickle; se aceptan solo
# como marcadores con nombre, nunca se instancian ni se ejecutan.
_orig_find_class = _UnpicklerSeguro.find_class


def _find_class_con_storages(self, module, name):
    if module == "torch" and name in _DTYPES:
        return _ClaseStorage(name)
    if module == "torch.torch_version" and name == "TorchVersion":
        return str
    return _orig_find_class(self, module, name)


_UnpicklerSeguro.find_class = _find_class_con_storages


def leer_checkpoint(ruta: str) -> dict:
    """Devuelve el dict del checkpoint con tensores como arrays numpy."""
    with zipfile.ZipFile(ruta) as z:
        nombres = z.namelist()
        pkl = [n for n in nombres if n.endswith("data.pkl")]
        if len(pkl) != 1:
            raise ValueError(f"data.pkl no encontrado en {ruta}: {nombres[:5]}")
        prefijo = pkl[0][: -len("data.pkl")]
        crudo = z.read(pkl[0])
        storages = {}

        def cargar_storage(st: _Storage) -> np.ndarray:
            if st.key not in storages:
                datos = z.read(f"{prefijo}data/{st.key}")
                arr = np.frombuffer(datos, dtype=st.dtype)
                if arr.size < st.numel:
                    raise ValueError(
                        f"storage {st.key} truncado: {arr.size} < {st.numel}")
                storages[st.key] = arr[: st.numel]
            return storages[st.key]

        obj = _UnpicklerSeguro(io.BytesIO(crudo)).load()

        def materializar(x):
            if isinstance(x, _TensorRef):
                base = cargar_storage(x.storage)
                if x.storage.dtype == np.uint16:  # bfloat16 -> float32
                    base = (base.astype(np.uint32) << 16).view(np.float32)
                plano = base[x.offset:]
                if x.stride is None or x.stride == _stride_contiguo(x.size):
                    return plano[: int(np.prod(x.size))].reshape(x.size).copy()
                vista = np.lib.stride_tricks.as_strided(
                    plano, shape=x.size,
                    strides=tuple(s * plano.itemsize for s in x.stride))
                return np.array(vista)
            if isinstance(x, dict):
                return {k: materializar(v) for k, v in x.items()}
            if isinstance(x, (list, tuple)):
                return type(x)(materializar(v) for v in x)
            return x

        return materializar(obj)


def _stride_contiguo(size) -> tuple:
    stride, acc = [], 1
    for dim in reversed(size):
        stride.append(acc)
        acc *= dim
    return tuple(reversed(stride))


# ---------------------------------------------------------------------------
# Conversión a GGUF
# ---------------------------------------------------------------------------

def permutar_qk(peso: np.ndarray, n_cabezas: int) -> np.ndarray:
    """Permutación RoPE HF (rotate_half) -> llama.cpp (entrelazado).

    Igual que convert_hf_to_gguf.py: reshape (cabezas, 2, head_dim/2, dim)
    y transponer los ejes centrales.
    """
    filas, dim = peso.shape
    head_dim = filas // n_cabezas
    return (peso.reshape(n_cabezas, 2, head_dim // 2, dim)
            .transpose(0, 2, 1, 3)
            .reshape(filas, dim))


def tensores_gguf(estado: dict, cfg: dict) -> dict:
    """Nombres GGUF de llama.cpp a partir del state_dict estilo HF."""
    n_q = cfg["num_attention_heads"]
    n_kv = cfg["num_key_value_heads"]
    out = {"token_embd.weight": estado["model.embed_tokens.weight"]}
    for i in range(cfg["num_hidden_layers"]):
        p = f"model.layers.{i}."
        g = f"blk.{i}."
        out[g + "attn_norm.weight"] = estado[p + "input_layernorm.weight"]
        out[g + "attn_q.weight"] = permutar_qk(
            estado[p + "self_attn.q_proj.weight"], n_q)
        out[g + "attn_k.weight"] = permutar_qk(
            estado[p + "self_attn.k_proj.weight"], n_kv)
        out[g + "attn_v.weight"] = estado[p + "self_attn.v_proj.weight"]
        out[g + "attn_output.weight"] = estado[p + "self_attn.o_proj.weight"]
        out[g + "ffn_norm.weight"] = estado[
            p + "post_attention_layernorm.weight"]
        out[g + "ffn_gate.weight"] = estado[p + "mlp.gate_proj.weight"]
        out[g + "ffn_up.weight"] = estado[p + "mlp.up_proj.weight"]
        out[g + "ffn_down.weight"] = estado[p + "mlp.down_proj.weight"]
    out["output_norm.weight"] = estado["model.norm.weight"]
    # Embeddings atados: sin output.weight, llama.cpp reutiliza token_embd.
    return out


def datos_tokenizador(ruta: str):
    """Tokens/merges/tipos desde tokenizer.json (BPE byte-level estilo GPT-2)."""
    with open(ruta, encoding="utf-8") as f:
        tok = json.load(f)
    vocab = tok["model"]["vocab"]
    merges = tok["model"]["merges"]
    # merges puede venir como lista de "A B" o de pares [A, B]
    merges = [m if isinstance(m, str) else " ".join(m) for m in merges]
    especiales = {a["id"]: a["content"] for a in tok.get("added_tokens", [])}
    n = max(max(vocab.values()), max(especiales, default=0)) + 1
    tokens, tipos = [""] * n, [1] * n  # 1 = normal
    for texto, idx in vocab.items():
        tokens[idx] = texto
    for idx, texto in especiales.items():
        tokens[idx] = texto
        tipos[idx] = 3  # 3 = control (token especial)
    if any(t == "" for t in tokens):
        raise ValueError("vocabulario con huecos: no se puede exportar")
    return tokens, merges, tipos, especiales


def convertir(checkpoint: str, tokenizer: str, salida: str,
              quant: str = "Q8_0", nombre: str = "Modelo ROOT") -> dict:
    import gguf

    ckpt = leer_checkpoint(checkpoint)
    if "model" not in ckpt or "config" not in ckpt:
        raise ValueError("el checkpoint no trae model/config de train.py")
    estado, cfg = ckpt["model"], ckpt["config"]["model"]
    paso = ckpt.get("step")
    tensores = tensores_gguf(estado, cfg)
    tokens, merges, tipos, especiales = datos_tokenizador(tokenizer)
    if len(tokens) != cfg["vocab_size"]:
        raise ValueError(
            f"tokenizador de {len(tokens)} piezas != vocab {cfg['vocab_size']}")

    qtype = gguf.GGMLQuantizationType[quant] if quant != "F16" else None
    writer = gguf.GGUFWriter(salida, "llama")
    writer.add_name(nombre)
    writer.add_context_length(cfg["max_position_embeddings"])
    writer.add_embedding_length(cfg["hidden_size"])
    writer.add_block_count(cfg["num_hidden_layers"])
    writer.add_feed_forward_length(cfg["intermediate_size"])
    writer.add_head_count(cfg["num_attention_heads"])
    writer.add_head_count_kv(cfg["num_key_value_heads"])
    writer.add_rope_freq_base(float(cfg["rope_theta"]))
    writer.add_layer_norm_rms_eps(float(cfg["rms_norm_eps"]))
    writer.add_file_type(
        gguf.LlamaFileType.MOSTLY_Q8_0 if quant == "Q8_0"
        else gguf.LlamaFileType.MOSTLY_Q4_0 if quant == "Q4_0"
        else gguf.LlamaFileType.MOSTLY_F16)
    # Tokenizador BPE byte-level propio. Entrenamiento: documentos con
    # <|endoftext|> (id 0) al final y SIN BOS al principio.
    writer.add_tokenizer_model("gpt2")
    writer.add_tokenizer_pre("default")
    writer.add_token_list(tokens)
    writer.add_token_types(tipos)
    writer.add_token_merges(merges)
    writer.add_bos_token_id(0)
    writer.add_eos_token_id(0)
    writer.add_pad_token_id(4)
    writer.add_add_bos_token(False)
    writer.add_add_eos_token(False)

    total = 0
    for nombre_t, arr in tensores.items():
        arr32 = np.ascontiguousarray(arr, dtype=np.float32)
        total += arr32.size
        # Normas 1-D siempre en F32; el resto, cuantizado (o F16).
        if arr32.ndim == 1:
            writer.add_tensor(nombre_t, arr32)
        elif quant == "F16":
            writer.add_tensor(nombre_t, arr32.astype(np.float16))
        else:
            writer.add_tensor(
                nombre_t, gguf.quantize(arr32, qtype), raw_dtype=qtype)
    writer.write_header_to_file()
    writer.write_kv_data_to_file()
    writer.write_tensors_to_file()
    writer.close()
    return {"salida": salida, "quant": quant, "paso": paso,
            "tensores": len(tensores), "parametros": int(total),
            "vocab": len(tokens), "merges": len(merges)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Checkpoint ROOT -> GGUF")
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--quant", default="Q8_0",
                    choices=["Q8_0", "Q4_0", "F16"])
    ap.add_argument("--name", default="Modelo ROOT")
    args = ap.parse_args()
    resumen = convertir(args.checkpoint, args.tokenizer, args.out,
                        args.quant, args.name)
    print(json.dumps(resumen, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
