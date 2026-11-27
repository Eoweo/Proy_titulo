"""Convierte los Markdown de docs/ en Word (y PDF si hay LibreOffice). La carpeta docs/ no viene
en el repositorio: los documentos se entregan aparte.

El texto se escribe una sola vez en Markdown. Este script lo pasa a .docx con pandoc y después
ajusta el formato del grupo: texto justificado, tablas con encabezado amarillo y figuras al ancho
de la página.

Uso (desde la raíz del repositorio):
    python src/cierre/construir_documentos.py                  todos los .md de docs/
    python src/cierre/construir_documentos.py Informe_final_BESS_v2.md
Requiere pandoc y python-docx.
"""
from pathlib import Path
import shutil
import subprocess
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DOCS = Path(__file__).resolve().parents[2] / "docs"
AMARILLO, TINTA = "FFD310", RGBColor(0x1F, 0x2A, 0x37)
ANCHO_UTIL_CM = 16.0


def sombrear(celda, color):
    tcpr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcpr.append(shd)


def bordes(tabla):
    tblpr = tabla._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), "BFC7CF")
        b.append(e)
    tblpr.append(b)


def formato(ruta):
    d = Document(ruta)
    for s in d.sections:
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.5)
        s.top_margin = s.bottom_margin = Cm(2.5)
    for nombre in ("Normal", "Body Text", "First Paragraph", "Compact", "Table Caption", "Image Caption"):
        if nombre in [st.name for st in d.styles]:
            st = d.styles[nombre]
            st.font.name, st.font.size = "Calibri", Pt(11)
            st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    for p in d.paragraphs:
        estilo = p.style.name
        if estilo.startswith("Heading") or estilo in ("Title", "Subtitle", "Author", "Date"):
            for r in p.runs:
                r.font.color.rgb = TINTA
                r.font.name = "Calibri"
            continue
        if estilo == "Source Code":                       # bloques de código: a la izquierda y en monoespaciada
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for r in p.runs:
                r.font.name, r.font.size = "Consolas", Pt(8.5)
            continue
        tiene_imagen = bool(p._p.findall(".//" + qn("w:drawing")))
        if tiene_imagen or estilo in ("Image Caption", "Table Caption", "Captioned Figure"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.font.size = Pt(9.5)
                r.italic = estilo in ("Image Caption", "Table Caption")
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY          # el texto siempre justificado
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.12
    for forma in d.inline_shapes:
        if forma.width > Cm(ANCHO_UTIL_CM):
            razon = forma.height / forma.width
            forma.width = Cm(ANCHO_UTIL_CM)
            forma.height = int(Cm(ANCHO_UTIL_CM) * razon)
    for t in d.tables:
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        bordes(t)
        for i, fila in enumerate(t.rows):
            for c in fila.cells:
                if i == 0:
                    sombrear(c, AMARILLO)
                for p in c.paragraphs:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    p.paragraph_format.space_after = Pt(2)
                    p.paragraph_format.keep_with_next = i < len(t.rows) - 1 and len(t.rows) <= 12
                    for r in p.runs:
                        r.font.size = Pt(9.5)
                        r.font.bold = i == 0
    d.save(ruta)


def construir(md):
    docx = md.with_suffix(".docx")
    subprocess.run(["pandoc", str(md), "-o", str(docx), "--from", "markdown+pipe_tables+table_captions+implicit_figures",
                    "--resource-path", str(md.parent)], check=True)
    formato(docx)
    print("  ", docx.name)
    oficina = shutil.which("soffice") or shutil.which("libreoffice")
    if oficina:
        subprocess.run([oficina, "--headless", "--convert-to", "pdf", "--outdir", str(md.parent), str(docx)],
                       check=False, capture_output=True)
        print("  ", docx.with_suffix(".pdf").name)


if __name__ == "__main__":
    nombres = sys.argv[1:] or sorted(p.name for p in DOCS.glob("*.md"))
    for n in nombres:
        construir(DOCS / n)
