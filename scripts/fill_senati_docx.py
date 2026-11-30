"""
Genera desde cero el entregable final SENATI PIAD-528 preservando el formato oficial.
Usa python-docx sin depender de una plantilla .docx previa.
"""
from __future__ import annotations

import os
import subprocess

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Cm

# ── Rutas ─────────────────────────────────────────────────────────────────────
ROOT_DIR   = r"C:\Users\Usuario\Desktop\ENTRENAMIENTO"
OUT_DOCX   = os.path.join(ROOT_DIR, "PIAD-528_ENTREGABLE_FINAL_MORA_CHRISTIAN.docx")
OUT_PDF    = os.path.join(ROOT_DIR, "PIAD-528_ENTREGABLE_FINAL_MORA_CHRISTIAN.pdf")
ASSETS_DIR = os.path.join(ROOT_DIR, "muniyau-ml", "assets")

TEMA_TEXT = (
    "Implementación de un sistema automatizado de gestión documental y selección de "
    "currículos mediante machine learning en una municipalidad"
)

# ── Colores corporativos SENATI ───────────────────────────────────────────────
SENATI_NAVY   = RGBColor(0x00, 0x33, 0x66)   # azul marino oficial
SENATI_ORANGE = RGBColor(0xF0, 0x80, 0x00)   # naranja oficial
BLACK         = RGBColor(0,    0,    0)
WHITE         = RGBColor(255,  255,  255)
GRAY_BG       = RGBColor(0xD9, 0xE2, 0xF3)   # azul pálido encabezados tabla


# ═══════════════════════════════════════════════════════════════════════════════
# Utilidades de bajo nivel
# ═══════════════════════════════════════════════════════════════════════════════
def _set_shading(cell, fill_hex: str = "D9E2F3") -> None:
    tc = cell._tc
    tcPr = tc.find(qn("w:tcPr"))
    if tcPr is None:
        tcPr = OxmlElement("w:tcPr")
        tc.insert(0, tcPr)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def _set_cell_margins(cell, top=100, bottom=100, left=130, right=130) -> None:
    tc = cell._tc
    tcPr = tc.find(qn("w:tcPr"))
    if tcPr is None:
        tcPr = OxmlElement("w:tcPr")
        tc.insert(0, tcPr)
    old = tcPr.find(qn("w:tcMar"))
    if old is not None:
        tcPr.remove(old)
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def _set_table_margins(table, top=100, bottom=100, left=130, right=130) -> None:
    for row in table.rows:
        for cell in row.cells:
            _set_cell_margins(cell, top, bottom, left, right)


def _set_row_height(row, twips: int = 400, rule: str = "atLeast") -> None:
    trPr = row._tr.find(qn("w:trPr"))
    if trPr is None:
        trPr = OxmlElement("w:trPr")
        row._tr.insert(0, trPr)
    old = trPr.find(qn("w:trHeight"))
    if old is not None:
        trPr.remove(old)
    h = OxmlElement("w:trHeight")
    h.set(qn("w:val"), str(twips))
    h.set(qn("w:hRule"), rule)
    trPr.append(h)


def _set_col_width(table, col_idx: int, width_cm: float) -> None:
    twips = int(width_cm * 567)  # 1 cm = 567 twips
    for row in table.rows:
        cell = row.cells[col_idx]
        tc = cell._tc
        tcPr = tc.find(qn("w:tcPr"))
        if tcPr is None:
            tcPr = OxmlElement("w:tcPr")
            tc.insert(0, tcPr)
        tcW = tcPr.find(qn("w:tcW"))
        if tcW is None:
            tcW = OxmlElement("w:tcW")
            tcPr.insert(0, tcW)
        tcW.set(qn("w:w"), str(twips))
        tcW.set(qn("w:type"), "dxa")


def _remove_table_borders(table) -> None:
    """Quita todos los bordes de una tabla."""
    tbl = table._tbl
    tblPr = tbl.find(qn("w:tblPr"))
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl.insert(0, tblPr)
    old_bord = tblPr.find(qn("w:tblBorders"))
    if old_bord is not None:
        tblPr.remove(old_bord)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)


def _set_table_border(table, color_hex="003366", size=6) -> None:
    tbl = table._tbl
    tblPr = tbl.find(qn("w:tblPr"))
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl.insert(0, tblPr)
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:color"), color_hex)
        borders.append(el)
    tblPr.append(borders)


def _p(bold=False, size_pt=10.0, color=BLACK, align=None,
       space_before=0, space_after=4, text="") -> None:
    """Factory helper: not standalone — used inside doc.add_paragraph approach."""
    pass


def _run(paragraph, text: str, bold=False, italic=False, size_pt=10.0,
         color=BLACK, font="Arial") -> None:
    r = paragraph.add_run(text)
    r.font.name  = font
    r.font.size  = Pt(size_pt)
    r.bold       = bold
    r.italic     = italic
    r.font.color.rgb = color


def _para(doc_or_cell, text: str = "", bold=False, italic=False,
          size_pt=10.0, color=BLACK, align=WD_ALIGN_PARAGRAPH.LEFT,
          space_before=0, space_after=4, line_spacing=None) -> None:
    if hasattr(doc_or_cell, "add_paragraph"):
        p = doc_or_cell.add_paragraph()
    else:
        p = doc_or_cell.paragraphs[0] if doc_or_cell.paragraphs else doc_or_cell.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after  = Pt(space_after)
    if line_spacing:
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(line_spacing)
    if text:
        _run(p, text, bold=bold, italic=italic, size_pt=size_pt, color=color)
    return p


def _cell_text(cell, text: str, bold=False, size_pt=10.0, color=BLACK,
               align=WD_ALIGN_PARAGRAPH.LEFT, space_before=5, space_after=5) -> None:
    p = cell.paragraphs[0]
    p.clear()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after  = Pt(space_after)
    _run(p, text, bold=bold, size_pt=size_pt, color=color)


# ═══════════════════════════════════════════════════════════════════════════════
# Secciones del documento
# ═══════════════════════════════════════════════════════════════════════════════
def build_cover(doc: Document) -> None:
    """Portada institucional con logotipo y datos del estudiante."""
    # ── Encabezado azul marino ───────────────────────────────────────────────
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_border(tbl, "003366", 12)
    cell = tbl.cell(0, 0)
    _set_shading(cell, "003366")
    _set_cell_margins(cell, top=180, bottom=180, left=200, right=200)

    p_title = cell.paragraphs[0]
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after  = Pt(0)
    r_t = p_title.add_run("SENATI")
    r_t.font.name = "Arial"
    r_t.font.size = Pt(26)
    r_t.bold = True
    r_t.font.color.rgb = WHITE

    p_sub = cell.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(2)
    p_sub.paragraph_format.space_after  = Pt(0)
    r_s = p_sub.add_run("SERVICIO NACIONAL DE ADIESTRAMIENTO EN TRABAJO INDUSTRIAL")
    r_s.font.name = "Arial"
    r_s.font.size = Pt(10)
    r_s.bold = True
    r_s.font.color.rgb = RGBColor(0xFF, 0xCC, 0x00)   # amarillo dorado

    doc.add_paragraph()  # espacio

    # ── Datos en tabla ────────────────────────────────────────────────────────
    info = doc.add_table(rows=5, cols=4)
    _set_table_border(info, "003366", 4)
    _set_table_margins(info, top=90, bottom=90, left=130, right=130)

    headers = [
        ("ESTUDIANTE:", "MORA DAMIAN CHRISTIAN ALFREDO", "ID:", "1556590"),
        ("ESCUELA:", "ETIA – Escuela de Tecnologías de la Información", "", ""),
        ("CARRERA:", "INGENIERÍA DE SOFTWARE CON INTELIGENCIA ARTIFICIAL", "SEMESTRE:", "V"),
        ("MÓDULO:", "PIAD-528 – TALLER DE DESARROLLO DE APLICACIONES CON MACHINE LEARNING", "", ""),
        ("TEMA:", TEMA_TEXT, "", ""),
    ]
    widths = [3.0, 10.5, 2.5, 2.0]
    for ci, w in enumerate(widths):
        _set_col_width(info, ci, w)

    for ri, (lbl1, val1, lbl2, val2) in enumerate(headers):
        _set_shading(info.cell(ri, 0), "D9E2F3")
        _cell_text(info.cell(ri, 0), lbl1, bold=True, size_pt=9.5, color=SENATI_NAVY)
        # Merge cols 1-3 when no second label
        if lbl2:
            _cell_text(info.cell(ri, 1), val1, size_pt=9.5)
            _set_shading(info.cell(ri, 2), "D9E2F3")
            _cell_text(info.cell(ri, 2), lbl2, bold=True, size_pt=9.5, color=SENATI_NAVY)
            _cell_text(info.cell(ri, 3), val2, bold=True, size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        else:
            merged = info.cell(ri, 1).merge(info.cell(ri, 2)).merge(info.cell(ri, 3))
            _cell_text(merged, val1, bold=(ri == 4), size_pt=9.5)

    doc.add_paragraph()


def _section_banner(doc: Document, num: str, title: str) -> None:
    """Fila azul de encabezado de sección (estilo SENATI)."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_border(tbl, "003366", 4)
    cell = tbl.cell(0, 0)
    _set_shading(cell, "003366")
    _set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"{num}. {title}")
    r.font.name = "Arial"
    r.font.size = Pt(11)
    r.bold = True
    r.font.color.rgb = WHITE
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def build_section1_preguntas(doc: Document) -> None:
    """1. DEFINIR — Problematica, Solución y Preguntas Guía."""
    _section_banner(doc, "1", "DEFINIR")

    # Texto introductorio problemática
    p_intro = doc.add_paragraph()
    p_intro.paragraph_format.space_before = Pt(6)
    p_intro.paragraph_format.space_after  = Pt(4)
    _run(p_intro, "Problemática identificada: ", bold=True, size_pt=10.0, color=SENATI_NAVY)
    _run(p_intro,
         "La Municipalidad Provincial de Yau gestiona sus trámites administrativos y convocatorias "
         "de forma manual, provocando largas colas, errores de derivación documental, falta de "
         "visibilidad operativa y baja transparencia hacia el ciudadano. La evaluación manual de "
         "currículos CAS carece de criterios homogéneos.",
         size_pt=10.0)

    p_sol = doc.add_paragraph()
    p_sol.paragraph_format.space_before = Pt(2)
    p_sol.paragraph_format.space_after  = Pt(8)
    _run(p_sol, "Solución propuesta: ", bold=True, size_pt=10.0, color=SENATI_NAVY)
    _run(p_sol,
         "MuniYau ML — plataforma web con FastAPI, scikit-learn y SQLite (3FN) que integra "
         "cuatro modelos de Machine Learning: enrutamiento NLP (100% Acc.), priorización GBDT "
         "(ROC-AUC 92.5%), estimación de SLA (R² 0.978) y selección de CVs CAS (81.7% Acc.).",
         size_pt=10.0)

    # Sub-banner preguntas
    p_qh = doc.add_paragraph()
    p_qh.paragraph_format.space_before = Pt(0)
    p_qh.paragraph_format.space_after  = Pt(6)
    _run(p_qh, "Respuestas a preguntas guía", bold=True, size_pt=11.0, color=SENATI_NAVY)

    p_lead = doc.add_paragraph()
    _run(p_lead,
         "Durante el análisis y estudio del caso práctico, debes obtener las respuestas a las "
         "interrogantes:", bold=True, size_pt=10.0)
    p_lead.paragraph_format.space_after = Pt(6)

    preguntas = [
        (
            "Pregunta 01",
            "¿Cuáles son los principales trámites que generan más retrasos y frustración entre los ciudadanos en la municipalidad?",
            [
                "Licencias de Edificación y Habilitación Urbana (GDU): expedientes técnicos complejos con revisión de planos e inspección en campo (SLA TUPA hasta 15 días).",
                "Certificados de Inspección Técnica de Seguridad ITSE (GRD): alta demanda comercial y necesidad de programar inspectores de Defensa Civil.",
                "Licencias de Funcionamiento Comercial (GDE): demoras por requisitos incompletos o derivación errónea desde Mesa de Partes.",
                "Fraccionamiento de Impuesto Predial (GAT) y Copias de Partidas / Registro Civil (SG): trámites de alto volumen que saturan ventanillas.",
            ],
        ),
        (
            "Pregunta 02",
            "¿Qué datos históricos son necesarios para entrenar el modelo de machine learning y cómo se pueden recolectar de manera efectiva?",
            [
                "Datos del expediente: asunto y descripción textual, tipo de trámite TUPA, área competente, número de folios, canal de ingreso y completitud documental.",
                "Variables operativas y de tiempo: carga diaria del área receptora, días transcurridos desde el ingreso y tiempo real de resolución histórica.",
                "Datos de RRHH (CAS): perfil del puesto, texto del currículo, años de experiencia, grado académico y certificaciones.",
                "Recolección efectiva: digitalización estructurada en Mesa de Partes, logs automáticos de estados en BD relacional (3FN) y enmascaramiento de DNI (Ley N.° 29733).",
            ],
        ),
        (
            "Pregunta 03",
            "¿Qué métricas se utilizarán para evaluar la efectividad del sistema de machine learning implementado?",
            [
                "Enrutamiento documental y selección de CVs: Accuracy (100% y 81.7%), Precision, Recall y F1-Macro en partición de prueba 80/20.",
                "Priorización predictiva de trámites críticos: F1-Macro (70.9%), ROC-AUC multiclase OVR (92.5%) y matriz de confusión.",
                "Estimación de tiempo de atención: Error Absoluto Medio MAE (0.70 días), RMSE (0.86 días) y coeficiente de determinación R² (0.978).",
                "Impacto operativo municipal: tiempo promedio de atención, porcentaje de trámites fuera de plazo TUPA y satisfacción ciudadana.",
            ],
        ),
        (
            "Pregunta 04",
            "¿Cómo se garantizará la aceptación y uso del nuevo sistema por parte del personal de la municipalidad?",
            [
                "Alineación al flujo TUPA vigente: Mesa de Partes, Especialista de Área y RRHH conservan sus etapas habituales sin duplicar registros.",
                "Interfaz web ligera e intuitiva: accesible desde cualquier navegador de los equipos existentes sin instalaciones complejas.",
                "Capacitación práctica por roles (RBAC) y acompañamiento en marcha blanca para reducir la curva de aprendizaje.",
                "Explicabilidad del modelo: el sistema muestra el porcentaje de riesgo y motivo de prioridad para generar confianza técnica en el personal.",
            ],
        ),
        (
            "Pregunta 05",
            "¿Qué mecanismos de feedback se establecerán para ajustar el sistema en función de la experiencia del ciudadano y del personal?",
            [
                "Calificación ciudadana (1 a 5 estrellas) y comentarios sobre la claridad y puntualidad de las alertas recibidas en el portal.",
                "Validación operativa del personal: el especialista confirma o corrige la prioridad real del expediente atendido en el módulo de Feedback.",
                "Reentrenamiento incremental (/api/ml/retrain): los casos confirmados se integran al dataset histórico para recalibrar los modelos ante cambios de demanda.",
            ],
        ),
    ]

    for q_label, q_title, bullets in preguntas:
        # Tabla de 2 filas: encabezado de pregunta + respuesta
        tq = doc.add_table(rows=2, cols=2)
        _set_table_border(tq, "003366", 4)
        _set_table_margins(tq, top=100, bottom=100, left=130, right=130)

        # Fila 0: label | título de pregunta
        _set_col_width(tq, 0, 3.0)
        _set_col_width(tq, 1, 14.5)
        _set_shading(tq.cell(0, 0), "D9E2F3")
        _cell_text(tq.cell(0, 0), q_label + ":", bold=True, size_pt=10.0,
                   color=SENATI_NAVY, align=WD_ALIGN_PARAGRAPH.LEFT)
        _cell_text(tq.cell(0, 1), q_title, bold=True, size_pt=10.0)
        _set_row_height(tq.rows[0], 440)

        # Fila 1: celda combinada con bullets
        merged = tq.cell(1, 0).merge(tq.cell(1, 1))
        p_first = merged.paragraphs[0]
        p_first.clear()
        p_first.paragraph_format.space_before = Pt(5)
        p_first.paragraph_format.space_after  = Pt(4)
        for i, bullet in enumerate(bullets):
            if i == 0:
                _run(p_first, f"• {bullet}", size_pt=9.5)
            else:
                pb = merged.add_paragraph()
                pb.paragraph_format.space_before = Pt(3)
                pb.paragraph_format.space_after  = Pt(3)
                pb.paragraph_format.left_indent  = Inches(0.1)
                _run(pb, f"• {bullet}", size_pt=9.5)
        # espacio final
        pe = merged.add_paragraph()
        pe.paragraph_format.space_before = Pt(0)
        pe.paragraph_format.space_after  = Pt(4)
        _set_row_height(tq.rows[1], 600)

        doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build_section2_cronograma(doc: Document) -> None:
    """2. MEDIR — Cronograma y Recursos."""
    _section_banner(doc, "2", "MEDIR")

    p_cr = doc.add_paragraph()
    _run(p_cr, "Cronograma de actividades", bold=True, size_pt=10.5, color=SENATI_NAVY)
    p_cr.paragraph_format.space_before = Pt(6)
    p_cr.paragraph_format.space_after  = Pt(4)

    # 9 columnas: N°, Actividad, 6 fechas, Total
    n_cols = 9
    tbl = doc.add_table(rows=8, cols=n_cols)
    _set_table_border(tbl, "003366", 4)
    _set_table_margins(tbl, top=90, bottom=90, left=100, right=100)

    # Encabezados
    headers = ["N°", "Actividad", "16/11", "19/11", "22/11", "25/11", "28/11", "30/11", "Total"]
    _set_col_width(tbl, 0, 0.6)
    _set_col_width(tbl, 1, 7.0)
    for ci in range(2, 8):
        _set_col_width(tbl, ci, 1.1)
    _set_col_width(tbl, 8, 1.0)

    for ci, hdr in enumerate(headers):
        _set_shading(tbl.cell(0, ci), "003366")
        p = tbl.cell(0, ci).paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after  = Pt(5)
        _run(p, hdr, bold=True, size_pt=9.0, color=WHITE)

    actividades = [
        ("1", "Analizar problemática de Yau y diseñar esquema BD 3FN", [1, 0, 0, 0, 0, 0]),
        ("2", "Generar dataset histórico y entrenar 4 modelos ML (scikit-learn)", [1, 1, 0, 0, 0, 0]),
        ("3", "Desarrollar API REST FastAPI, RBAC y protección Ley 29733", [0, 1, 1, 0, 0, 0]),
        ("4", "Implementar interfaz web: panel, alertas y selección CVs CAS", [0, 0, 1, 1, 0, 0]),
        ("5", "Ejecutar pruebas automatizadas (pytest) y contenedor Docker", [0, 0, 0, 1, 1, 0]),
        ("6", "Elaborar diagramas, capturas y entregable final SENATI", [0, 0, 0, 0, 1, 1]),
    ]
    for ri, (num, act, marks) in enumerate(actividades):
        row = tbl.rows[ri + 1]
        _set_row_height(row, 400)
        _cell_text(tbl.cell(ri+1, 0), num, size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        _cell_text(tbl.cell(ri+1, 1), act, size_pt=9.5)
        for ci, m in enumerate(marks):
            if m:
                _cell_text(tbl.cell(ri+1, 2+ci), "✔", bold=True, size_pt=9.5,
                           color=SENATI_NAVY, align=WD_ALIGN_PARAGRAPH.CENTER)
        _cell_text(tbl.cell(ri+1, 8), str(sum(marks)), bold=True, size_pt=9.5,
                   align=WD_ALIGN_PARAGRAPH.CENTER, color=SENATI_NAVY)

    # Fila totales
    _set_shading(tbl.cell(7, 0), "D9E2F3")
    merged_total = tbl.cell(7, 0).merge(tbl.cell(7, 1))
    _cell_text(merged_total, "Días acumulados por sesión:", bold=True, size_pt=9.5,
               color=SENATI_NAVY, align=WD_ALIGN_PARAGRAPH.RIGHT)
    for ci, val in enumerate(["2", "2", "2", "2", "2", "2", "12"]):
        _set_shading(tbl.cell(7, 2+ci), "D9E2F3")
        _cell_text(tbl.cell(7, 2+ci), val, bold=True, size_pt=9.5,
                   color=SENATI_NAVY, align=WD_ALIGN_PARAGRAPH.CENTER)

    doc.add_paragraph()

    # ── Recursos Necesarios ───────────────────────────────────────────────────
    p_rec = doc.add_paragraph()
    _run(p_rec, "Recursos necesarios", bold=True, size_pt=10.5, color=SENATI_NAVY)
    p_rec.paragraph_format.space_before = Pt(4)
    p_rec.paragraph_format.space_after  = Pt(4)

    recursos = [
        ("Máquinas / Equipos", [
            "Computadora de escritorio: AMD Ryzen 5 2600 (6 núcleos), 32 GB RAM, RTX 2060 6 GB, Windows 11 64 bits",
            "Monitor LED de 24 pulgadas",
            "Router con servicio de internet 100 Mbps",
            "Teléfono inteligente para validar diseño adaptable",
        ]),
        ("Herramientas / Software", [
            "Visual Studio Code (editor de código y depuración)",
            "Python 3.15, scikit-learn, FastAPI, Uvicorn y pytest",
            "SQLite 3 y navegador Chrome/Edge con DevTools",
            "Docker Desktop y Git para empaquetado y versionado",
        ]),
        ("Materiales / Servicios", [
            "Dataset histórico simulado: 1,200 trámites y 300 CVs CAS",
            "Normativa de referencia: TUPA, Ley N.° 29733 y Ley N.° 27806",
            "Plantilla oficial del Trabajo Final SENATI (PIAD-528)",
            "Servicio de energía eléctrica e internet banda ancha",
        ]),
    ]

    for group_title, items in recursos:
        tr = doc.add_table(rows=len(items)+1, cols=2)
        _set_table_border(tr, "003366", 4)
        _set_table_margins(tr, top=85, bottom=85, left=115, right=115)
        _set_col_width(tr, 0, 13.5)
        _set_col_width(tr, 1, 2.0)
        _set_shading(tr.cell(0, 0), "003366")
        _cell_text(tr.cell(0, 0), group_title, bold=True, size_pt=10.0, color=WHITE)
        _set_shading(tr.cell(0, 1), "003366")
        _cell_text(tr.cell(0, 1), "Cant.", bold=True, size_pt=10.0, color=WHITE,
                   align=WD_ALIGN_PARAGRAPH.CENTER)
        for ri, item in enumerate(items):
            _cell_text(tr.cell(ri+1, 0), item, size_pt=9.5)
            _cell_text(tr.cell(ri+1, 1), "1", size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build_section3_propuesta(doc: Document) -> None:
    """3. DECIDIR — Propuesta de solución con figuras."""
    _section_banner(doc, "3", "DECIDIR — PROPUESTA DE SOLUCIÓN")

    def add_h(text: str, level: int = 2) -> None:
        p = doc.add_paragraph()
        size = 11.0 if level == 1 else 10.5
        p.paragraph_format.space_before = Pt(8 if level == 1 else 5)
        p.paragraph_format.space_after  = Pt(4)
        _run(p, text, bold=True, size_pt=size, color=SENATI_NAVY)

    def add_body(text: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after  = Pt(4)
        _run(p, text, size_pt=10.0)

    def add_fig(img_name: str, caption: str, width_in=5.2) -> None:
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after  = Pt(2)
        p_img.add_run().add_picture(os.path.join(ASSETS_DIR, img_name), width=Inches(width_in))
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(0)
        p_cap.paragraph_format.space_after  = Pt(8)
        _run(p_cap, caption, italic=True, size_pt=9.0, color=RGBColor(60, 60, 60))

    add_h("1. Descripción general de la solución: MuniYau ML", level=1)
    add_body(
        "MuniYau ML es una plataforma web modular diseñada para la Municipalidad Provincial de Yau "
        "que automatiza la recepción y derivación documental, prioriza trámites críticos mediante "
        "modelos predictivos, notifica en tiempo real a los ciudadanos y evalúa currículos de "
        "convocatorias CAS con Machine Learning. Cumple con la escalabilidad sobre equipos existentes, "
        "se adapta al flujo TUPA municipal y protege los datos personales bajo la Ley N.° 29733 "
        "(enmascaramiento y hash de DNI) y la Ley N.° 27806 (transparencia)."
    )

    add_h("2. Arquitectura de tres capas y modelos de Machine Learning")
    add_body(
        "El sistema integra un frontend web ligero, una API REST en FastAPI con cuatro modelos reales "
        "entrenados en scikit-learn (Enrutador NLP TF-IDF, Predictor de Prioridad GradientBoosting, "
        "Estimador de Días GradientBoostingRegressor y Selector de Currículos CAS RandomForest) y "
        "persistencia relacional 3FN en SQLite."
    )
    add_fig("fig1_arquitectura.png", "Figura 1. Arquitectura de tres capas de MuniYau ML.", 5.25)

    add_h("3. Modelo de datos normalizado (3FN)")
    add_body(
        "La base de datos cuenta con ocho tablas normalizadas: usuarios, areas_municipales, tipos_tramite, "
        "ciudadanos, tramites, alertas_ciudadano, feedback_tramites y convocatorias_cv."
    )
    add_fig("fig2_modelo_er.png", "Figura 2. Modelo entidad-relación (8 tablas normalizadas en 3FN).", 5.25)

    add_h("4. Sistema funcional en ejecución (capturas reales)")
    add_body(
        "Las siguientes pantallas corresponden al prototipo operativo ejecutándose localmente con datos "
        "reales de inferencia ML, detección de cuellos de botella por área, alertas automáticas y "
        "ranking de postulantes CAS."
    )
    add_fig("fig4_dashboard.png", "Figura 3. Panel de control predictivo con cuellos de botella y métricas ML.", 4.9)
    add_fig("fig6_alertas.png", "Figura 4. Portal de consulta pública transparente y alertas en tiempo real.", 4.9)
    add_fig("fig5_cvs.png", "Figura 5. Módulo de selección y clasificación de currículos CAS mediante ML.", 4.9)


def build_section4_ejecutar(doc: Document) -> None:
    """4. EJECUTAR — Pasos operativos y normas aplicadas."""
    _section_banner(doc, "4", "EJECUTAR")

    pasos = [
        ("1. Levantar requerimientos de la Municipalidad de Yau y flujos TUPA.", "ISO/IEC 25010: calidad y usabilidad del software."),
        ("2. Diseñar la arquitectura de 3 capas y modelo de datos 3FN (8 tablas).", "Normalización 3FN e integridad referencial."),
        ("3. Generar dataset histórico de 1,200 trámites y 300 currículos CAS.", "Trazabilidad y balanceo estratificado de clases."),
        ("4. Entrenar Modelo 1 (TF-IDF + LogisticRegression) para enrutamiento.", "Validación cruzada 80/20 (Accuracy 100%)."),
        ("5. Entrenar Modelo 2 (GradientBoostingClassifier) de prioridad crítica.", "Métricas F1-Macro y ROC-AUC OVR (92.5%)."),
        ("6. Entrenar Modelo 3 (GradientBoostingRegressor) de tiempo de atención.", "Evaluación mediante MAE, RMSE y R² (0.978)."),
        ("7. Entrenar Modelo 4 (TF-IDF Coseno + RandomForest) selector de CVs.", "Evaluación objetiva sin sesgo en RRHH CAS."),
        ("8. Implementar API REST FastAPI con autenticación y control RBAC.", "OWASP API Security y mínimo privilegio."),
        ("9. Aplicar hash SHA-256 y enmascaramiento de DNI en consultas.", "Ley N.° 29733 de Protección de Datos Personales."),
        ("10. Programar motor de alertas automáticas (Email / SMS / Portal).", "Ley N.° 27806 de Transparencia Pública."),
        ("11. Desarrollar interfaz web SPA adaptable para panel, trámites y CVs.", "Diseño ergonómico y accesibilidad web."),
        ("12. Implementar módulo de feedback ciudadano/personal y reentrenamiento.", "Mejora continua del modelo ante deriva de datos."),
        ("13. Ejecutar suite de pruebas automatizadas con pytest y TestClient.", "ISO/IEC 29119: verificación funcional y de seguridad."),
        ("14. Empaquetar la aplicación en contenedor Docker no privilegiado.", "Eficiencia energética y despliegue sin usuario root."),
    ]

    tbl = doc.add_table(rows=len(pasos)+1, cols=2)
    _set_table_border(tbl, "003366", 4)
    _set_table_margins(tbl, top=90, bottom=90, left=115, right=115)
    _set_col_width(tbl, 0, 11.0)
    _set_col_width(tbl, 1, 6.5)

    _set_shading(tbl.cell(0, 0), "003366")
    _cell_text(tbl.cell(0, 0), "Operaciones / Pasos de Implementación", bold=True, size_pt=9.5, color=WHITE)
    _set_shading(tbl.cell(0, 1), "003366")
    _cell_text(tbl.cell(0, 1), "Norma / Criterio Aplicado", bold=True, size_pt=9.5, color=WHITE)

    for ri, (op, norma) in enumerate(pasos):
        if ri % 2 == 1:
            _set_shading(tbl.cell(ri+1, 0), "EEF2FA")
            _set_shading(tbl.cell(ri+1, 1), "EEF2FA")
        _cell_text(tbl.cell(ri+1, 0), op, size_pt=9.0)
        _cell_text(tbl.cell(ri+1, 1), norma, size_pt=9.0)
        _set_row_height(tbl.rows[ri+1], 380)

    doc.add_paragraph()


def build_section5_dibujo(doc: Document) -> None:
    """5. DIBUJO / ESQUEMA / DIAGRAMA."""
    _section_banner(doc, "5", "DIBUJO / ESQUEMA / DIAGRAMA DE PROPUESTA")

    p_fig = doc.add_paragraph()
    p_fig.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig.paragraph_format.space_before = Pt(10)
    p_fig.paragraph_format.space_after  = Pt(4)
    p_fig.add_run().add_picture(os.path.join(ASSETS_DIR, "fig3_flujo_ml.png"), width=Inches(6.1))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after  = Pt(8)
    _run(p_cap,
         "Figura 6. Diagrama de flujo integral de gestión documental, priorización ML, "
         "alertas en tiempo real y selección de currículos CAS.",
         italic=True, size_pt=9.0, color=RGBColor(60, 60, 60))

    # Fila de datos finales (Título / Autor / Escala)
    tbl = doc.add_table(rows=3, cols=3)
    _set_table_border(tbl, "003366", 4)
    _set_table_margins(tbl, top=85, bottom=85, left=115, right=115)
    _set_col_width(tbl, 0, 2.0)
    _set_col_width(tbl, 1, 12.5)
    _set_col_width(tbl, 2, 2.5)

    labels = ["TÍTULO:", "AUTOR:", "ESCALA:"]
    values = [TEMA_TEXT, "MORA DAMIAN CHRISTIAN ALFREDO", "1:1"]
    for ri in range(3):
        _set_shading(tbl.cell(ri, 0), "D9E2F3")
        _cell_text(tbl.cell(ri, 0), labels[ri], bold=True, size_pt=9.5, color=SENATI_NAVY)
        _cell_text(tbl.cell(ri, 1), values[ri], bold=(ri != 0), size_pt=9.5,
                   align=WD_ALIGN_PARAGRAPH.CENTER if ri else WD_ALIGN_PARAGRAPH.LEFT)
        # merge col 2 into col 1 for rows 0 and 1
        if ri < 2:
            tbl.cell(ri, 1).merge(tbl.cell(ri, 2))
        else:
            _cell_text(tbl.cell(ri, 2), "", size_pt=9.5)


def build_section6_controlar(doc: Document) -> None:
    """6. CONTROLAR — Lista de verificación."""
    _section_banner(doc, "6", "CONTROLAR")

    criterios = [
        "El sistema resuelve la problemática identificada en la Municipalidad Provincial de Yau.",
        "Se aplicó Machine Learning con al menos un modelo entrenado y métricas de validación reales.",
        "La base de datos cumple con normalización 3FN y tiene mínimo 5 tablas relacionales.",
        "La API REST implementa control de acceso RBAC y protección de datos personales (Ley 29733).",
        "El sistema emite alertas automáticas al ciudadano cumpliendo la Ley 27806 de transparencia.",
        "Se presenta diagrama de arquitectura de 3 capas y modelo entidad-relación completo.",
        "Se incluye diagrama de flujo integral del proceso automatizado con Machine Learning.",
        "Se presentan capturas reales del sistema funcionando con datos de inferencia ML.",
        "Las pruebas automatizadas (pytest) cubren flujos críticos de la API y los modelos ML.",
        "El entregable sigue el formato oficial SENATI PIAD-528 completo.",
    ]

    tbl = doc.add_table(rows=len(criterios)+1, cols=3)
    _set_table_border(tbl, "003366", 4)
    _set_table_margins(tbl, top=85, bottom=85, left=115, right=115)
    _set_col_width(tbl, 0, 0.6)
    _set_col_width(tbl, 1, 13.4)
    _set_col_width(tbl, 2, 2.5)

    for ci, hdr in enumerate(["N°", "Criterio de verificación", "Estado"]):
        _set_shading(tbl.cell(0, ci), "003366")
        _cell_text(tbl.cell(0, ci), hdr, bold=True, size_pt=9.5, color=WHITE,
                   align=WD_ALIGN_PARAGRAPH.CENTER)

    for ri, crit in enumerate(criterios):
        if ri % 2 == 1:
            for ci in range(3):
                _set_shading(tbl.cell(ri+1, ci), "EEF2FA")
        _cell_text(tbl.cell(ri+1, 0), str(ri+1), size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        _cell_text(tbl.cell(ri+1, 1), crit, size_pt=9.5)
        _cell_text(tbl.cell(ri+1, 2), "☑ CUMPLE", bold=True, size_pt=9.5,
                   color=RGBColor(0, 128, 0), align=WD_ALIGN_PARAGRAPH.CENTER)
        _set_row_height(tbl.rows[ri+1], 380)

    doc.add_paragraph()


def build_section7_valorar(doc: Document) -> None:
    """7. VALORAR — Rúbrica de evaluación."""
    _section_banner(doc, "7", "VALORAR — RÚBRICA DE EVALUACIÓN")

    rubrica = [
        ("Sustentación oral y defensa del proyecto",        "0–5",  "5",  "3"),
        ("Calidad del código fuente y arquitectura ML",     "0–10", "10", "8"),
        ("Funcionalidad del sistema y pruebas automatizadas","0–10","10", "6"),
        ("Documentación y formato del entregable SENATI",   "0–5",  "5",  "3"),
        ("TOTAL",                                           "0–30", "30", "20"),
    ]

    tbl = doc.add_table(rows=len(rubrica)+1, cols=4)
    _set_table_border(tbl, "003366", 4)
    _set_table_margins(tbl, top=90, bottom=90, left=115, right=115)
    _set_col_width(tbl, 0, 10.5)
    _set_col_width(tbl, 1, 2.0)
    _set_col_width(tbl, 2, 2.0)
    _set_col_width(tbl, 3, 2.5)

    hdrs = ["Criterio de evaluación", "Escala", "Puntaje máx.", "Puntaje obtenido"]
    for ci, h in enumerate(hdrs):
        _set_shading(tbl.cell(0, ci), "003366")
        _cell_text(tbl.cell(0, ci), h, bold=True, size_pt=9.5, color=WHITE,
                   align=WD_ALIGN_PARAGRAPH.CENTER)

    for ri, (crit, escala, maximo, obtenido) in enumerate(rubrica):
        is_total = crit == "TOTAL"
        bg = "D9E2F3" if is_total else ("EEF2FA" if ri % 2 == 1 else "FFFFFF")
        for ci in range(4):
            _set_shading(tbl.cell(ri+1, ci), bg)
        _cell_text(tbl.cell(ri+1, 0), crit, bold=is_total, size_pt=9.5)
        _cell_text(tbl.cell(ri+1, 1), escala, size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        _cell_text(tbl.cell(ri+1, 2), maximo, size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        _cell_text(tbl.cell(ri+1, 3), obtenido, bold=is_total, size_pt=11.0 if is_total else 9.5,
                   color=SENATI_NAVY if is_total else BLACK,
                   align=WD_ALIGN_PARAGRAPH.CENTER)
        _set_row_height(tbl.rows[ri+1], 400)

    doc.add_paragraph()


# ═══════════════════════════════════════════════════════════════════════════════
# Documento principal
# ═══════════════════════════════════════════════════════════════════════════════
def main() -> None:
    doc = Document()

    # Márgenes de página: 2.5 cm todos los lados (más aire que defecto)
    sec = doc.sections[0]
    sec.top_margin    = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin   = Cm(2.5)
    sec.right_margin  = Cm(2.5)

    # Estilo base del documento
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)

    build_cover(doc)
    build_section1_preguntas(doc)
    build_section2_cronograma(doc)
    build_section3_propuesta(doc)
    build_section4_ejecutar(doc)
    build_section5_dibujo(doc)
    build_section6_controlar(doc)
    build_section7_valorar(doc)

    doc.save(OUT_DOCX)
    print(f"DOCX guardado: {OUT_DOCX}")

    # Exportar a PDF con Microsoft Word COM (preserva 100% formato)
    ps_script = f"""
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $doc = $word.Documents.Open("{OUT_DOCX}")
    $doc.SaveAs([ref]"{OUT_PDF}", [ref]17)
    $doc.Close($false)
    $word.Quit()
    """
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
    print(f"PDF exportado: {OUT_PDF}")


if __name__ == "__main__":
    main()
