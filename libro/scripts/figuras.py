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
partes = [55, 35, 10]; etiquetas = ["Inglés\n1.650 M", "Español\n1.050 M", "Matemáticas\n300 M"]
colores = [AZUL, NARANJA, VERDE]
ax.barh(etiquetas[::-1], partes[::-1], color=colores[::-1], height=0.55)
for i, v in enumerate(partes[::-1]):
    ax.text(v + 1, i, f"{v} %", va="center", fontsize=11, fontweight="bold")
ax.set_xlim(0, 66); ax.set_xlabel("Porcentaje de los 3.000 millones de tokens")
ax.set_title("La mezcla de ROOT: 55 / 35 / 10, cero código", fontweight="bold")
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

# 5. Curva de pérdida esquemática (etiquetada como esquema)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
x = np.linspace(0, 5722, 300)
for base, c, lab in [(2.1, NARANJA, "validación español (esquema)"),
                     (1.95, AZUL, "validación inglés (esquema)")]:
    y = base + 7.5 * np.exp(-x / 900) + 0.35 * np.exp(-x / 2600)
    ax.plot(x, y, color=c, linewidth=2.2, label=lab)
for xv in range(0, 5723, 1000):
    ax.axvline(xv, color=GRIS, linewidth=0.5, linestyle=":")
ax.set_xlabel("Iteraciones (cada una lee 524.288 tokens)")
ax.set_ylabel("Pérdida: cuánto se equivoca")
ax.set_title("ESQUEMA de la curva de pérdida esperada\n(no son datos reales: el entrenamiento aún no ha empezado)",
             fontweight="bold", fontsize=10)
ax.legend(frameon=False, fontsize=8)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
save(fig, "fig-perdida-esquema.png")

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
