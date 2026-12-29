#!/usr/bin/env python3
"""Figuras propias del libro Modelo ROOT (matplotlib, sin material de terceros)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "figuras"
OUT.mkdir(parents=True, exist_ok=True)
AZUL = "#16324f"; NARANJA = "#e08a2e"; VERDE = "#3d8b5f"; GRIS = "#5a6a7a"; FONDO = "#f4f1ea"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": GRIS,
                     "text.color": AZUL, "axes.labelcolor": AZUL,
                     "xtick.color": AZUL, "ytick.color": AZUL})

def save(fig, name):
    fig.savefig(OUT / name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig); print(name)

# 1. Cadena Hugging Face -> Kaggle -> Oracle
fig, ax = plt.subplots(figsize=(7.2, 2.2)); ax.set_xlim(0, 10); ax.set_ylim(0, 3); ax.axis("off")
cajas = [("Hugging Face\nla biblioteca", "texto en Parquet\npor la manguera", AZUL),
         ("Kaggle\nla cocina prestada", "CPU tokeniza · GPU entrena\n2×T4 gratuita", NARANJA),
         ("Oracle\nla casa de ROOT", "CPU responde\nsin GPU", VERDE)]
for i, (t, s, c) in enumerate(cajas):
    x = 0.2 + i * 3.35
    ax.add_patch(FancyBboxPatch((x, 0.7), 2.9, 1.7, boxstyle="round,pad=0.08",
                                facecolor=FONDO, edgecolor=c, linewidth=2))
    ax.text(x + 1.45, 1.95, t, ha="center", va="center", fontsize=10, fontweight="bold", color=c)
    ax.text(x + 1.45, 1.15, s, ha="center", va="center", fontsize=8)
    if i < 2:
        ax.annotate("", xy=(x + 3.3, 1.55), xytext=(x + 2.95, 1.55),
                    arrowprops=dict(arrowstyle="->", color=AZUL, lw=2))
ax.text(5, 2.75, "La cadena completa de Modelo ROOT, todo con recursos gratuitos",
        ha="center", fontsize=11, fontweight="bold")
save(fig, "fig-cadena.png")

# 2. Mezcla de datos
fig, ax = plt.subplots(figsize=(6.4, 3.4))
partes = [55, 35, 10]; etiquetas = ["Inglés\n1.651 M únicos", "Español\n1.051 M únicos", "Matemáticas\n164 M únicos*"]
colores = [AZUL, NARANJA, VERDE]
ax.barh(etiquetas[::-1], partes[::-1], color=colores[::-1], height=0.55)
for i, v in enumerate(partes[::-1]):
    ax.text(v + 1, i, f"{v} %", va="center", fontsize=11, fontweight="bold")
ax.set_xlim(0, 66); ax.set_xlabel("Porcentaje de los 3.000 millones de tokens")
ax.set_title("La mezcla entrenada de ROOT: 55 / 35 / 10, cero código\n*matemáticas se repitió ~1,8 veces", fontweight="bold")
for s in ["top", "right"]: ax.spines[s].set_visible(False)
save(fig, "fig-mezcla.png")

# 3. Tokenización de una frase (ejemplo real medido: 8 tokens)
fig, ax = plt.subplots(figsize=(7.2, 2.4)); ax.set_xlim(0, 10); ax.set_ylim(0, 3); ax.axis("off")
piezas = ["La", " raíz", " del", " modelo", " crece", " en", " español", "."]
ax.text(5, 2.7, "«La raíz del modelo crece en español.» son 8 tokens",
        ha="center", fontsize=11, fontweight="bold")
x = 0.35
for i, p in enumerate(piezas):
    w = 0.55 + len(p) * 0.13
    c = [AZUL, NARANJA, VERDE, GRIS][i % 4]
    ax.add_patch(FancyBboxPatch((x, 1.35), w, 0.75, boxstyle="round,pad=0.03",
                                facecolor="white", edgecolor=c, linewidth=2))
    ax.text(x + w/2, 1.72, p.strip(), ha="center", va="center", fontsize=9, fontweight="bold", color=c)
    ax.text(x + w/2, 1.05, f"token {i+1}", ha="center", fontsize=7, color=GRIS)
    x += w + 0.12
ax.text(5, 0.45, "Cada pieza se convierte en un número entre 0 y 32.767.\nEl modelo nunca ve letras: solo ve números.",
        ha="center", fontsize=9)
save(fig, "fig-tokens.png")

# 4. Perceptrón
fig, ax = plt.subplots(figsize=(6.4, 3.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
entradas = [(1.2, 4.8, "¿Hace sol?"), (1.2, 3.0, "¿Es sábado?"), (1.2, 1.2, "¿Tengo dinero?")]
pesos = ["peso +2", "peso +1", "peso −3"]
for (x, y, t), p in zip(entradas, pesos):
    ax.add_patch(Circle((x, y), 0.55, facecolor=FONDO, edgecolor=AZUL, linewidth=2))
    ax.text(x, y, "1/0", ha="center", va="center", fontsize=9, fontweight="bold")
    ax.text(x, y + 0.85, t, ha="center", fontsize=9)
    ax.annotate("", xy=(5.2, 3.0), xytext=(x + 0.6, y),
                arrowprops=dict(arrowstyle="->", color=GRIS, lw=1.6))
    ax.text((x + 5.2)/2, (y + 3.0)/2 + 0.28, p, ha="center", fontsize=8, color=NARANJA, fontweight="bold")
ax.add_patch(Circle((6.0, 3.0), 0.85, facecolor="white", edgecolor=NARANJA, linewidth=2.5))
ax.text(6.0, 3.0, "suma\ny decide", ha="center", va="center", fontsize=9, fontweight="bold")
ax.annotate("", xy=(8.3, 3.0), xytext=(6.9, 3.0), arrowprops=dict(arrowstyle="->", color=AZUL, lw=2))
ax.text(8.9, 3.0, "¿Salgo\nde paseo?", ha="center", va="center", fontsize=10, fontweight="bold", color=VERDE)
ax.set_title("El perceptrón: una sola neurona con pesos ajustables", fontweight="bold", fontsize=11)
save(fig, "fig-perceptron.png")

# 5. Curva de pérdida REAL (115 puntos de validación, datos-validacion.csv)
import csv
filas = list(csv.DictReader(open(OUT.parent / "datos-validacion.csv")))
pasos = [int(f["paso"]) for f in filas]
es = [float(f["perdida_es"]) for f in filas]
en = [float(f["perdida_en"]) for f in filas]
assert len(filas) == 115 and pasos[-1] == 11444
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.plot(pasos, es, color=NARANJA, linewidth=2.2, label="validación español")
ax.plot(pasos, en, color=AZUL, linewidth=2.2, label="validación inglés")
for xv, lab in [(3877, "fin GPU 1"), (7200, "GPU 2"), (10919, "fin GPU 3")]:
    ax.axvline(xv, color=GRIS, linewidth=0.7, linestyle=":")
    ax.text(xv, 6.05, lab, rotation=90, va="top", ha="right", fontsize=7, color=GRIS)
ax.annotate("ES 3,1707", xy=(11444, es[-1]), xytext=(9300, 3.55),
            arrowprops=dict(arrowstyle="->", color=NARANJA), color=NARANJA, fontweight="bold")
ax.annotate("EN 3,1062", xy=(11444, en[-1]), xytext=(9300, 2.75),
            arrowprops=dict(arrowstyle="->", color=AZUL), color=AZUL, fontweight="bold")
ax.set_xlabel("Paso de entrenamiento (cada paso lee 262.144 tokens)")
ax.set_ylabel("Pérdida de validación: cuánto se equivoca")
ax.set_title("La curva real de ROOT: 115 mediciones, 3.000 millones de tokens\nde 6,30/6,28 a 3,17/3,11 en español e inglés", fontweight="bold", fontsize=10)
ax.legend(frameon=False, fontsize=8)
for s_ in ["top", "right"]: ax.spines[s_].set_visible(False)
save(fig, "fig-curva-real.png")

# 5b. Cuota gratuita de Kaggle: cupo semanal frente a consumo real estimado
fig, ax = plt.subplots(figsize=(6.4, 2.8))
partes = [0.5, 9.5, 9.5, 9.5, 1.3]
etiquetas = ["mediciones\n0,5 h", "GPU 1\n9,5 h", "GPU 2\n9,5 h", "GPU 3\n9,5 h", "GPU 4\n1,3 h"]
colores = [GRIS, AZUL, "#2c5f8a", AZUL, VERDE]
izq = 0
for v, e, c in zip(partes, etiquetas, colores):
    ax.barh([0], [v], left=izq, color=c, height=0.42, edgecolor="white", linewidth=1.5)
    if v >= 5:
        ax.text(izq + v/2, 0, e, ha="center", va="center", fontsize=8,
                color="white", fontweight="bold")
    else:
        destino = (1.6, 0.52) if izq < 5 else (27.4, -0.40)
        ax.annotate(e, xy=(izq + v/2, 0.21 if izq < 5 else -0.21), xytext=destino, fontsize=8,
                    color=GRIS if izq < 5 else VERDE, fontweight="bold", ha="center",
                    arrowprops=dict(arrowstyle="->", color=GRIS if izq < 5 else VERDE))
    izq += v
ax.axvline(30, color=NARANJA, linewidth=2.5)
ax.text(30, 0.62, "cupo semanal gratuito ≈30 h", ha="right", fontsize=9,
        color=NARANJA, fontweight="bold")
ax.set_ylim(-0.45, 0.75); ax.set_yticks([])
ax.set_xlim(0, 32); ax.set_xlabel("Horas de GPU (en torno a las ~30 gratuitas; las colas no consumen)")
ax.set_title("Las 30 horas gratuitas de Kaggle dieron tiempo", fontweight="bold", pad=18)
for s_ in ["top", "right", "left"]: ax.spines[s_].set_visible(False)
save(fig, "fig-cuota-kaggle.png")

# 6. Cuantización: tamaños
fig, ax = plt.subplots(figsize=(6.4, 3.4))
nombres = ["Pesos completos\n(safetensors)", "Q8_0\n(casi sin pérdida)", "Q4_K_M\n(más ligero)"]
mb = [580, 154, 95]
ax.bar(nombres, mb, color=[GRIS, AZUL, VERDE], width=0.55)
for i, v in enumerate(mb):
    ax.text(i, v + 14, f"~{v} MB", ha="center", fontsize=11, fontweight="bold")
ax.set_ylim(0, 680); ax.set_ylabel("Tamaño aproximado en disco (MB)")
ax.set_title("Cuantizar: el mismo modelo, mucho más ligero (estimaciones)",
             fontweight="bold", fontsize=10)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
save(fig, "fig-cuantizacion.png")

print("figuras listas en", OUT)
