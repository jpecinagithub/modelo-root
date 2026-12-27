"""Tokenizador BPE byte-level bilingüe de 32.768 piezas del Modelo ROOT.

Tokens especiales (ids fijos, documentados; el resto del vocabulario es BPE
byte-level, así que cualquier texto ES/EN —acentos, ñ, ¿, ¡— se representa
sin tokens desconocidos):

    0  <|endoftext|>   fin de documento (también BOS/EOS)
    1  <|system|>      turno de sistema (ajuste por instrucciones)
    2  <|user|>        turno de usuario
    3  <|assistant|>   turno de asistente
    4  <pad>           relleno (apenas se usa: entrenamiento empaquetado)

Uso suelto (muestra desde ficheros de texto, una línea = un documento):
    python data/train_tokenizer.py --textos es.txt en.txt \
        --out datos/tokenizer.json --vocab 32768
En el pipeline completo lo invoca prepare_data.py con textos en memoria.
"""
from __future__ import annotations

import argparse

from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

SPECIAL_TOKENS = ["<|endoftext|>", "<|system|>", "<|user|>",
                  "<|assistant|>", "<pad>"]
EOS_ID = 0
PAD_ID = 4


def crear_tokenizer() -> Tokenizer:
    tok = Tokenizer(models.BPE())
    # Byte-level: el alfabeto inicial son los 256 bytes; nunca hay <unk>.
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    return tok


def entrenar_tokenizer(textos, vocab_size: int = 32768,
                       min_frequency: int = 2) -> Tokenizer:
    """Entrena BPE sobre un iterable de textos (documentos)."""
    tok = crear_tokenizer()
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        special_tokens=SPECIAL_TOKENS,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        min_frequency=min_frequency,
        show_progress=True,
    )
    tok.train_from_iterator(textos, trainer=trainer)
    # Comprobación dura: los ids especiales son los documentados.
    for esperado, especial in enumerate(SPECIAL_TOKENS):
        real = tok.token_to_id(especial)
        assert real == esperado, f"{especial}: id {real} != {esperado}"
    return tok


def main() -> int:
    ap = argparse.ArgumentParser(description="Entrena el tokenizador ROOT")
    ap.add_argument("--textos", nargs="+", required=True,
                    help="ficheros de texto, un documento por línea")
    ap.add_argument("--out", required=True)
    ap.add_argument("--vocab", type=int, default=32768)
    args = ap.parse_args()

    def iterador():
        for ruta in args.textos:
            with open(ruta, encoding="utf-8") as f:
                for linea in f:
                    if linea.strip():
                        yield linea.rstrip("\n")

    tok = entrenar_tokenizer(iterador(), vocab_size=args.vocab)
    tok.save(args.out)
    print(f"Tokenizador guardado en {args.out}: vocab {tok.get_vocab_size()}")
    for especial in SPECIAL_TOKENS:
        print(f"  {especial} = {tok.token_to_id(especial)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
