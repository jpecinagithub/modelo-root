"""Datos SFT de Modelo ROOT: plantilla de chat, tokenización y preparación.

La plantilla es EXACTAMENTE la que servirá el aula tras el cambio del plan
(docs/plan-ajuste-instrucciones.md §2.1): el servidor sustituirá ``<|end|>``
—que no es token especial— por ``<|endoftext|>`` (id 0). Renderizado:

    <|system|>
    {CHAT_SYSTEM[lang]}
    <|endoftext|>
    <|user|>
    {pregunta}
    <|endoftext|>
    <|assistant|>
    {respuesta}
    <|endoftext|>

(es decir: ``<|system|>\\n...\\n<|endoftext|>\\n<|user|>\\n...\\n
<|endoftext|>\\n<|assistant|>\\n`` como prompt abierto, igual que
``render_chat_prompt`` de server/server.py con esa única sustitución).
El ejemplo completo de entrenamiento cierra el último turno assistant con
``\\n<|endoftext|>`` sin ``\\n`` final; entre turnos sí va ``\\n`` tras el
cierre, como en el prompt del servidor. Invariante: los ids del prompt
(system + historial + ``<|assistant|>\\n``) son prefijo exacto de los ids
del ejemplo completo.

Tokenización por segmentos con ids especiales explícitos (1/2/3/0), nunca
buscando la respuesta como subcadena del texto tokenizado entero.
``labels`` va alineado token a token con ``input_ids`` (convención HF):
-100 en system, user, marcas y saltos de plantilla; supervisado el
contenido assistant más el ``\\n`` y la marca de fin que lo cierran (así
aprende la secuencia de parada ``\\n<|endoftext|>``). En multiturno se
supervisan todos los turnos assistant. El collator desplaza:
``input = ids[:-1]``, ``targets = labels[1:]``, padding a la DERECHA con
``<pad>`` (id 4) y targets -100 en el padding, porque el ``forward`` de
src/model.py espera los targets ya desplazados.

Ficheros que deja el CLI en --out-dir:
- ``sft_train.jsonl`` / ``sft_val.jsonl``: un ejemplo tokenizado por línea
  ``{"input_ids": [...], "labels": [...], "lang": "es"|"en",
  "source": "oasst2"|"aya"|"identidad", "n_tokens": N,
  "n_supervisados": M}``.
- ``manifest-sft.json``: conteos por fuente/idioma (train/val/total),
  licencias, hash sha256 del tokenizador, tokens totales y supervisados,
  filtros y descartes.

Contrato de identidad (otro agente crea src/identidad_root.py; importación
opcional y tolerante: si no existe, se sigue sin identidad y consta en el
manifiesto)::

    EJEMPLOS_IDENTIDAD = [
        {"lang": "es", "messages": [{"role": "user", "content": "..."},
                                    {"role": "assistant", "content": "..."}]},
        {"lang": "en", "messages": [...]},
    ]

Solo roles user/assistant: el system canónico lo añade este módulo según
``lang`` (si viniera un mensaje system se descarta). Los ejemplos de
identidad van siempre a train, nunca a val, y el recorte de inglés no los
toca.

Uso (Kaggle CPU; descarga OASST2 + Aya de Hugging Face, Apache-2.0):

    python src/sft_data.py --out-dir DIR --tokenizer RUTA [--limite N]

--limite N acota los ejemplos conservados POR FUENTE (oasst2/aya) tras
filtrar; no acota la descarga. Requiere el paquete ``datasets`` solo para
el CLI; el resto del módulo (plantilla, filtros, dataset, collator) no.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict

# ---------------------------------------------------------------------------
# Constantes de la plantilla (ids especiales del tokenizador definitivo)
# ---------------------------------------------------------------------------

ID_FIN = 0        # <|endoftext|> cierre de turno / parada
ID_SYSTEM = 1     # <|system|>
ID_USER = 2       # <|user|>
ID_ASSISTANT = 3  # <|assistant|>
ID_PAD = 4        # <pad>
IDS_ESPECIALES = {ID_FIN, ID_SYSTEM, ID_USER, ID_ASSISTANT, ID_PAD}
ID_POR_ROL = {"system": ID_SYSTEM, "user": ID_USER, "assistant": ID_ASSISTANT}

# System exactos de server/server.py CHAT_SYSTEM (copiados byte a byte).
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

# Tokenizador DEFINITIVO (docs/diagnostico-tokenizador.md): se verifica por
# hash, nunca por tamaño. Si no coincide, abortar.
HASH_TOKENIZADOR_ESPERADO = (
    "5d93d51e179fb3f5a44bf7f2ea448ab59995103bbf318e83a906e303a0cb202c")

MAX_TOKENS_DEFECTO = 1024
SUELO_ESPANOL = 0.40          # si ES < 40 % se recorta inglés (plan §1)
VAL_EJEMPLOS_DEFECTO = 800    # tope de val (plan §2.2: ~500-1000)
MAX_AYA_POR_IDIOMA = 2500     # Aya ~5.000 en total (plan §1)
SEMILLA_DEFECTO = 20261229

LICENCIAS = {
    "oasst2": "Apache-2.0 (OpenAssistant/oasst2, humano)",
    "aya": "Apache-2.0 (CohereLabs/aya_dataset, humano)",
    "identidad": "propia (ejemplos redactados para ROOT)",
}

_MARCAS_TEXTO = ("<|endoftext|>", "<|system|>", "<|user|>",
                 "<|assistant|>", "<|end|>", "<pad>")


def normalizar_lang(lang) -> str | None:
    """es/spa -> 'es'; en/eng -> 'en'; resto -> None."""
    if not isinstance(lang, str):
        return None
    lang = lang.strip().lower()
    if lang in ("es", "spa", "spanish", "español"):
        return "es"
    if lang in ("en", "eng", "english"):
        return "en"
    return None


def limpiar_texto(texto) -> str:
    """Normaliza un contenido de turno sin cambiar su significado.

    Quita marcas especiales literales (un contenido no puede inyectar
    turnos falsos), caracteres de control y espacios de los extremos.
    """
    if not isinstance(texto, str):
        return ""
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    for marca in _MARCAS_TEXTO:
        texto = texto.replace(marca, marca.replace("|", ""))
    texto = "".join(c for c in texto
                    if c in "\n\t" or ord(c) >= 32)
    return texto.strip()


# ---------------------------------------------------------------------------
# Tokenizador definitivo, verificado por hash
# ---------------------------------------------------------------------------

def sha256_fichero(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def verificar_hash_tokenizador(ruta: str,
                               esperado: str = HASH_TOKENIZADOR_ESPERADO) -> str:
    """Devuelve el sha256; aborta (ValueError) si no es el definitivo."""
    real = sha256_fichero(ruta)
    if esperado and real != esperado:
        raise ValueError(
            f"tokenizador NO definitivo: sha256 {real} != esperado "
            f"{esperado} ({ruta}). No se tokeniza con otro tokenizador: "
            "ver docs/diagnostico-tokenizador.md")
    return real


def cargar_tokenizador(ruta: str, verificar: bool = True,
                       hash_esperado: str = HASH_TOKENIZADOR_ESPERADO):
    """Carga el tokenizador verificando hash e ids especiales 0-4."""
    if verificar:
        verificar_hash_tokenizador(ruta, hash_esperado)
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(ruta)
    esperados = {"<|endoftext|>": ID_FIN, "<|system|>": ID_SYSTEM,
                 "<|user|>": ID_USER, "<|assistant|>": ID_ASSISTANT,
                 "<pad>": ID_PAD}
    for texto, idx in esperados.items():
        if tok.token_to_id(texto) != idx:
            raise ValueError(
                f"especial {texto} con id {tok.token_to_id(texto)} != {idx}")
    return tok


# ---------------------------------------------------------------------------
# Renderizado (texto) y codificación (ids + labels) de la plantilla
# ---------------------------------------------------------------------------

def _mensajes_validos(messages) -> list[dict]:
    """Deja solo turnos user/assistant con contenido, fusionando
    consecutivos del mismo rol. Exige >=1 user y terminar en assistant
    (si termina en user, ese turno final se descarta: no hay respuesta
    que supervisar). Lanza ValueError si no queda conversación útil."""
    turnos: list[dict] = []
    for msg in messages or []:
        if not isinstance(msg, dict):
            continue
        rol = msg.get("role")
        if rol == "prompter":
            rol = "user"
        if rol not in ("user", "assistant"):
            continue  # system incluido: lo pone CHAT_SYSTEM, no el dato
        contenido = limpiar_texto(msg.get("content", msg.get("text", "")))
        if not contenido:
            continue
        if turnos and turnos[-1]["role"] == rol:
            turnos[-1]["content"] += "\n\n" + contenido
        else:
            turnos.append({"role": rol, "content": contenido})
    while turnos and turnos[-1]["role"] != "assistant":
        turnos.pop()
    if not turnos or turnos[0]["role"] != "user":
        raise ValueError("conversación sin turno user inicial útil")
    if not any(t["role"] == "assistant" for t in turnos):
        raise ValueError("conversación sin respuesta assistant")
    return turnos


def renderizar_prompt(messages, lang: str) -> str:
    """Prompt abierto idéntico al del servidor (con <|endoftext|>).

    ``messages`` es el historial (puede terminar en user); el prompt
    termina en ``<|assistant|>\\n``, listo para generar.
    """
    lang = normalizar_lang(lang)
    if lang is None:
        raise ValueError(f"idioma no soportado: {lang!r}")
    partes = [f"<|system|>\n{CHAT_SYSTEM[lang]}\n<|endoftext|>\n"]
    for msg in messages or []:
        rol = "user" if msg.get("role") in ("user", "prompter") else "assistant"
        partes.append(
            f"<|{rol}|>\n{limpiar_texto(msg.get('content', ''))}\n"
            "<|endoftext|>\n")
    partes.append("<|assistant|>\n")
    return "".join(partes)


def renderizar_conversacion(messages, lang: str) -> str:
    """Texto completo del ejemplo de entrenamiento (último turno cerrado
    con ``\\n<|endoftext|>`` y sin ``\\n`` final)."""
    lang = normalizar_lang(lang)
    if lang is None:
        raise ValueError(f"idioma no soportado: {lang!r}")
    turnos = _mensajes_validos(messages)
    partes = [f"<|system|>\n{CHAT_SYSTEM[lang]}\n<|endoftext|>\n"]
    for i, turno in enumerate(turnos):
        partes.append(f"<|{turno['role']}|>\n{turno['content']}\n<|endoftext|>")
        if i < len(turnos) - 1:
            partes.append("\n")
    return "".join(partes)


def _enc(tok, texto: str) -> list[int]:
    if not texto:
        return []
    ids = tok.encode(texto).ids
    if any(i in IDS_ESPECIALES for i in ids):
        raise ValueError(f"especial inesperado al codificar {texto[:40]!r}")
    return list(ids)


def ids_prompt(messages, lang: str, tok) -> list[int]:
    """Ids del prompt abierto, por segmentos (prefijo del ejemplo)."""
    lang = normalizar_lang(lang)
    if lang is None:
        raise ValueError(f"idioma no soportado: {lang!r}")
    ids = [ID_SYSTEM] + _enc(tok, "\n") + _enc(tok, CHAT_SYSTEM[lang]) \
        + _enc(tok, "\n") + [ID_FIN] + _enc(tok, "\n")
    for msg in messages or []:
        rol = "user" if msg.get("role") in ("user", "prompter") else "assistant"
        ids += [ID_POR_ROL[rol]] + _enc(tok, "\n") \
            + _enc(tok, limpiar_texto(msg.get("content", ""))) \
            + _enc(tok, "\n") + [ID_FIN] + _enc(tok, "\n")
    ids += [ID_ASSISTANT] + _enc(tok, "\n")
    return ids


def codificar_conversacion(messages, lang: str, tok,
                           max_tokens: int = MAX_TOKENS_DEFECTO) -> dict | None:
    """Ejemplo tokenizado {input_ids, labels, lang} o None si pasa de
    ``max_tokens`` (se descarta entero, nunca se recorta la respuesta)."""
    lang = normalizar_lang(lang)
    if lang is None:
        raise ValueError(f"idioma no soportado: {lang!r}")
    turnos = _mensajes_validos(messages)
    ids: list[int] = []
    labels: list[int] = []

    def anadir(segmento: list[int], supervisar: bool) -> None:
        ids.extend(segmento)
        labels.extend(segmento if supervisar else [-100] * len(segmento))

    # System canónico, enmascarado.
    anadir([ID_SYSTEM], False)
    anadir(_enc(tok, "\n"), False)
    anadir(_enc(tok, CHAT_SYSTEM[lang]), False)
    anadir(_enc(tok, "\n"), False)
    anadir([ID_FIN], False)
    anadir(_enc(tok, "\n"), False)
    for i, turno in enumerate(turnos):
        ultimo = i == len(turnos) - 1
        anadir([ID_POR_ROL[turno["role"]]], False)
        anadir(_enc(tok, "\n"), False)
        if turno["role"] == "assistant":
            anadir(_enc(tok, turno["content"]), True)
            # Cierre supervisado: aprende a emitir \n + fin y parar.
            anadir(_enc(tok, "\n"), True)
            anadir([ID_FIN], True)
        else:
            anadir(_enc(tok, turno["content"]), False)
            anadir(_enc(tok, "\n"), False)
            anadir([ID_FIN], False)
        if not ultimo:
            anadir(_enc(tok, "\n"), False)
    if len(ids) > max_tokens:
        return None
    return {"input_ids": ids, "labels": labels, "lang": lang,
            "n_tokens": len(ids),
            "n_supervisados": sum(1 for x in labels if x != -100)}


# ---------------------------------------------------------------------------
# Dataset + collator (padding derecho) + agrupación por longitud
# ---------------------------------------------------------------------------

class SFTDataset:
    """Lista de ejemplos tokenizados (dicts como los del JSONL).

    Compatible con torch.utils.data.DataLoader sin depender de torch.
    """

    def __init__(self, ejemplos):
        self.ejemplos = list(ejemplos)

    @classmethod
    def desde_jsonl(cls, ruta: str) -> "SFTDataset":
        ejemplos = []
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if linea:
                    ejemplos.append(json.loads(linea))
        return cls(ejemplos)

    def __len__(self) -> int:
        return len(self.ejemplos)

    def __getitem__(self, i: int) -> dict:
        return self.ejemplos[i]

    def longitudes(self) -> list[int]:
        return [len(e["input_ids"]) for e in self.ejemplos]


def collate_sft(batch, pad_id: int = ID_PAD) -> dict:
    """Lote con padding a la derecha, ya desplazado para model.forward.

    Devuelve tensores torch si torch está disponible; si no, listas.
    ``input_ids``: ids[:-1] + pad; ``targets``: labels[1:] + -100.
    """
    filas_x, filas_y, longitudes = [], [], []
    for ejemplo in batch:
        ids, labels = ejemplo["input_ids"], ejemplo["labels"]
        if len(ids) != len(labels) or len(ids) < 2:
            raise ValueError("ejemplo SFT con ids/labels inconsistentes")
        filas_x.append(list(ids[:-1]))
        filas_y.append(list(labels[1:]))
        longitudes.append(len(ids) - 1)
    ancho = max(longitudes)
    for fila in filas_x:
        fila.extend([pad_id] * (ancho - len(fila)))
    for fila in filas_y:
        fila.extend([-100] * (ancho - len(fila)))
    try:
        import torch
        return {"input_ids": torch.tensor(filas_x, dtype=torch.long),
                "targets": torch.tensor(filas_y, dtype=torch.long),
                "lengths": torch.tensor(longitudes, dtype=torch.long)}
    except ImportError:
        return {"input_ids": filas_x, "targets": filas_y,
                "lengths": longitudes}


def lotes_por_longitud(longitudes, micro_batch: int, semilla: int,
                       epoca: int = 0, megalote: int = 50) -> list[list[int]]:
    """Micro-lotes (listas de índices) agrupados por longitud.

    Baraja con semilla+época, ordena dentro de megalotes de
    ``micro_batch*megalote`` ejemplos y baraja el orden de los lotes:
    longitudes parecidas por lote (poco padding) sin orden fijo entre
    épocas. Determinista para (semilla, época): la reanudación exacta
    reconstruye la misma secuencia. El último lote puede ser menor;
    quien entrena decide si lo descarta.
    """
    rng = random.Random(semilla * 1_000_003 + epoca)
    indices = list(range(len(longitudes)))
    rng.shuffle(indices)
    lotes: list[list[int]] = []
    paso = max(micro_batch, micro_batch * megalote)
    for i in range(0, len(indices), paso):
        bloque = sorted(indices[i:i + paso],
                        key=lambda j: longitudes[j], reverse=True)
        for j in range(0, len(bloque), micro_batch):
            lotes.append(bloque[j:j + micro_batch])
    rng.shuffle(lotes)
    return lotes


# ---------------------------------------------------------------------------
# Filtros de fuentes (funciones puras, probables con datos sintéticos)
# ---------------------------------------------------------------------------

def _texto_util(texto: str, minimo: int, maximo: int) -> bool:
    if not (minimo <= len(texto) <= maximo):
        return False
    return sum(c.isalnum() for c in texto) >= 2


def _toxicidad_ok(mensaje: dict, umbral: float = 0.5) -> bool:
    """Si el campo detoxify existe, fuera toxicidad alta. Sin campo, pasa."""
    detox = mensaje.get("detoxify")
    if not isinstance(detox, dict):
        return True
    for clave, limite in (("toxicity", umbral),
                          ("severe_toxicity", 0.25),
                          ("identity_attack", umbral),
                          ("threat", umbral)):
        valor = detox.get(clave)
        if isinstance(valor, (int, float)) and valor > limite:
            return False
    return True


def _mensaje_oasst_ok(mensaje: dict, lang: str) -> bool:
    if mensaje.get("deleted"):
        return False
    if mensaje.get("review_result") is False:
        return False
    if mensaje.get("synthetic"):
        return False  # solo humano: nada generado por modelos maestros
    if normalizar_lang(mensaje.get("lang")) != lang:
        return False
    if not _toxicidad_ok(mensaje):
        return False
    texto = limpiar_texto(mensaje.get("text", ""))
    rol = mensaje.get("role")
    if rol == "prompter":
        return _texto_util(texto, 1, 3000)
    if rol == "assistant":
        return _texto_util(texto, 2, 6000)
    return False


def reconstruir_oasst2(mensajes) -> tuple[list[dict], dict]:
    """Conversaciones OASST2 siguiendo la rama rank=0 de cada árbol.

    En cada bifurcación: si algún hijo tiene rank, se sigue solo el de
    rank=0 (la mejor respuesta según el ranking humano); si ninguno tiene
    rank (típico en turnos prompter de continuación) se sigue el único
    hijo, o el primero por message_id si hubiera varios. Un mensaje que
    no pasa los filtros corta la rama ahí. Devuelve (ejemplos, stats)
    con ejemplos {lang, messages, source='oasst2'}.
    """
    stats = Counter()
    por_id: dict = {}
    hijos: dict = defaultdict(list)
    raices = []
    for m in mensajes:
        if not isinstance(m, dict) or m.get("message_id") is None:
            stats["sin_id"] += 1
            continue
        por_id[m["message_id"]] = m
    for m in por_id.values():
        padre = m.get("parent_id")
        if padre is None or padre not in por_id:
            raices.append(m)
        else:
            hijos[padre].append(m)
    stats["mensajes"] = len(por_id)
    stats["arboles"] = len(raices)

    ejemplos = []
    for raiz in sorted(raices, key=lambda m: str(m["message_id"])):
        lang = normalizar_lang(raiz.get("lang"))
        if lang is None or raiz.get("role") != "prompter":
            stats["raiz_descartada"] += 1
            continue
        cadena, actual = [], raiz
        while actual is not None:
            if not _mensaje_oasst_ok(actual, lang):
                stats["rama_cortada_por_filtro"] += 1
                break
            cadena.append(actual)
            candidatos = hijos.get(actual["message_id"], [])
            if not candidatos:
                break
            con_rank = [c for c in candidatos
                        if isinstance(c.get("rank"), (int, float))]
            if con_rank:
                mejores = [c for c in con_rank if c["rank"] == 0]
                if not mejores:
                    stats["sin_rama_rank0"] += 1
                    break
                actual = sorted(mejores,
                                key=lambda c: str(c["message_id"]))[0]
            elif len(candidatos) == 1:
                actual = candidatos[0]
            else:
                actual = sorted(candidatos,
                                key=lambda c: str(c["message_id"]))[0]
        mensajes_conv = [
            {"role": "user" if m["role"] == "prompter" else "assistant",
             "content": limpiar_texto(m.get("text", ""))}
            for m in cadena]
        try:
            turnos = _mensajes_validos(mensajes_conv)
        except ValueError:
            stats["conversacion_inutil"] += 1
            continue
        ejemplos.append({"lang": lang, "messages": turnos,
                         "source": "oasst2"})
        stats[f"conversaciones_{lang}"] += 1
    return ejemplos, dict(stats)


def filtrar_aya(filas, max_por_idioma: int = MAX_AYA_POR_IDIOMA,
                semilla: int = SEMILLA_DEFECTO) -> tuple[list[dict], dict]:
    """Aya spa/eng -> ejemplos de un turno, con tope por idioma.

    Filtros básicos: inputs/targets útiles, no idénticos, longitudes
    razonables. El tope se aplica tras barajar con semilla (muestra
    determinista, no «los primeros N» del fichero).
    """
    stats = Counter()
    por_lang: dict[str, list[dict]] = {"es": [], "en": []}
    for fila in filas:
        if not isinstance(fila, dict):
            continue
        stats["filas"] += 1
        lang = normalizar_lang(fila.get("language_code")
                               or fila.get("language"))
        if lang is None:
            continue
        entrada = limpiar_texto(fila.get("inputs", ""))
        salida = limpiar_texto(fila.get("targets", ""))
        if not _texto_util(entrada, 1, 2000) \
                or not _texto_util(salida, 2, 4000) \
                or entrada.lower() == salida.lower():
            stats["descartadas_filtro"] += 1
            continue
        por_lang[lang].append({
            "lang": lang, "source": "aya",
            "messages": [{"role": "user", "content": entrada},
                         {"role": "assistant", "content": salida}]})
    ejemplos = []
    rng = random.Random(semilla)
    for lang in ("es", "en"):
        lista = por_lang[lang]
        rng.shuffle(lista)
        stats[f"utiles_{lang}"] = len(lista)
        if max_por_idioma and len(lista) > max_por_idioma:
            stats[f"recortadas_tope_{lang}"] = len(lista) - max_por_idioma
            lista = lista[:max_por_idioma]
        ejemplos.extend(lista)
    return ejemplos, dict(stats)


def cargar_identidad() -> tuple[list[dict], str]:
    """Importa EJEMPLOS_IDENTIDAD de src/identidad_root.py si existe.

    Tolerante: sin fichero o sin la lista, devuelve ([], motivo). Los
    ejemplos mal formados se descartan contando el motivo en el texto.
    """
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import identidad_root
    except ImportError:
        return [], "src/identidad_root.py no existe (aún)"
    crudos = getattr(identidad_root, "EJEMPLOS_IDENTIDAD", None)
    if not isinstance(crudos, list):
        return [], "identidad_root sin lista EJEMPLOS_IDENTIDAD"
    ejemplos, malos = [], 0
    for e in crudos:
        try:
            lang = normalizar_lang(e.get("lang"))
            if lang is None:
                raise ValueError("lang")
            turnos = _mensajes_validos(e.get("messages"))
        except (ValueError, AttributeError):
            malos += 1
            continue
        ejemplos.append({"lang": lang, "messages": turnos,
                         "source": "identidad"})
    return ejemplos, f"{len(ejemplos)} ejemplos ({malos} mal formados)"


# ---------------------------------------------------------------------------
# Equilibrio ES/EN, split estratificado y pipeline completo
# ---------------------------------------------------------------------------

def recortar_ingles(ejemplos, suelo: float = SUELO_ESPANOL,
                    semilla: int = SEMILLA_DEFECTO) -> tuple[list[dict], int]:
    """Si ES < suelo, recorta EN (nunca identidad) hasta alcanzar el suelo."""
    es = sum(1 for e in ejemplos if e["lang"] == "es")
    en = sum(1 for e in ejemplos if e["lang"] == "en")
    if es == 0 or en == 0 or es / (es + en) >= suelo:
        return list(ejemplos), 0
    max_en = int(es * (1 - suelo) / suelo)
    sobran = en - max_en
    if sobran <= 0:
        return list(ejemplos), 0
    rng = random.Random(semilla)
    candidatos = [i for i, e in enumerate(ejemplos)
                  if e["lang"] == "en" and e.get("source") != "identidad"]
    rng.shuffle(candidatos)
    fuera = set(candidatos[:sobran])
    return [e for i, e in enumerate(ejemplos) if i not in fuera], len(fuera)


def dividir_train_val(ejemplos, val_total: int = VAL_EJEMPLOS_DEFECTO,
                      semilla: int = SEMILLA_DEFECTO):
    """Split estratificado por idioma; identidad siempre a train.

    val = min(val_total, 5 % del total) repartido en proporción ES/EN,
    con al menos 1 por idioma si hay ejemplos de sobra.
    """
    rng = random.Random(semilla + 7)
    identidad = [e for e in ejemplos if e.get("source") == "identidad"]
    resto = [e for e in ejemplos if e.get("source") != "identidad"]
    objetivo = min(val_total, int(0.05 * len(ejemplos))) if val_total else 0
    por_lang = {lang: [e for e in resto if e["lang"] == lang]
                for lang in ("es", "en")}
    for lista in por_lang.values():
        rng.shuffle(lista)
    total_resto = max(1, len(resto))
    val, train = [], list(identidad)
    for lang in ("es", "en"):
        lista = por_lang[lang]
        n_val = round(objetivo * len(lista) / total_resto)
        if objetivo >= 2 and len(lista) >= 4:
            n_val = max(1, n_val)
        n_val = min(n_val, max(0, len(lista) - 1))
        val.extend(lista[:n_val])
        train.extend(lista[n_val:])
    rng.shuffle(train)
    rng.shuffle(val)
    return train, val


def _conteos(ejemplos) -> dict:
    por_fuente_lang = Counter((e.get("source", "?"), e["lang"])
                              for e in ejemplos)
    return {
        "total": len(ejemplos),
        "por_idioma": dict(Counter(e["lang"] for e in ejemplos)),
        "por_fuente_idioma": {f"{f}/{l}": n
                              for (f, l), n in sorted(por_fuente_lang.items())},
        "tokens": sum(e["n_tokens"] for e in ejemplos),
        "tokens_supervisados": sum(e["n_supervisados"] for e in ejemplos),
    }


def preparar(ejemplos_texto, tok, max_tokens: int = MAX_TOKENS_DEFECTO,
             val_total: int = VAL_EJEMPLOS_DEFECTO,
             semilla: int = SEMILLA_DEFECTO) -> tuple[list, list, dict]:
    """Texto -> tokenizados -> equilibrio -> split. Devuelve
    (train, val, stats) sin tocar disco (lo usa el CLI y los tests)."""
    stats: dict = {}
    vistos, unicos, duplicados = set(), [], 0
    # Identidad primero: si un ejemplo suyo duplica uno de otra fuente,
    # gana el de identidad.
    orden = sorted(ejemplos_texto,
                   key=lambda e: 0 if e.get("source") == "identidad" else 1)
    for e in orden:
        clave = (e["lang"], tuple((m["role"], m["content"])
                                   for m in e["messages"]))
        if clave in vistos:
            duplicados += 1
            continue
        vistos.add(clave)
        unicos.append(e)
    stats["duplicados_descartados"] = duplicados

    tokenizados, largos, invalidos = [], 0, 0
    for e in unicos:
        try:
            cod = codificar_conversacion(e["messages"], e["lang"], tok,
                                         max_tokens=max_tokens)
        except ValueError:
            invalidos += 1
            continue
        if cod is None:
            largos += 1
            continue
        cod["source"] = e.get("source", "?")
        tokenizados.append(cod)
    stats["descartados_por_longitud"] = largos
    stats["descartados_invalidos"] = invalidos
    stats["antes_de_equilibrio"] = _conteos(tokenizados)

    tokenizados, recortados = recortar_ingles(tokenizados, semilla=semilla)
    stats["ingles_recortado_por_suelo_es"] = recortados
    train, val = dividir_train_val(tokenizados, val_total=val_total,
                                   semilla=semilla)
    stats["train"] = _conteos(train)
    stats["val"] = _conteos(val)
    return train, val, stats


# ---------------------------------------------------------------------------
# CLI de preparación (descarga de Hugging Face; pensado para Kaggle CPU)
# ---------------------------------------------------------------------------

def _descargar_oasst2(limite: int, semilla: int):
    from datasets import load_dataset
    mensajes = []
    for split in ("train", "validation"):
        try:
            ds = load_dataset("OpenAssistant/oasst2", split=split)
        except Exception as e:  # split ausente en alguna revisión
            print(f"[oasst2] split {split} no disponible: {e}", flush=True)
            continue
        mensajes.extend(dict(fila) for fila in ds)
        print(f"[oasst2] {split}: {len(ds)} mensajes", flush=True)
    ejemplos, stats = reconstruir_oasst2(mensajes)
    if limite:
        rng = random.Random(semilla)
        por_lang = {lang: [e for e in ejemplos if e["lang"] == lang]
                    for lang in ("es", "en")}
        ejemplos = []
        for lang in ("es", "en"):
            rng.shuffle(por_lang[lang])
            # --limite es por fuente: mitad por idioma como mucho.
            ejemplos.extend(por_lang[lang][:max(1, limite // 2)])
        stats["limite_aplicado"] = limite
    return ejemplos, stats


def _descargar_aya(limite: int, semilla: int, max_por_idioma: int):
    from datasets import load_dataset
    ds = load_dataset("CohereLabs/aya_dataset", split="train")
    print(f"[aya] train: {len(ds)} filas", flush=True)
    tope = max_por_idioma
    if limite:
        tope = min(tope, max(1, limite // 2)) if tope else max(1, limite // 2)
    return filtrar_aya((dict(fila) for fila in ds),
                       max_por_idioma=tope, semilla=semilla)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Prepara datos SFT de ROOT (OASST2 + Aya + identidad)")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--tokenizer", required=True,
                    help="tokenizador definitivo (se verifica por sha256)")
    ap.add_argument("--limite", type=int, default=0,
                    help="máx. ejemplos conservados por fuente (0 = sin tope)")
    ap.add_argument("--max-tokens", type=int, default=MAX_TOKENS_DEFECTO)
    ap.add_argument("--val-ejemplos", type=int, default=VAL_EJEMPLOS_DEFECTO,
                    help="tope de ejemplos de validación")
    ap.add_argument("--max-aya-por-idioma", type=int,
                    default=MAX_AYA_POR_IDIOMA)
    ap.add_argument("--seed", type=int, default=SEMILLA_DEFECTO)
    ap.add_argument("--sin-identidad", action="store_true",
                    help="no incluir src/identidad_root.py aunque exista")
    args = ap.parse_args(argv)

    hash_tok = verificar_hash_tokenizador(args.tokenizer)
    tok = cargar_tokenizador(args.tokenizer)
    print(f"Tokenizador definitivo verificado: sha256 {hash_tok}", flush=True)
    try:
        import datasets  # noqa: F401
    except ImportError:
        print("Falta el paquete 'datasets' (pip install datasets): "
              "es solo para descargar OASST2/Aya en esta preparación.",
              file=sys.stderr)
        return 2

    ejemplos_oasst, stats_oasst = _descargar_oasst2(args.limite, args.seed)
    print(f"[oasst2] {len(ejemplos_oasst)} conversaciones: {stats_oasst}",
          flush=True)
    ejemplos_aya, stats_aya = _descargar_aya(
        args.limite, args.seed, args.max_aya_por_idioma)
    print(f"[aya] {len(ejemplos_aya)} ejemplos: {stats_aya}", flush=True)
    if args.sin_identidad:
        ejemplos_id, nota_id = [], "excluida por --sin-identidad"
    else:
        ejemplos_id, nota_id = cargar_identidad()
    print(f"[identidad] {nota_id}", flush=True)

    train, val, stats = preparar(
        ejemplos_id + ejemplos_oasst + ejemplos_aya, tok,
        max_tokens=args.max_tokens, val_total=args.val_ejemplos,
        semilla=args.seed)
    if not train or not val:
        print(f"ERROR: train={len(train)} val={len(val)}; no se escribe "
              "un dataset vacío.", file=sys.stderr)
        return 1
    langs = Counter(e["lang"] for e in train + val)
    if langs.get("es", 0) == 0 or langs.get("en", 0) == 0:
        print(f"ERROR: falta un idioma en el resultado: {dict(langs)}",
              file=sys.stderr)
        return 1

    os.makedirs(args.out_dir, exist_ok=True)
    for nombre, datos in (("sft_train.jsonl", train),
                          ("sft_val.jsonl", val)):
        ruta = os.path.join(args.out_dir, nombre)
        with open(ruta, "w", encoding="utf-8") as f:
            for e in datos:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        print(f"{ruta}: {len(datos)} ejemplos", flush=True)

    manifest = {
        "fase": "sft",
        "plantilla": ("<|system|>\\n{CHAT_SYSTEM}\\n<|endoftext|>\\n"
                      "<|user|>\\n...\\n<|endoftext|>\\n<|assistant|>\\n"
                      "...\\n<|endoftext|> (ids 1/2/3/0; labels -100 salvo "
                      "contenido assistant + \\n + fin)"),
        "chat_system": CHAT_SYSTEM,
        "tokenizer": {"ruta": args.tokenizer, "sha256": hash_tok,
                      "sha256_esperado": HASH_TOKENIZADOR_ESPERADO},
        "max_tokens": args.max_tokens,
        "suelo_espanol": SUELO_ESPANOL,
        "semilla": args.seed,
        "limite_por_fuente": args.limite or None,
        "licencias": LICENCIAS,
        "fuentes": {
            "oasst2": {"dataset": "OpenAssistant/oasst2",
                       "licencia": LICENCIAS["oasst2"], "stats": stats_oasst},
            "aya": {"dataset": "CohereLabs/aya_dataset",
                    "licencia": LICENCIAS["aya"], "stats": stats_aya,
                    "max_por_idioma": args.max_aya_por_idioma},
            "identidad": {"licencia": LICENCIAS["identidad"],
                          "nota": nota_id, "ejemplos": len(ejemplos_id)},
        },
        "preparacion": stats,
        "train": stats["train"],
        "val": stats["val"],
        "tokens_totales": stats["train"]["tokens"] + stats["val"]["tokens"],
        "tokens_supervisados": (stats["train"]["tokens_supervisados"]
                                + stats["val"]["tokens_supervisados"]),
    }
    ruta_manifest = os.path.join(args.out_dir, "manifest-sft.json")
    with open(ruta_manifest, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"{ruta_manifest}: train {len(train)} "
          f"({stats['train']['por_idioma']}), val {len(val)} "
          f"({stats['val']['por_idioma']}), "
          f"tokens {manifest['tokens_totales']:,} "
          f"(supervisados {manifest['tokens_supervisados']:,})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
