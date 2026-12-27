#!/usr/bin/env python3
"""Portada KDP de «Modelo ROOT: mi primer LLM».

Familia visual de «Relatividad especial sin miedo» de Jon Peciña Iturbe:
fondo azul noche con rejilla y estrellas, rótulo naranja «DIVULGACIÓN
CIENTÍFICA», título blanco contundente alineado a la izquierda, regla
naranja, subtítulo azul claro, dibujo central (raíz que se ramifica en
red de nodos) y autor abajo en mayúsculas.

Genera:
  portada-ebook.jpg  Kindle 1600x2560
  portada-kdp.pdf    cubierta completa papel 6x9 con sangrado 0,125"
                     (contraportada + lomo + portada)
Uso: LIBRO_PAGINAS=<n> python3 scripts/portada.py
"""
import math
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LIBRO = Path(__file__).resolve().parent.parent
FONDO = (8, 22, 42); NARANJA = (240, 150, 40); TURQUESA = (45, 200, 190)
ROJO = (232, 64, 48); BLANCO = (245, 248, 252); AZUL_CLARO = (168, 200, 232)
F = "/usr/share/fonts/truetype/liberation/"

def fuente(nombre, tam):
    return ImageFont.truetype(F + nombre, max(8, int(tam)))

def dibujar_raiz_red(d, cx, cy, escala):
    """Raíz hacia abajo que se ramifica en red de nodos conectados."""
    rnd = random.Random(11)
    # brote arriba del nodo central
    d.line([(cx, cy), (cx, cy - 120 * escala)], fill=TURQUESA, width=max(3, int(8 * escala)))
    for lado in (-1, 1):
        ex, ey = cx + lado * 120 * escala, cy - 200 * escala
        d.polygon([(cx, cy - 115 * escala), (ex, ey),
                   (cx + lado * 38 * escala, cy - 92 * escala)], fill=TURQUESA)
    nodos = []
    def rama(x, y, angulo, largo, grosor, nivel, color):
        if nivel == 0 or largo < 10:
            nodos.append((x, y)); return
        x2 = x + math.cos(angulo) * largo
        y2 = y + math.sin(angulo) * largo
        d.line([(x, y), (x2, y2)], fill=color, width=max(1, int(grosor)))
        nodos.append((x2, y2))
        for delta in (-0.5, 0.45):
            rama(x2, y2, angulo + delta + rnd.uniform(-0.14, 0.14),
                 largo * rnd.uniform(0.7, 0.84), grosor * 0.72, nivel - 1, color)
    for ang, color in [(math.radians(38), NARANJA), (math.radians(72), TURQUESA),
                       (math.radians(90), BLANCO), (math.radians(108), NARANJA),
                       (math.radians(142), TURQUESA)]:
        rama(cx, cy, ang, 105 * escala, 7 * escala, 4, color)
    # conexiones tenues entre nodos cercanos (red)
    for i, p in enumerate(nodos):
        for q in nodos[i + 1:]:
            if math.dist(p, q) < 95 * escala:
                d.line([p, q], fill=(52, 92, 132), width=1)
    for (x, y) in nodos:
        r = max(2, int(4 * escala))
        d.ellipse([x - r, y - r, x + r, y + r], fill=BLANCO)
    # nodo central destacado, como el punto de la referencia
    r = 17 * escala
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ROJO, outline=BLANCO,
              width=max(2, int(4 * escala)))

def arte_portada(w, h):
    img = Image.new("RGB", (w, h), FONDO)
    d = ImageDraw.Draw(img)
    u = w / 1600.0
    # rejilla sutil + estrellas
    paso = int(110 * u)
    for x in range(0, w, paso):
        d.line([(x, 0), (x, h)], fill=(16, 36, 62), width=1)
    for y in range(0, h, paso):
        d.line([(0, y), (w, y)], fill=(16, 36, 62), width=1)
    rnd = random.Random(5)
    for _ in range(130):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.uniform(1, 2.6) * u
        d.ellipse([x - r, y - r, x + r, y + r], fill=(190, 210, 235))
    x0 = 95 * u
    y = 95 * u
    d.text((x0, y), "DIVULGACIÓN CIENTÍFICA",
           font=fuente("LiberationSans-Bold.ttf", 54 * u), fill=NARANJA)
    y += 105 * u
    for linea, tam in [("MODELO", 215), ("ROOT", 215), ("MI PRIMER LLM", 132)]:
        d.text((x0 - 6 * u, y), linea,
               font=fuente("LiberationSans-Bold.ttf", tam * u), fill=BLANCO)
        y += tam * 1.04 * u
    y += 18 * u
    d.rectangle([x0, y, x0 + 430 * u, y + 13 * u], fill=NARANJA)
    y += 62 * u
    for linea in ["Cómo implementar tu primer",
                  "modelo de lenguaje, explicado",
                  "paso a paso y con servicios gratuitos"]:
        d.text((x0, y), linea, font=fuente("LiberationSans-Regular.ttf", 57 * u),
               fill=AZUL_CLARO)
        y += 76 * u
    y += 26 * u
    for linea in ["Con aplicación web interactiva:",
                  "cabina, lecciones, tokenizador y chatbot"]:
        d.text((x0, y), linea, font=fuente("LiberationSans-Regular.ttf", 47 * u),
               fill=BLANCO)
        y += 64 * u
    dibujar_raiz_red(d, w * 0.5, h * 0.715, 1.25 * u)
    d.text((x0, h - 165 * u), "JON PECIÑA ITURBE",
           font=fuente("LiberationSans-Bold.ttf", 72 * u), fill=BLANCO)
    return img

def main():
    paginas = int(os.environ.get("LIBRO_PAGINAS", "100"))
    ebook = arte_portada(1600, 2560)
    ebook.save(LIBRO / "portada-ebook.jpg", quality=92)
    print("portada-ebook.jpg 1600x2560")

    from reportlab.lib.pagesizes import inch
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    sangrado = 0.125 * inch
    lomo = paginas * 0.002252 * inch  # papel blanco KDP
    ancho_total = sangrado + 6 * inch + lomo + 6 * inch + sangrado
    alto_total = 9 * inch + 2 * sangrado
    salida = LIBRO / "portada-kdp.pdf"
    c = canvas.Canvas(str(salida), pagesize=(ancho_total, alto_total))
    c.setFillColorRGB(*[v / 255 for v in FONDO])
    c.rect(0, 0, ancho_total, alto_total, stroke=0, fill=1)
    frente = arte_portada(1875, 2813)  # 6.25x9.375" a 300 dpi con sangrado
    tmp = LIBRO / "figuras" / "_portada-frente.png"
    frente.save(tmp)
    x_frente = sangrado + 6 * inch + lomo
    c.drawImage(ImageReader(str(tmp)), x_frente, 0, width=6 * inch + sangrado,
                height=alto_total, preserveAspectRatio=False)
    # contraportada
    x_contra = sangrado
    c.setFillColorRGB(*[v / 255 for v in BLANCO])
    texto = [
        ("Entrenar un modelo de lenguaje necesita una GPU.", True, 14),
        ("Usarlo, no.", True, 14),
        ("", False, 11.5),
        ("Este libro cuenta, paso a paso y sin dar nada por", False, 11.5),
        ("entendido, cómo se construye Modelo ROOT: un LLM", False, 11.5),
        ("bilingüe español-inglés de 145 millones de parámetros", False, 11.5),
        ("entrenado desde cero con la GPU gratuita de Kaggle", False, 11.5),
        ("y desplegado en serio en la CPU de un servidor", False, 11.5),
        ("Oracle modesto. Todo con recursos gratuitos.", False, 11.5),
        ("", False, 11.5),
        ("Qué es un token, qué son los parámetros, cómo", False, 11.5),
        ("aprende una red desde el perceptrón hasta el", False, 11.5),
        ("Transformer, qué datos lee y con qué licencias,", False, 11.5),
        ("cómo se entrena por sesiones, cómo se cuantiza", False, 11.5),
        ("para que quepa en una CPU y cómo se prueba con", False, 11.5),
        ("un chatbot. Con un aula interactiva viva para", False, 11.5),
        ("seguir cada capítulo con las manos en la masa:", False, 11.5),
        ("", False, 11.5),
        ("jpecina.duckdns.org/root/", True, 12),
        ("", False, 11.5),
        ("Un diario de construcción real, con sus colas de", False, 11.5),
        ("espera, sus números y sus límites honestos.", False, 11.5),
    ]
    y = alto_total - 1.1 * inch
    for linea, negrita, tam in texto:
        c.setFont("Helvetica-Bold" if negrita else "Helvetica", tam)
        c.drawString(x_contra + 0.55 * inch, y, linea)
        y -= 0.27 * inch
    # espacio para código de barras (abajo a la derecha de la contraportada)
    c.setFillColorRGB(1, 1, 1)
    c.rect(x_contra + 6 * inch - 2.25 * inch, 0.45 * inch, 2.0 * inch, 1.2 * inch,
           stroke=0, fill=1)
    if lomo > 0.18 * inch:
        c.saveState()
        c.translate(sangrado + 6 * inch + lomo / 2, alto_total / 2)
        c.rotate(90)
        c.setFillColorRGB(*[v / 255 for v in BLANCO])
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(0, -3.5, "MODELO ROOT: MI PRIMER LLM   ·   JON PECIÑA ITURBE")
        c.restoreState()
    c.showPage(); c.save()
    print(f"portada-kdp.pdf {ancho_total/inch:.3f}x{alto_total/inch:.3f} pulgadas, "
          f"lomo {lomo/inch:.3f} para {paginas} páginas")

if __name__ == "__main__":
    main()
