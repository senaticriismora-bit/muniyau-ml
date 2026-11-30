"""Genera el entregable PIAD-528 usando la plantilla oficial SENATI.

La plantilla se toma de PIAD-528_FORMATOALUMNOTRABAJOFINAL.pdf y se rellena
con el contenido del proyecto. Las capturas van en las páginas de propuesta
(con tema claro por defecto); no se incluyen gráficos generados.
"""

import os
import re

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDE = os.path.join(os.path.dirname(ROOT), "PIAD-528_FORMATOALUMNOTRABAJOFINAL.pdf")
CAPTURAS = os.path.join(ROOT, "assets", "capturas")
OUT = os.path.join(ROOT, "entregables", "PIAD-528_ENTREGABLE_FINAL_MORA_CHRISTIAN.pdf")

AZUL = (0.05, 0.15, 0.85)
NEGRO = (0.08, 0.08, 0.08)
GRIS = (0.35, 0.35, 0.35)
FUENTE = "helv"

REPLAZOS = {
    "Implementacion": "Implementación", "implementacion": "implementación",
    "gestion": "gestión", "Gestion": "Gestión",
    "curriculos": "currículos", "Curriculos": "Currículos",
    "problematica": "problemática", "Problematica": "Problemática",
    "disenar": "diseñar", "Disenar": "Diseñar",
    "diseno": "diseño", "Diseno": "Diseño",
    "tecnicos": "técnicos", "Tecnicos": "Técnicos",
    "derivacion": "derivación", "Derivacion": "Derivación",
    "homogeneos": "homogéneos",
    "priorizacion": "priorización", "Priorizacion": "Priorización",
    "criticos": "críticos", "Criticos": "Críticos",
    "estimacion": "estimación", "Estimacion": "Estimación",
    "seleccion": "selección", "Seleccion": "Selección",
    "paginas": "páginas", "Paginas": "Páginas",
    "R2": "R²",
    "Edificacion": "Edificación", "Habilitacion": "Habilitación",
    "revision": "revisión", "Revision": "Revisión",
    "inspeccion": "inspección", "Inspeccion": "Inspección",
    "descripcion": "descripción", "Descripcion": "Descripción",
    "tramites": "trámites", "Tramites": "Trámites",
    "tramite": "trámite", "Tramite": "Trámite",
    "numero": "número", "Numero": "Número",
    "areas": "áreas", "Areas": "Áreas", "area": "área", "Area": "Área",
    "curriculum": "currículum",
    "academico": "académico", "Academico": "Académico",
    "Recoleccion": "Recolección", "digitalizacion": "digitalización",
    "Precision": "Precisión", "precision": "precisión",
    "particion": "partición", "confusion": "confusión",
    "atencion": "atención", "Atencion": "Atención",
    "satisfaccion": "satisfacción",
    "Alineacion": "Alineación", "alineacion": "alineación",
    "Capacitacion": "Capacitación", "capacitacion": "capacitación",
    "acompanamiento": "acompañamiento",
    "Calificacion": "Calificación", "calificacion": "calificación",
    "Validacion": "Validación", "validacion": "validación",
    "historico": "histórico", "Historico": "Histórico",
    "recepcion": "recepción", "Recepcion": "Recepción",
    "evalua": "evalúa", "auditoria": "auditoría",
    "ejecucion": "ejecución", "Ejecucion": "Ejecución",
    "metricas": "métricas", "Metricas": "Métricas",
    "autenticacion": "autenticación", "Autenticacion": "Autenticación",
    "minimo": "mínimo", "Minimo": "Mínimo",
    "proteccion": "protección", "Proteccion": "Protección",
    "automaticas": "automáticas", "Automaticas": "Automáticas",
    "Publica": "Pública", "publica": "pública",
    "energetica": "energética", "Energetica": "Energética",
    "verificacion": "verificación", "Verificacion": "Verificación",
    "Normalizacion": "Normalización", "normalizacion": "normalización",
    "Evaluacion": "Evaluación", "evaluacion": "evaluación",
    "segun": "según", "Telefono": "Teléfono",
    "Energia": "Energía", "electrica": "eléctrica",
    "solucion": "solución", "Solucion": "Solución",
    "Calculados": "Calculados",
}
PATRON = re.compile(r"\b(" + "|".join(sorted(REPLAZOS, key=len, reverse=True)) + r")\b")


def normalizar(texto):
    return PATRON.sub(lambda m: REPLAZOS[m.group(0)], texto)


def ancho(texto, size):
    return pymupdf.get_text_length(texto, fontname=FUENTE, fontsize=size)


def escribir(page, texto, x, y, size=8, color=NEGRO, bold=False):
    texto = normalizar(texto)
    font = "hebo" if bold else FUENTE
    page.insert_text((x, y), texto, fontsize=size, fontname=font, color=color)
    return ancho(texto, size)


def envolver(texto, size, ancho_max):
    lineas = []
    actual = ""
    for palabra in texto.split():
        candidata = f"{actual} {palabra}".strip()
        if ancho(candidata, size) <= ancho_max:
            actual = candidata
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def bloque(page, texto, x, y, ancho_max, size=8, interlinea=10, color=NEGRO,
           max_lineas=None, bold=False):
    lineas = envolver(normalizar(texto), size, ancho_max)
    if max_lineas:
        lineas = lineas[:max_lineas]
    fuente = "hebo" if bold else FUENTE
    for i, linea in enumerate(lineas):
        page.insert_text((x, y + i * interlinea), linea, fontsize=size,
                         fontname=fuente, color=color)
    return y + len(lineas) * interlinea


def tachar(page, x, y):
    page.draw_line((x, y - 4), (x + 5, y + 3), color=AZUL, width=1.4)
    page.draw_line((x + 5, y - 4), (x, y + 3), color=AZUL, width=1.4)


def portada_datos(page):
    escribir(page, "MORA DAMIAN CHRISTIAN ALFREDO", 208, 144, 7.5)
    escribir(page, "1556590", 473, 144, 8)
    escribir(page, "LIMA / CFP ETIA - SENATI", 208, 162, 7.5)
    escribir(page, "INGENIERIA DE SOFTWARE CON INTELIGENCIA ARTIFICIAL", 208, 180, 6.6)
    escribir(page, "V", 473, 180, 8)
    escribir(page, "PIAD-528 - Taller de Desarrollo de Aplicaciones con Machine Learning",
             208, 197, 6.8)
    bloque(page,
           "Implementacion de un sistema automatizado de gestion documental y "
           "seleccion de curriculos mediante machine learning en una municipalidad",
           218, 231, 330, size=7.5, interlinea=9)

    problematica = (
        "La Municipalidad Provincial de Yau gestiona sus tramites administrativos "
        "y convocatorias de forma manual, lo que provoca largas colas, errores de "
        "derivacion documental, falta de visibilidad operativa y baja transparencia "
        "hacia el ciudadano. La evaluacion manual de curriculos CAS carece de "
        "criterios homogeneos y trazabilidad."
    )
    bloque(page, problematica, 105, 322, 440, size=8.5, interlinea=11)

    propuesta = (
        "MuniYau ML: plataforma web con FastAPI, scikit-learn y SQLite (3FN) que "
        "integra cuatro modelos de Machine Learning: enrutamiento NLP (Accuracy "
        "100%), priorizacion de tramites criticos (ROC-AUC 92.5%), estimacion de "
        "SLA (R2 0.978) y seleccion de CVs CAS (Accuracy 81.7%). "
        "Evidencias: panel predictivo, mesa de partes, alertas y transparencia, "
        "seleccion de CVs y metricas con feedback (capturas en paginas 7 a 11). "
        "Datos personales protegidos por hash SHA-256 y enmascaramiento de DNI "
        "(Ley 29733), con alertas bajo la Ley 27806."
    )
    bloque(page, propuesta, 105, 550, 440, size=8.5, interlinea=11)


def preguntas(page):
    respuestas = [
        ("Licencias de Edificacion y Habilitacion Urbana (GDU): expedientes tecnicos "
         "complejos con revision de planos e inspeccion en campo (SLA TUPA hasta "
         "15 dias). ITSE (GRD): alta demanda comercial y programacion de "
         "inspectores de Defensa Civil. Licencias de Funcionamiento Comercial "
         "(GDE): requisitos incompletos y derivacion erronea desde Mesa de Partes. "
         "Fraccionamiento Predial (GAT) y copias de partidas (SG): alto volumen "
         "que satura ventanillas.", 163),
        ("Datos del expediente: asunto y descripcion textual, tipo de tramite TUPA, "
         "area competente, numero de folios, canal de ingreso y completitud "
         "documental. Variables operativas: carga diaria del area, dias "
         "transcurridos y tiempo real de resolucion. Datos CAS: perfil del puesto, "
         "texto del curriculum, experiencia y grado academico. Recoleccion: "
         "digitalizacion estructurada en Mesa de Partes, logs de estados en BD "
         "relacional 3FN y enmascaramiento de DNI.", 238),
        ("Enrutamiento y seleccion de CVs: Accuracy (100% y 81.7%), Precision, "
         "Recall y F1-Macro en particion 80/20. Priorizacion: F1-Macro (70.9%), "
         "ROC-AUC multiclase OVR (92.5%) y matriz de confusion. Tiempo de atencion: "
         "MAE (0.70 dias), RMSE (0.86 dias) y R2 (0.978). Impacto operativo: "
         "tiempo promedio de atencion, tramites fuera de plazo TUPA y "
         "satisfaccion ciudadana.", 317),
        ("Alineacion al flujo TUPA vigente: Mesa de Partes, Especialista de Area "
         "y RRHH conservan sus etapas sin duplicar registros. Interfaz web ligera "
         "e intuitiva, accesible desde navegador sin instalaciones complejas. "
         "Capacitacion por roles (RBAC) y acompanamiento en marcha blanca. "
         "Explicabilidad del modelo: porcentaje de riesgo y motivo de prioridad "
         "para generar confianza en el personal.", 396),
        ("Calificacion ciudadana (1 a 5 estrellas) y comentarios sobre claridad y "
         "puntualidad de las alertas. Validacion operativa: el especialista "
         "confirma o corrige la prioridad real en el modulo de Feedback. "
         "Reentrenamiento incremental (/api/ml/retrain): los casos confirmados "
         "se integran al dataset historico para recalibrar los modelos ante "
         "cambios de demanda.", 475),
    ]
    for texto, y in respuestas:
        bloque(page, texto, 102, y, 440, size=7.2, interlinea=8.6, max_lineas=7)


def planificacion(page):
    actividades = [
        ("1", "Analizar problematica de Yau y disenar esquema BD 3FN", [0]),
        ("2", "Generar dataset historico y entrenar 4 modelos ML", [1, 2]),
        ("3", "Desarrollar API REST FastAPI, RBAC y proteccion Ley 29733", [2, 3]),
        ("4", "Implementar interfaz web: panel, alertas y seleccion CVs CAS", [3, 4]),
        ("5", "Ejecutar pruebas automatizadas y contenedor Docker", [4, 5]),
        ("6", "Elaborar capturas y entregable final SENATI", [5]),
    ]
    cols = [(330.6, 365.8), (366.3, 401.5), (402.0, 437.2),
            (437.6, 472.9), (473.3, 508.8), (509.3, 538.6)]
    ys = [159.7, 180.7, 201.6, 222.6, 243.6, 264.5]
    for (n, desc, marcadas), y0 in zip(actividades, ys):
        escribir(page, n, 99, y0 + 14, 7.5)
        bloque(page, desc, 126, y0 + 14, 198, size=7, interlinea=8.4, max_lineas=2)
        for c in marcadas:
            x0, x1 = cols[c]
            tachar(page, (x0 + x1) / 2 - 2, y0 + 14)

    maquinas = [
        ("Computadora Ryzen 5 2600, 32 GB RAM, RTX 2060, Windows 11", "1"),
        ("Monitor LED 24 pulgadas", "1"),
        ("Router con internet 100 Mbps", "1"),
        ("Telefono inteligente para diseno adaptable", "1"),
    ]
    software = [
        ("Visual Studio Code", "1"),
        ("Python 3.15, scikit-learn, FastAPI, Uvicorn, pytest", "1"),
        ("SQLite 3 y navegador Chrome/Edge con DevTools", "1"),
        ("Docker Desktop y Git", "1"),
    ]
    materiales = [
        ("Dataset historico: 1,200 tramites y 300 CVs CAS", "1"),
        ("Normativa: TUPA, Ley 29733 y Ley 27806", "1"),
        ("Plantilla oficial Trabajo Final SENATI (PIAD-528)", "1"),
        ("Energia electrica e internet banda ancha", "1"),
    ]
    tablas = [(maquinas, 386.0), (software, 500.3), (materiales, 623.8)]
    for filas, y0 in tablas:
        for i, (desc, cant) in enumerate(filas):
            y = y0 + 24 + i * 14.3
            bloque(page, desc, 95, y, 395, size=7, interlinea=8.4, max_lineas=2)
            escribir(page, cant, 508, y, 7.5)


def propuesta(page):
    texto = (
        "1. Descripcion general de la solucion\n"
        "MuniYau ML es una plataforma web modular para la Municipalidad Provincial "
        "de Yau que automatiza la recepcion y derivacion documental, prioriza "
        "tramites criticos con modelos predictivos, notifica en tiempo real a los "
        "ciudadanos y evalua curriculos CAS con Machine Learning. Se adapta al "
        "flujo TUPA, escala sobre los equipos existentes y protege los datos "
        "personales conforme a la Ley 29733 y la Ley 27806.\n\n"
        "2. Arquitectura y modelos de Machine Learning\n"
        "Frontend web ligero, API REST en FastAPI con cuatro modelos entrenados "
        "en scikit-learn (enrutador TF-IDF + LogisticRegression, prioridad "
        "GradientBoostingClassifier, tiempo GradientBoostingRegressor y selector "
        "de CVs TF-IDF + RandomForest) y persistencia relacional 3FN en SQLite. "
        "El control de acceso por roles y el registro de auditoria garantizan "
        "trazabilidad de cada inferencia.\n\n"
        "3. Modelo de datos normalizado (3FN)\n"
        "Ocho tablas relacionales: usuarios, areas_municipales, tipos_tramite, "
        "ciudadanos, tramites, alertas_ciudadano, feedback_tramites y "
        "convocatorias_cv, con integridad referencial y DNI enmascarado.\n\n"
        "4. Sistema funcional en ejecucion\n"
        "Se presentan capturas reales del prototipo operativo con inferencia ML: "
        "panel de control, mesa de partes, alertas y transparencia, seleccion de "
        "CVs CAS y metricas con feedback. Todas las pantallas se muestran con el "
        "tema claro por defecto."
    )
    bloque(page, texto, 96, 205, 432, size=8.6, interlinea=11.2)


def ejecutar(page):
    pasos = [
        ("1. Levantar requerimientos de la Municipalidad y flujos TUPA.",
         "ISO/IEC 25010: calidad y usabilidad."),
        ("2. Disenar arquitectura de 3 capas y BD 3FN (8 tablas).",
         "Normalizacion 3FN e integridad referencial."),
        ("3. Generar dataset de 1,200 tramites y 300 CVs CAS.",
         "Trazabilidad y balanceo de clases."),
        ("4. Entrenar modelo 1: TF-IDF + LogisticRegression.",
         "Validacion 80/20 (Accuracy 100%)."),
        ("5. Entrenar modelo 2: GradientBoostingClassifier.",
         "F1-Macro y ROC-AUC OVR (92.5%)."),
        ("6. Entrenar modelo 3: GradientBoostingRegressor.",
         "MAE, RMSE y R2 (0.978)."),
        ("7. Entrenar modelo 4: TF-IDF + RandomForest.",
         "Evaluacion objetiva sin sesgo en RRHH CAS."),
        ("8. Implementar API FastAPI con autenticacion y RBAC.",
         "OWASP API Security y minimo privilegio."),
        ("9. Aplicar hash SHA-256 y enmascaramiento de DNI.",
         "Ley 29733 de Proteccion de Datos Personales."),
        ("10. Programar alertas automaticas (Email/SMS/Portal).",
         "Ley 27806 de Transparencia Publica."),
        ("11. Desarrollar interfaz web adaptable (panel, tramites, CVs).",
         "Diseno ergonomico y accesibilidad web."),
        ("12. Implementar feedback y reentrenamiento incremental.",
         "Mejora continua ante deriva de datos."),
        ("13. Ejecutar pruebas automatizadas con pytest/TestClient.",
         "ISO/IEC 29119: verificacion funcional."),
        ("14. Empaquetar en Docker sin usuario root.",
         "Eficiencia energetica y despliegue seguro."),
    ]
    ys = [309.8, 331.6, 353.3, 375.1, 396.8, 418.6, 440.3, 462.1,
          483.8, 505.6, 527.3, 549.1, 570.8, 592.6]
    for (op, norma), y0 in zip(pasos, ys):
        bloque(page, op, 90, y0 + 14, 296, size=6.8, interlinea=8.2, max_lineas=2)
        bloque(page, norma, 403, y0 + 14, 133, size=6.8, interlinea=8.2, max_lineas=2)


def controlar(page):
    filas = [181.4, 221.8, 262.3, 302.8, 343.3, 399.7,
             440.2, 480.6, 521.1, 561.6]
    for y in filas:
        tachar(page, 463, y + 15)


def valorar(page):
    centros = [245, 360, 510, 640, 715]
    for x, y in zip(["3", "8", "6", "3", "20"], centros):
        ancho_texto = ancho(x, 9)
        escribir(page, x, 502 - ancho_texto / 2, y, 9, bold=True)


def pagina_captura(doc, indice_plantilla, imagen, captura, numero):
    page = doc.new_page(width=595.32, height=841.92)
    plantilla_doc = pymupdf.open(GUIDE)
    page.show_pdf_page(page.rect, plantilla_doc, indice_plantilla)
    plantilla_doc.close()

    # El rotulo de la plantilla se ajusta porque solo se incluyen capturas.
    azul_barra = (0, 0, 1)
    page.draw_rect(pymupdf.Rect(136, 78, 484, 96.5), color=None, fill=azul_barra)
    page.draw_rect(pymupdf.Rect(209, 95, 428, 110), color=None, fill=azul_barra)
    titulo = "CAPTURAS DEL SISTEMA - TEMA CLARO POR DEFECTO"
    size = 11
    ancho_titulo = pymupdf.get_text_length(titulo, fontname="hebo", fontsize=size)
    page.insert_text(((595.32 - ancho_titulo) / 2, 92), titulo, fontsize=size,
                     fontname="hebo", color=(1, 1, 1))
    subtitulo = normalizar("(Evidencias visuales del prototipo en ejecucion)")
    size = 8
    ancho_sub = pymupdf.get_text_length(subtitulo, fontname=FUENTE, fontsize=size)
    page.insert_text(((595.32 - ancho_sub) / 2, 106), subtitulo, fontsize=size,
                     fontname=FUENTE, color=(1, 1, 1))

    # Limpia el area de la captura y el pie de la plantilla.
    page.draw_rect(pymupdf.Rect(83, 115, 547, 708), color=None, fill=(1, 1, 1))
    for r in [(163.3, 709.0, 474.7, 737.0), (163.3, 737.0, 475.2, 766.1),
              (475.2, 737.0, 545.6, 766.1)]:
        page.draw_rect(pymupdf.Rect(*r), color=None, fill=(1, 1, 1))

    iw, ih = 2160, 1350
    escala = min(440 / iw, 520 / ih)
    w, h = iw * escala, ih * escala
    x0 = (595.32 - w) / 2
    y0 = 125 + (560 - h) / 2
    page.insert_image(pymupdf.Rect(x0, y0, x0 + w, y0 + h), filename=imagen,
                      keep_proportion=True)
    bloque(page, captura, 90, y0 + h + 14, 410, size=8, interlinea=10, bold=True)

    bloque(page,
           "Implementacion de un sistema automatizado de gestion documental y "
           "seleccion de curriculos mediante machine learning en una municipalidad",
           166, 719, 304, size=6.2, interlinea=7.6, color=GRIS, max_lineas=2)
    escribir(page, "MORA DAMIAN CHRISTIAN ALFREDO", 166, 758, 7, color=GRIS)
    escribir(page, "1:1", 500, 758, 7, color=GRIS)
    # Numero de pagina: se sobrescribe el de la plantilla.
    page.draw_rect(pymupdf.Rect(540, 792, 562, 820), color=None, fill=(1, 1, 1))
    escribir(page, str(numero), 543, 809, 9)
    return page


def main():
    doc = pymupdf.open(GUIDE)
    portada_datos(doc[1])
    preguntas(doc[2])
    planificacion(doc[3])
    propuesta(doc[4])
    ejecutar(doc[5])

    capturas = [
        ("01_panel_control.png",
         "Captura 1. Panel de control predictivo: cuellos de botella por area, "
         "riesgo de retraso y rendimiento de los cuatro modelos ML."),
        ("02_mesa_partes.png",
         "Captura 2. Mesa de partes: registro y derivacion de tramites con "
         "prioridad y riesgo calculados por el modelo."),
        ("03_alertas_transparencia.png",
         "Captura 3. Alertas y transparencia: consulta ciudadana y notificaciones "
         "Email / SMS / Portal en tiempo real."),
        ("04_seleccion_cvs_cas.png",
         "Captura 4. Seleccion de curriculos CAS: ranking de postulantes segun "
         "similaridad TF-IDF y RandomForest."),
        ("05_metricas_feedback.png",
         "Captura 5. Metricas y feedback: validacion de modelos, calificacion "
         "ciudadana y reentrenamiento incremental."),
    ]
    plantilla = 6  # pagina 7 del formato oficial
    for i, (archivo, captura) in enumerate(capturas):
        pagina_captura(doc, plantilla, os.path.join(CAPTURAS, archivo), captura, 7 + i)

    controlar(doc[7])
    valorar(doc[8])

    # Orden final: portada, informacion, planificacion, propuesta, ejecucion,
    # capturas, control, valoracion y cierre.
    doc.delete_page(6)  # la pagina 7 de la plantilla solo sirvio como modelo
    for offset in range(len(capturas)):
        doc.move_page(9 + offset, 6 + offset)

    # Renumera las paginas de control y valoracion despues de insertar capturas.
    for idx, numero in [(11, 12), (12, 13)]:
        page = doc[idx]
        page.draw_rect(pymupdf.Rect(540, 792, 562, 820), color=None, fill=(1, 1, 1))
        escribir(page, str(numero), 543, 809, 9)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT, garbage=4, deflate=True)
    print(f"Generado: {OUT} ({len(doc)} paginas)")


if __name__ == "__main__":
    main()
