#!/usr/bin/env python3
"""Maqueta «Modelo ROOT: mi primer LLM» para Amazon KDP.

Genera en libro/:
  modelo-root-interior.pdf  (6x9 pulgadas, márgenes KDP, índice, numeración)
  modelo-root.docx          (vía HTML + LibreOffice, si está disponible)
  modelo-root.epub          (EPUB 3 construido a mano)
La portada va en scripts/portada.py (PDF con sangrado KDP).
Ajuste de extensión: variables de entorno LIBRO_FONT (pt) y LIBRO_LEADING.
"""
import html
import os
import re
import subprocess
import zipfile
from pathlib import Path

LIBRO = Path(__file__).resolve().parent.parent
MANUSCRITO = LIBRO / "manuscrito"
FIGURAS = LIBRO / "figuras"
TITULO = "Modelo ROOT: mi primer LLM"
SUBTITULO = "Cómo implementar tu primer modelo de lenguaje, explicado de manera sencilla y con servicios gratuitos"
AUTOR = "Jon Peciña Iturbe"

# Figuras por capítulo: (fichero, pie) insertadas tras el primer párrafo.
FIG_POR_CAPITULO = {
    "00-introduccion.md": [("aula-inicio.png", "El aula de Modelo ROOT en el servidor Oracle, viva en jpecina.duckdns.org/root/. Captura real de la aplicación."),
                           ("fig-cadena.png", "La cadena completa: la biblioteca, la cocina prestada y la casa de ROOT.")],
    "03-token-tokenizador.md": [("fig-tokens.png", "Una frase cortada en tokens con el tokenizador real de ROOT."),
                                ("aula-tokenizador.png", "El probador de tokenizador del aula, con el mismo texto en español e inglés.")],
    "04-parametros-perceptron.md": [("fig-perceptron.png", "El perceptrón: entradas, pesos y una decisión."),
                                    ("aula-simulaciones.png", "Las simulaciones del aula: perceptrón, XOR y descenso de gradiente.")],
    "05-arquitectura.md": [("aula-arquitectura.png", "El explorador de arquitectura del aula, con los números de ROOT en vivo.")],
    "06-datos-mezcla.md": [("fig-mezcla.png", "La mezcla bilingüe de ROOT y el porqué de cada parte.")],
    "09-entrenamiento.md": [("fig-curva-real.png", "La curva real de validación de ROOT: 115 mediciones en español e inglés hasta el paso 11.444. Datos en datos-validacion.csv."), ("fig-cuota-kaggle.png", "Consumo de la cuota gratuita semanal de Kaggle: en torno a las 30 horas, sin corte por cuota. Las colas y la sesión de datos en CPU no consumen cuota GPU.")],
    "11-ajuste-chatbot.md": [("aula-chat.png", "El chat del aula, abierto desde el 29 de diciembre de 2026 con ROOT respondiendo en CPU, etiquetado como modelo base.")],
    "12-cuantizacion.md": [("fig-cuantizacion.png", "Cuantizar reduce el tamaño del modelo de forma espectacular. El GGUF real Q8_0 de ROOT ocupa 155.297.280 bytes.")],
    "14-aula-interactiva.md": [("aula-lecciones.png", "Las lecciones guiadas del aula, compañeras de este libro.")],
}

def capitulos():
    return sorted(MANUSCRITO.glob("*.md"))

def inline_md(texto):
    """Markdown en línea -> marcado de reportlab (y HTML, compatible)."""
    t = html.escape(texto)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"<font face='Mono' size='9'>\1</font>", t)
    return t

def parse_md(texto):
    """Devuelve lista de (tipo, contenido): h1,h2,h3,p,li,oli,quote,tabla,hr."""
    bloques, parrafo, tabla = [], [], []
    def flush_p():
        if parrafo:
            bloques.append(("p", " ".join(parrafo))); parrafo.clear()
    def flush_t():
        if tabla:
            bloques.append(("tabla", list(tabla))); tabla.clear()
    for linea in texto.splitlines():
        s = linea.strip()
        if s.startswith("|") and s.endswith("|"):
            flush_p()
            celdas = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in celdas):
                continue
            tabla.append(celdas); continue
        flush_t()
        if not s:
            flush_p()
        elif s.startswith("# "):
            flush_p(); bloques.append(("h1", s[2:].strip()))
        elif s.startswith("## "):
            flush_p(); bloques.append(("h2", s[3:].strip()))
        elif s.startswith("### "):
            flush_p(); bloques.append(("h3", s[4:].strip()))
        elif re.match(r"^[-*] ", s):
            flush_p(); bloques.append(("li", s[2:].strip()))
        elif re.match(r"^\d+[.)] ", s):
            flush_p(); bloques.append(("oli", re.sub(r"^\d+[.)] ", "", s)))
        elif s.startswith("> "):
            flush_p(); bloques.append(("quote", s[2:].strip()))
        elif s in ("---", "***"):
            flush_p(); bloques.append(("hr", ""))
        else:
            parrafo.append(s)
    flush_p(); flush_t()
    return bloques

# ---------------------------------------------------------------- PDF
def hacer_pdf():
    from reportlab.lib.pagesizes import inch
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
    from reportlab.lib.colors import HexColor
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                    Spacer, PageBreak, Image, Table, TableStyle,
                                    KeepTogether, NextPageTemplate)
    from reportlab.platypus.tableofcontents import TableOfContents

    F = "/usr/share/fonts/truetype/liberation/"
    pdfmetrics.registerFont(TTFont("Serif", F + "LiberationSerif-Regular.ttf"))
    pdfmetrics.registerFont(TTFont("Serif-Bold", F + "LiberationSerif-Bold.ttf"))
    pdfmetrics.registerFont(TTFont("Serif-Italic", F + "LiberationSerif-Italic.ttf"))
    pdfmetrics.registerFont(TTFont("Serif-BoldItalic", F + "LiberationSerif-BoldItalic.ttf"))
    pdfmetrics.registerFont(TTFont("Sans", F + "LiberationSans-Regular.ttf"))
    pdfmetrics.registerFont(TTFont("Sans-Bold", F + "LiberationSans-Bold.ttf"))
    pdfmetrics.registerFont(TTFont("Mono", F + "LiberationMono-Regular.ttf"))
    pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-Bold",
                                  italic="Serif-Italic", boldItalic="Serif-BoldItalic")

    AZUL = HexColor("#16324f"); NARANJA = HexColor("#c46a12"); GRIS = HexColor("#5a6a7a")
    fs = float(os.environ.get("LIBRO_FONT", "9.4"))
    ld = float(os.environ.get("LIBRO_LEADING", "12.5"))
    W, H = 6 * inch, 9 * inch
    # Márgenes KDP 6x9 (~100 págs): interior generoso para encuadernación.
    MI, ME, MS, MINF = 0.6 * inch, 0.45 * inch, 0.5 * inch, 0.55 * inch
    ancho = W - MI - ME

    estilos = {
        "cuerpo": ParagraphStyle("cuerpo", fontName="Serif", fontSize=fs, leading=ld,
                                 alignment=TA_JUSTIFY, spaceAfter=4, hyphenationLang="es_ES"),
        "h1": ParagraphStyle("h1", fontName="Sans-Bold", fontSize=19, leading=23,
                             textColor=AZUL, spaceBefore=24, spaceAfter=10),
        "h2": ParagraphStyle("h2", fontName="Sans-Bold", fontSize=13.5, leading=17,
                             textColor=AZUL, spaceBefore=11, spaceAfter=5, keepWithNext=1),
        "h3": ParagraphStyle("h3", fontName="Sans-Bold", fontSize=11.5, leading=15,
                             textColor=NARANJA, spaceBefore=12, spaceAfter=5, keepWithNext=1),
        "li": ParagraphStyle("li", parent=None, fontName="Serif", fontSize=fs, leading=ld,
                             alignment=TA_JUSTIFY, leftIndent=16, bulletIndent=4, spaceAfter=4),
        "quote": ParagraphStyle("quote", fontName="Serif-Italic", fontSize=fs, leading=ld,
                                leftIndent=18, rightIndent=18, textColor=GRIS,
                                spaceBefore=6, spaceAfter=8),
        "pie": ParagraphStyle("pie", fontName="Sans", fontSize=8.5, leading=11.5,
                              alignment=TA_CENTER, textColor=GRIS, spaceBefore=4, spaceAfter=12),
        "celda": ParagraphStyle("celda", fontName="Serif", fontSize=9.5, leading=13),
        "celdaH": ParagraphStyle("celdaH", fontName="Sans-Bold", fontSize=9.5, leading=13,
                                 textColor=HexColor("#ffffff")),
        "titulo": ParagraphStyle("titulo", fontName="Sans-Bold", fontSize=30, leading=34,
                                 alignment=TA_CENTER, textColor=AZUL),
        "subtitulo": ParagraphStyle("subtitulo", fontName="Serif-Italic", fontSize=14,
                                    leading=19, alignment=TA_CENTER, textColor=GRIS),
        "autor": ParagraphStyle("autor", fontName="Sans-Bold", fontSize=15, leading=19,
                                alignment=TA_CENTER, textColor=NARANJA),
        "legal": ParagraphStyle("legal", fontName="Serif", fontSize=9.5, leading=14,
                                alignment=TA_JUSTIFY, spaceAfter=6),
        "toc1": ParagraphStyle("toc1", fontName="Sans", fontSize=11, leading=17,
                               textColor=AZUL, leftIndent=6),
    }

    class Libro(BaseDocTemplate):
        def afterFlowable(self, flowable):
            if isinstance(flowable, Paragraph):
                st = flowable.style.name
                if st == "h1":
                    txt = flowable.getPlainText()
                    self.notify("TOCEntry", (0, txt, self.page))
                    self.canv.bookmarkPage(f"cap-{self.page}")
                    self.canv.addOutlineEntry(txt, f"cap-{self.page}", 0, 0)

    def pie_pagina(canv, doc):
        canv.saveState()
        if doc.page > 3:
            canv.setFont("Sans", 8); canv.setFillColor(GRIS)
            canv.drawCentredString(W / 2, 0.45 * inch, str(doc.page))
            canv.setFont("Sans", 7.5)
            if doc.page % 2 == 0:
                canv.drawString(ME, H - 0.45 * inch, "MODELO ROOT: MI PRIMER LLM")
            else:
                canv.drawRightString(W - ME, H - 0.45 * inch, "JON PECIÑA")
        canv.restoreState()

    salida = LIBRO / "modelo-root-interior.pdf"
    doc = Libro(str(salida), pagesize=(W, H), title=TITULO, author=AUTOR,
                subject=SUBTITULO, keywords="LLM, inteligencia artificial, Kaggle, Oracle, modelo de lenguaje")
    marco_par = Frame(MI, MINF, ancho, H - MS - MINF, id="par")
    marco_impar = Frame(ME, MINF, ancho, H - MS - MINF, id="impar")
    doc.addPageTemplates([PageTemplate(id="par", frames=[marco_par], onPage=pie_pagina),
                          PageTemplate(id="impar", frames=[marco_impar], onPage=pie_pagina)])

    historia = []
    # Portadilla
    historia += [Spacer(1, 1.7 * inch),
                 Paragraph("Modelo ROOT", estilos["titulo"]),
                 Paragraph("mi primer LLM", ParagraphStyle("t2", parent=estilos["titulo"],
                           fontSize=22, textColor=NARANJA)),
                 Spacer(1, 0.35 * inch),
                 Paragraph(SUBTITULO, estilos["subtitulo"]),
                 Spacer(1, 1.1 * inch),
                 Paragraph(AUTOR.upper(), estilos["autor"]),
                 PageBreak()]
    # Página legal
    historia += [Spacer(1, 0.6 * inch),
        Paragraph(f"<b>{TITULO}</b>", estilos["legal"]),
        Paragraph(SUBTITULO, estilos["legal"]),
        Paragraph(f"© 2026 {AUTOR} (jpecina). Todos los derechos reservados.", estilos["legal"]),
        Paragraph("Este libro es un diario de construcción real. La primera edición se escribió el "
                  "27 de diciembre de 2026, con el aula viva y el modelo aún sin entrenar; esta "
                  "actualización, del 29 de diciembre de 2026, incorpora el entrenamiento ya "
                  "terminado: 11.444 pasos, 2.999.975.936 tokens y validación final ES 3,1707 / "
                  "EN 3,1062, dentro de las horas gratuitas semanales de Kaggle. El aula vive en "
                  "jpecina.duckdns.org/root/ y el código en github.com/jpecinagithub/modelo-root. "
                  "Esta actualización menor, también del 29 de diciembre de 2026, cierra el "
                  "despliegue en Oracle ya medido: GGUF Q8_0 de 155.297.280 bytes, chat abierto "
                  "en CPU a 105,7 tokens por segundo en español y 109,2 en inglés, con unos "
                  "216 MiB de RAM; todo lo que el libro presenta como estimación está "
                  "etiquetado como estimación.", estilos["legal"]),
        Paragraph("Las capturas de pantalla son de la aplicación del propio proyecto. Los diagramas "
                  "son originales. Las fuentes de datos citadas pertenecen a sus respectivos "
                  "proyectos y se usan según sus licencias, explicadas en el capítulo 7.", estilos["legal"]),
        Paragraph("Kaggle, Hugging Face, Oracle, GitHub y Amazon son marcas de sus respectivos "
                  "propietarios. Este libro no está afiliado a esas empresas.", estilos["legal"]),
        PageBreak()]
    # Índice
    historia += [Paragraph("Índice", ParagraphStyle("tocTitulo", parent=estilos["h1"]))]
    toc = TableOfContents()
    toc.levelStyles = [estilos["toc1"]]
    toc.dotsMinLevel = 0
    historia += [toc, PageBreak()]

    for ruta in capitulos():
        bloques = parse_md(ruta.read_text(encoding="utf-8"))
        figs = list(FIG_POR_CAPITULO.get(ruta.name, []))
        parrafos_vistos = 0
        for tipo, contenido in bloques:
            if tipo == "h1":
                historia.append(Paragraph(inline_md(contenido), estilos["h1"]))
            elif tipo in ("h2", "h3"):
                historia.append(Paragraph(inline_md(contenido), estilos[tipo]))
            elif tipo == "p":
                historia.append(Paragraph(inline_md(contenido), estilos["cuerpo"]))
                parrafos_vistos += 1
                if parrafos_vistos == 1 and figs:
                    for fichero, pie in figs:
                        img = FIGURAS / fichero
                        if img.exists():
                            from PIL import Image as PILImage
                            iw, ih = PILImage.open(img).size
                            w = ancho
                            h = w * ih / iw
                            if h > 4.3 * inch:
                                h = 4.3 * inch; w = h * iw / ih
                            historia.append(KeepTogether([
                                Image(str(img), width=w, height=h),
                                Paragraph(inline_md(pie), estilos["pie"])]))
            elif tipo == "li":
                historia.append(Paragraph(inline_md(contenido), estilos["li"], bulletText="•"))
            elif tipo == "oli":
                historia.append(Paragraph(inline_md(contenido), estilos["li"], bulletText="–"))
            elif tipo == "quote":
                historia.append(Paragraph(inline_md(contenido), estilos["quote"]))
            elif tipo == "hr":
                historia.append(Spacer(1, 10))
            elif tipo == "tabla" and contenido:
                filas = []
                for i, fila in enumerate(contenido):
                    est = estilos["celdaH"] if i == 0 else estilos["celda"]
                    filas.append([Paragraph(inline_md(c), est) for c in fila])
                n = max(len(f) for f in filas)
                t = Table(filas, colWidths=[ancho / n] * n, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), AZUL),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#ffffff"), HexColor("#f4f1ea")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, GRIS),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                historia += [Spacer(1, 4), t, Spacer(1, 10)]
        historia.append(PageBreak())

    doc.multiBuild(historia)
    print("PDF:", salida)
    return salida

# ---------------------------------------------------------------- HTML/DOCX/EPUB
def capitulo_html(ruta):
    bloques = parse_md(ruta.read_text(encoding="utf-8"))
    out, figs, vistos = [], list(FIG_POR_CAPITULO.get(ruta.name, [])), 0
    for tipo, c in bloques:
        if tipo == "h1": out.append(f"<h1>{inline_md(c)}</h1>")
        elif tipo == "h2": out.append(f"<h2>{inline_md(c)}</h2>")
        elif tipo == "h3": out.append(f"<h3>{inline_md(c)}</h3>")
        elif tipo == "p":
            out.append(f"<p>{inline_md(c)}</p>"); vistos += 1
            if vistos == 1:
                for fichero, pie in figs:
                    if (FIGURAS / fichero).exists():
                        out.append(f"<figure><img src='figuras/{fichero}' alt=''/><figcaption>{inline_md(pie)}</figcaption></figure>")
        elif tipo == "li": out.append(f"<ul><li>{inline_md(c)}</li></ul>")
        elif tipo == "oli": out.append(f"<ol><li>{inline_md(c)}</li></ol>")
        elif tipo == "quote": out.append(f"<blockquote>{inline_md(c)}</blockquote>")
        elif tipo == "tabla" and c:
            filas = "".join("<tr>" + "".join(f"<{'th' if i==0 else 'td'}>{inline_md(x)}</{'th' if i==0 else 'td'}>" for x in f) + "</tr>"
                            for i, f in enumerate(c))
            out.append(f"<table>{filas}</table>")
    return "\n".join(out)

def hacer_docx():
    try:
        from docx import Document
        from docx.shared import Inches, Pt
    except ImportError:
        print("DOCX no generado: falta python-docx en el venv")
        return
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(6), Inches(9)
    sec.left_margin = sec.right_margin = Inches(0.6)
    estilo = doc.styles["Normal"]
    estilo.font.name = "Georgia"; estilo.font.size = Pt(10.5)
    def limpio(t):
        t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", t)
        return t.replace("**", "").replace("`", "")
    doc.add_heading(TITULO, level=0)
    doc.add_paragraph(SUBTITULO)
    doc.add_paragraph(AUTOR)
    for ruta in capitulos():
        figs = list(FIG_POR_CAPITULO.get(ruta.name, [])); vistos = 0
        for tipo, c in parse_md(ruta.read_text(encoding="utf-8")):
            if tipo == "h1":
                doc.add_page_break(); doc.add_heading(limpio(c), level=1)
            elif tipo == "h2": doc.add_heading(limpio(c), level=2)
            elif tipo == "h3": doc.add_heading(limpio(c), level=3)
            elif tipo == "p":
                doc.add_paragraph(limpio(c)); vistos += 1
                if vistos == 1:
                    for fichero, pie in figs:
                        if (FIGURAS / fichero).exists():
                            doc.add_picture(str(FIGURAS / fichero), width=Inches(4.6))
                            doc.add_paragraph(pie)
            elif tipo == "li": doc.add_paragraph(limpio(c), style="List Bullet")
            elif tipo == "oli": doc.add_paragraph(limpio(c), style="List Number")
            elif tipo == "quote": doc.add_paragraph(limpio(c), style="Intense Quote")
            elif tipo == "tabla" and c:
                t = doc.add_table(rows=len(c), cols=max(len(f) for f in c))
                t.style = "Light Grid Accent 1"
                for i, fila in enumerate(c):
                    for j, celda in enumerate(fila):
                        t.cell(i, j).text = limpio(celda)
    salida = LIBRO / "modelo-root.docx"
    doc.save(str(salida))
    print("DOCX:", salida)

def hacer_epub():
    salida = LIBRO / "modelo-root.epub"
    caps = capitulos()
    items, spine, nav = [], [], []
    with zipfile.ZipFile(salida, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",
                   '<?xml version="1.0"?><container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                   '<rootfiles><rootfile full-path="OEBPS/content.opf" '
                   'media-type="application/oebps-package+xml"/></rootfiles></container>')
        for i, ruta in enumerate(caps):
            nombre = f"cap{i:02d}.xhtml"
            titulo = ruta.stem
            for tipo, c in parse_md(ruta.read_text(encoding="utf-8")):
                if tipo == "h1":
                    titulo = c; break
            xhtml = ('<?xml version="1.0" encoding="utf-8"?>'
                     '<html xmlns="http://www.w3.org/1999/xhtml"><head>'
                     f"<title>{html.escape(titulo)}</title>"
                     "<style>body{font-family:serif;line-height:1.5} img{max-width:100%} "
                     "figcaption{font-size:small;color:#555;text-align:center}</style></head><body>"
                     + capitulo_html(ruta) + "</body></html>")
            z.writestr(f"OEBPS/{nombre}", xhtml)
            items.append(f'<item id="cap{i}" href="{nombre}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="cap{i}"/>')
            nav.append(f'<li><a href="{nombre}">{html.escape(titulo)}</a></li>')
        for img in sorted(f for f in FIGURAS.glob("*.png") if not f.name.startswith("_") and f.name != "fig-perdida-esquema.png"):
            z.write(img, f"OEBPS/figuras/{img.name}")
            items.append(f'<item id="img-{img.stem}" href="figuras/{img.name}" media-type="image/png"/>')
        portada = LIBRO / "portada-ebook.jpg"
        if portada.exists():
            z.write(portada, "OEBPS/portada.jpg")
            items.append('<item id="portada" href="portada.jpg" media-type="image/jpeg" properties="cover-image"/>')
        navx = ('<?xml version="1.0" encoding="utf-8"?>'
                '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
                f"<head><title>Índice</title></head><body><nav epub:type='toc'><h1>Índice</h1><ol>"
                + "".join(nav) + "</ol></nav></body></html>")
        z.writestr("OEBPS/nav.xhtml", navx)
        opf = ('<?xml version="1.0" encoding="utf-8"?>'
               '<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="uid" version="3.0">'
               '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
               f"<dc:identifier id='uid'>urn:uuid:modelo-root-jpecina-2026</dc:identifier>"
               f"<dc:title>{TITULO}</dc:title><dc:creator>{AUTOR}</dc:creator>"
               "<dc:language>es</dc:language><dc:date>2026-12-29</dc:date>"
               '<meta name="cover" content="portada"/>'
               f"<dc:description>{SUBTITULO}</dc:description></metadata>"
               "<manifest>" + "".join(items) +
               '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
               "</manifest><spine>" + "".join(spine) + "</spine></package>")
        z.writestr("OEBPS/content.opf", opf)
    print("EPUB:", salida)

if __name__ == "__main__":
    hacer_pdf()
    hacer_docx()
    hacer_epub()
