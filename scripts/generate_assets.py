"""Genera diagramas técnicos (SVG->PNG) y capturas reales de la aplicación web en ejecución."""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request

BASE_DIR   = os.path.dirname(os.path.dirname(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
EDGE_EXE   = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BROWSER    = CHROME_EXE if os.path.exists(CHROME_EXE) else EDGE_EXE

# ── Paleta nueva: Violet / Teal / Deep-Slate ─────────────────────────────────
P = {
    "bg":          "#f0f4ff",
    "card":        "#ffffff",
    "slate900":    "#0f172a",
    "slate700":    "#334155",
    "slate400":    "#94a3b8",
    "slate100":    "#f1f5f9",
    "violet":      "#7c3aed",
    "violetLt":    "#a78bfa",
    "violetBg":    "#ede9fe",
    "teal":        "#0d9488",
    "tealLt":      "#2dd4bf",
    "tealBg":      "#ccfbf1",
    "border":      "#dde3f0",
    "rose":        "#e11d48",
    "amber":       "#d97706",
}

SHARED_CSS = f"""
  body{{margin:0;padding:28px;background:{P['bg']};
       font-family:'Segoe UI',system-ui,sans-serif;color:{P['slate900']};line-height:1.5}}
  h2{{margin:0 0 4px;font-size:19px;font-weight:800;color:{P['slate900']};letter-spacing:-0.01em}}
  .sub{{font-size:12px;color:{P['slate400']};margin-bottom:18px}}
"""


def screenshot_url(url: str, out_png: str, width: int = 1360, height: int = 860,
                   wait_ms: int = 2000) -> None:
    cmd = [
        BROWSER, "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--window-size={width},{height}",
        f"--virtual-time-budget={wait_ms}",
        f"--screenshot={out_png}", url,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def write_diagram_htmls() -> list[tuple[str, str, int, int]]:
    os.makedirs(ASSETS_DIR, exist_ok=True)
    diagrams: list[tuple[str, str, int, int]] = []

    # ── 1. Arquitectura de 3 capas ────────────────────────────────────────────
    arch_html = os.path.join(ASSETS_DIR, "_diag_arch.html")
    with open(arch_html, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>
{SHARED_CSS}
.layer{{border:2px solid {P['border']};border-radius:14px;background:{P['card']};
        padding:18px 20px;margin-bottom:12px;
        box-shadow:0 2px 10px rgba(15,23,42,0.07)}}
.l-violet{{border-color:{P['violetLt']};background:{P['violetBg']}}}
.l-teal{{border-color:{P['tealLt']};background:{P['tealBg']}}}
.l-slate{{border-color:{P['slate400']};background:{P['slate100']}}}
.ltitle{{font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.08em;margin-bottom:12px}}
.lt-violet{{color:{P['violet']}}} .lt-teal{{color:{P['teal']}}} .lt-slate{{color:{P['slate700']}}}
.row{{display:grid;gap:12px}}
.c3{{grid-template-columns:repeat(3,1fr)}} .c4{{grid-template-columns:repeat(4,1fr)}}
.box{{background:{P['card']};border:1px solid {P['border']};border-radius:12px;
      padding:12px 14px;box-shadow:0 1px 4px rgba(15,23,42,0.05)}}
.box strong{{display:block;font-size:12.5px;color:{P['slate900']};margin-bottom:3px;font-weight:700}}
.box span{{font-size:11px;color:{P['slate400']}}}
.arrow{{text-align:center;font-size:11.5px;font-weight:700;
        color:{P['teal']};margin:8px 0;letter-spacing:.02em}}
</style></head><body>
<h2>Arquitectura del Sistema MuniYau ML</h2>
<div class="sub">Plataforma escalable de tres capas en contenedor Docker para la Municipalidad Provincial de Yau</div>

<div class="layer l-violet">
  <div class="ltitle lt-violet">Capa de Presentación — Navegador Web (PC, Ventanilla y Ciudadano)</div>
  <div class="row c3">
    <div class="box"><strong>Panel Predictivo SPA</strong><span>HTML5, CSS3, JavaScript · KPIs y cuellos de botella en tiempo real</span></div>
    <div class="box"><strong>Mesa de Partes y RRHH CAS</strong><span>Registro de trámites y ranking de currículos con ML</span></div>
    <div class="box"><strong>Portal de Transparencia</strong><span>Consulta pública de expedientes y alertas (Ley 27806)</span></div>
  </div>
</div>

<div class="arrow">▼ &nbsp;HTTPS / JSON · Token HMAC + Control de Acceso RBAC (Ley N.° 29733)&nbsp; ▼</div>

<div class="layer l-teal">
  <div class="ltitle lt-teal">Capa de Lógica de Negocio y Machine Learning — FastAPI + scikit-learn</div>
  <div class="row c4">
    <div class="box"><strong>1. Enrutador NLP</strong><span>TF-IDF + Regresión Logística (Área competente)</span></div>
    <div class="box"><strong>2. Predictor Prioridad</strong><span>GradientBoostingClassifier (CRÍTICA/ALTA/MEDIA/BAJA)</span></div>
    <div class="box"><strong>3. Estimador Tiempo</strong><span>GradientBoostingRegressor (Días estimados SLA)</span></div>
    <div class="box"><strong>4. Selector CVs CAS</strong><span>TF-IDF Coseno + RandomForest (Afinidad 0–100%)</span></div>
  </div>
</div>

<div class="arrow">▼ &nbsp;ORM / SQL Parametrizado · Enmascaramiento de DNI y Hash SHA-256&nbsp; ▼</div>

<div class="layer l-slate">
  <div class="ltitle lt-slate">Capa de Datos y Despliegue — Persistencia 3FN y Artefactos ML</div>
  <div class="row c3">
    <div class="box"><strong>Base de Datos SQLite (3FN)</strong><span>8 tablas normalizadas + integridad referencial</span></div>
    <div class="box"><strong>Artefactos Joblib &amp; CSV</strong><span>Modelos entrenados + dataset + feedback continuo</span></div>
    <div class="box"><strong>Contenedor Docker</strong><span>Imagen ligera python:3.12-slim sin usuario root</span></div>
  </div>
</div>
</body></html>""")
    diagrams.append((arch_html, os.path.join(ASSETS_DIR, "fig1_arquitectura.png"), 1020, 540))

    # ── 2. Modelo Entidad-Relación (8 tablas) ─────────────────────────────────
    er_html = os.path.join(ASSETS_DIR, "_diag_er.html")
    with open(er_html, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>
{SHARED_CSS}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}}
.tbl{{border:2px solid {P['violetLt']};border-radius:12px;overflow:hidden;
      background:{P['card']};box-shadow:0 2px 8px rgba(124,58,237,0.1)}}
.th{{background:linear-gradient(135deg,{P['violet']},{P['teal']});
     color:#fff;font-weight:800;font-size:11.5px;padding:9px 12px;letter-spacing:.03em}}
.tb{{padding:9px 12px;font-size:10.5px;line-height:1.65;color:{P['slate700']}}}
.pk{{color:{P['rose']};font-weight:800}}
.fk{{color:{P['teal']};font-weight:700}}
.note{{margin-top:14px;font-size:11px;color:{P['slate400']};background:{P['violetBg']};
       padding:10px 14px;border-radius:10px;border-left:4px solid {P['violet']}}}
</style></head><body>
<h2>Modelo Entidad-Relación (Base de Datos Normalizada 3FN)</h2>
<div class="sub">Ocho tablas relacionales para gestión documental, alertas ciudadanas, feedback ML y selección de currículos CAS</div>
<div class="grid">
  <div class="tbl"><div class="th">usuarios</div><div class="tb"><span class="pk">PK id</span> INT<br>nombre TEXT<br>email TEXT UNIQUE<br>password_hash TEXT<br>rol ENUM (RBAC)<br>area_codigo TEXT</div></div>
  <div class="tbl"><div class="th">areas_municipales</div><div class="tb"><span class="pk">PK id</span> INT<br>codigo TEXT UNIQUE<br>nombre TEXT<br>sla_horas_base INT<br>capacidad_diaria INT</div></div>
  <div class="tbl"><div class="th">tipos_tramite</div><div class="tb"><span class="pk">PK id</span> INT<br>codigo TEXT UNIQUE<br>nombre TEXT<br><span class="fk">FK area_id</span> INT<br>sla_dias_tupa INT<br>complejidad INT</div></div>
  <div class="tbl"><div class="th">ciudadanos (Ley 29733)</div><div class="tb"><span class="pk">PK id</span> INT<br>dni_hash TEXT UNIQUE<br>dni_enmascarado TEXT<br>nombres TEXT<br>correo / telefono TEXT<br>consentimiento_datos INT</div></div>
  <div class="tbl"><div class="th">tramites</div><div class="tb"><span class="pk">PK id</span> INT<br>expediente TEXT UNIQUE<br><span class="fk">FK ciudadano_id</span> INT<br><span class="fk">FK tipo_tramite_id</span> INT<br><span class="fk">FK usuario_registro_id</span> INT<br>asunto / folios / estado<br>prioridad_ml / score_riesgo<br>tiempo_estimado_dias REAL</div></div>
  <div class="tbl"><div class="th">alertas_ciudadano</div><div class="tb"><span class="pk">PK id</span> INT<br><span class="fk">FK tramite_id</span> INT<br>canal (EMAIL/SMS/PORTAL)<br>tipo_alerta TEXT<br>mensaje TEXT<br>estado_envio TEXT<br>fecha_envio TEXT</div></div>
  <div class="tbl"><div class="th">feedback_tramites</div><div class="tb"><span class="pk">PK id</span> INT<br><span class="fk">FK tramite_id</span> INT<br>autor_tipo (CIUD/PERS)<br>calificacion (1-5)<br>prioridad_real_confirmada<br>comentario TEXT<br>fecha TEXT</div></div>
  <div class="tbl"><div class="th">convocatorias_cv</div><div class="tb"><span class="pk">PK id</span> INT<br>codigo_cas / puesto<br><span class="fk">FK area_id</span> INT<br>postulante_nombre<br>dni_enmascarado TEXT<br>anios_exp / grado<br>score_afinidad_ml REAL<br>categoria_ml TEXT</div></div>
</div>
<div class="note">PK: Clave Primaria &nbsp;·&nbsp; FK: Clave Foránea &nbsp;·&nbsp; Enmascaramiento y hash de DNI para cumplimiento de la Ley N.° 29733.</div>
</body></html>""")
    diagrams.append((er_html, os.path.join(ASSETS_DIR, "fig2_modelo_er.png"), 1020, 480))

    # ── 3. Diagrama de Flujo Integral ─────────────────────────────────────────
    flow_html = os.path.join(ASSETS_DIR, "_diag_flow.html")
    with open(flow_html, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>
{SHARED_CSS}
.cols{{display:grid;grid-template-columns:1.15fr 0.85fr;gap:20px}}
.panel{{border:2px solid {P['border']};border-radius:14px;padding:18px;background:{P['card']};
        box-shadow:0 2px 10px rgba(15,23,42,0.06)}}
.ptitle{{font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.07em;
         color:{P['violet']};margin-bottom:14px;text-align:center;
         padding-bottom:10px;border-bottom:2px solid {P['violetBg']}}}
.step{{background:{P['card']};border:1.5px solid {P['border']};border-radius:12px;
       padding:11px 14px;text-align:center;font-size:11.5px;
       box-shadow:0 1px 4px rgba(15,23,42,0.05)}}
.step strong{{display:block;color:{P['slate900']};font-size:12px;font-weight:700;margin-bottom:3px}}
.step.crit{{border-color:#fda4af;background:#fff1f2}}
.step.ok{{border-color:{P['tealLt']};background:{P['tealBg']}}}
.arr{{text-align:center;color:{P['violet']};font-size:12px;margin:7px 0;font-weight:800}}
</style></head><body>
<h2>Flujo Operativo de Machine Learning — Municipalidad Provincial de Yau</h2>
<div class="sub">Integración de atención ciudadana, priorización predictiva, alertas en tiempo real y selección de currículos CAS</div>
<div class="cols">
  <div class="panel">
    <div class="ptitle">A. Flujo de Gestión Documental y Trámites (ML)</div>
    <div class="step"><strong>1. Ingreso en Mesa de Partes / Virtual</strong><span>Registro de asunto, folios y consentimiento Ley N.° 29733</span></div>
    <div class="arr">▼</div>
    <div class="step"><strong>2. Enrutamiento Automático (Modelo 1 · TF-IDF)</strong><span>Asigna área municipal competente (GDE, GRD, GDU, GAT, SG)</span></div>
    <div class="arr">▼</div>
    <div class="step crit"><strong>3. Priorización y Tiempo (Modelos 2 y 3 · GBDT)</strong><span>Calcula prioridad (CRÍTICA–BAJA), riesgo % y días estimados</span></div>
    <div class="arr">▼</div>
    <div class="step ok"><strong>4. Alerta Ciudadana en Tiempo Real</strong><span>Notificación automática vía Email / SMS / Portal (Ley 27806)</span></div>
    <div class="arr">▼</div>
    <div class="step"><strong>5. Atención, Feedback y Reentrenamiento</strong><span>Evaluación del especialista + retroalimentación para ajuste ML</span></div>
  </div>
  <div class="panel">
    <div class="ptitle">B. Flujo de Selección de Currículos CAS (ML)</div>
    <div class="step"><strong>1. Carga de Postulación y Perfil CAS</strong><span>Puesto requerido, experiencia mínima y texto del CV</span></div>
    <div class="arr">▼</div>
    <div class="step"><strong>2. Extracción NLP y Similitud Coseno</strong><span>Vectorización TF-IDF de competencias frente al perfil CAS</span></div>
    <div class="arr">▼</div>
    <div class="step ok"><strong>3. Clasificación RandomForest (Modelo 4)</strong><span>Asigna Score de Afinidad (0–100%) y categoría:<br>APTO_PRIORITARIO · APTO · NO_APTO</span></div>
    <div class="arr">▼</div>
    <div class="step"><strong>4. Ranking Transparente para Comité RRHH</strong><span>Ordena postulantes con DNI enmascarado y trazabilidad</span></div>
  </div>
</div>
</body></html>""")
    diagrams.append((flow_html, os.path.join(ASSETS_DIR, "fig3_flujo_ml.png"), 1020, 580))

    return diagrams


def main() -> None:
    diagrams = write_diagram_htmls()
    for html_path, png_path, w, h in diagrams:
        file_url = "file:///" + html_path.replace("\\", "/")
        screenshot_url(file_url, png_path, width=w, height=h, wait_ms=800)
        print(f"Diagrama generado: {png_path}")

    # Levantar servidor FastAPI temporal para capturas reales de la app
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app",
         "--host", "127.0.0.1", "--port", "8765"],
        cwd=BASE_DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(30):
            try:
                urllib.request.urlopen("http://127.0.0.1:8765/api/catalogos", timeout=1)
                break
            except Exception:
                time.sleep(0.4)

        screenshot_url("http://127.0.0.1:8765/",
                       os.path.join(ASSETS_DIR, "fig4_dashboard.png"), 1360, 860, 2500)
        print("Captura generada: fig4_dashboard.png")

        screenshot_url("http://127.0.0.1:8765/?view=cvs",
                       os.path.join(ASSETS_DIR, "fig5_cvs.png"), 1360, 820, 2500)
        print("Captura generada: fig5_cvs.png")

        screenshot_url("http://127.0.0.1:8765/?view=alertas",
                       os.path.join(ASSETS_DIR, "fig6_alertas.png"), 1360, 820, 2500)
        print("Captura generada: fig6_alertas.png")
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    main()
