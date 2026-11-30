"""Capa de base de datos SQLite (3FN, 8 tablas) y datos semilla para MuniYau ML."""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Iterator

import pandas as pd

from ml.generate_dataset import AREAS_MUNICIPALES, DATA_DIR, PERFILES_CAS, TIPOS_TRAMITE, main as generate_data_main
from ml.predictor import MuniMLPredictor

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "muniyau.db")


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    if "$" not in stored:
        return False
    salt, digest = stored.split("$", 1)
    return hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest() == digest


def hash_dni(dni: str) -> str:
    return hashlib.sha256(f"yau-ley29733:{dni}".encode("utf-8")).hexdigest()


def mask_dni(dni: str) -> str:
    dni_clean = "".join(ch for ch in dni if ch.isdigit())
    if len(dni_clean) >= 4:
        return "****" + dni_clean[-4:]
    return "****" + dni_clean


@contextmanager
def get_conn(db_path: str = DB_PATH) -> Iterator[sqlite3.Connection]:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    rol TEXT NOT NULL CHECK (rol IN ('ADMIN', 'MESA_PARTES', 'ESPECIALISTA', 'RRHH')),
    area_codigo TEXT NOT NULL,
    activo INTEGER NOT NULL DEFAULT 1,
    creado_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS areas_municipales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    sla_horas_base INTEGER NOT NULL,
    capacidad_diaria INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS tipos_tramite (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    area_id INTEGER NOT NULL REFERENCES areas_municipales(id),
    sla_dias_tupa INTEGER NOT NULL,
    complejidad INTEGER NOT NULL,
    requiere_inspeccion INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS ciudadanos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dni_hash TEXT UNIQUE NOT NULL,
    dni_enmascarado TEXT NOT NULL,
    nombres TEXT NOT NULL,
    correo TEXT NOT NULL,
    telefono TEXT NOT NULL,
    consentimiento_datos INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS tramites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expediente TEXT UNIQUE NOT NULL,
    ciudadano_id INTEGER NOT NULL REFERENCES ciudadanos(id),
    tipo_tramite_id INTEGER NOT NULL REFERENCES tipos_tramite(id),
    usuario_registro_id INTEGER NOT NULL REFERENCES usuarios(id),
    asunto TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    folios INTEGER NOT NULL,
    documentos_completos INTEGER NOT NULL,
    canal_ingreso TEXT NOT NULL,
    fecha_ingreso TEXT NOT NULL,
    dias_transcurridos INTEGER NOT NULL,
    carga_area_actual INTEGER NOT NULL,
    area_derivada_ml TEXT NOT NULL,
    prioridad_ml TEXT NOT NULL CHECK (prioridad_ml IN ('CRITICA', 'ALTA', 'MEDIA', 'BAJA')),
    score_riesgo_retraso REAL NOT NULL,
    tiempo_estimado_dias REAL NOT NULL,
    estado TEXT NOT NULL CHECK (estado IN ('RECIBIDO', 'EN_EVALUACION', 'OBSERVADO', 'RESUELTO'))
);

CREATE TABLE IF NOT EXISTS alertas_ciudadano (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tramite_id INTEGER NOT NULL REFERENCES tramites(id) ON DELETE CASCADE,
    canal TEXT NOT NULL CHECK (canal IN ('EMAIL', 'SMS', 'PORTAL')),
    tipo_alerta TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    estado_envio TEXT NOT NULL CHECK (estado_envio IN ('ENVIADA', 'LEIDA')),
    fecha_envio TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback_tramites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tramite_id INTEGER NOT NULL REFERENCES tramites(id) ON DELETE CASCADE,
    autor_tipo TEXT NOT NULL CHECK (autor_tipo IN ('CIUDADANO', 'PERSONAL')),
    calificacion INTEGER NOT NULL CHECK (calificacion BETWEEN 1 AND 5),
    prioridad_real_confirmada TEXT CHECK (prioridad_real_confirmada IN ('CRITICA', 'ALTA', 'MEDIA', 'BAJA')),
    comentario TEXT NOT NULL,
    fecha TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS convocatorias_cv (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo_cas TEXT NOT NULL,
    puesto TEXT NOT NULL,
    area_id INTEGER NOT NULL REFERENCES areas_municipales(id),
    postulante_nombre TEXT NOT NULL,
    dni_enmascarado TEXT NOT NULL,
    texto_cv TEXT NOT NULL,
    anios_experiencia INTEGER NOT NULL,
    grado_academico TEXT NOT NULL,
    certificaciones_clave INTEGER NOT NULL,
    score_afinidad_ml REAL NOT NULL,
    categoria_ml TEXT NOT NULL CHECK (categoria_ml IN ('APTO_PRIORITARIO', 'APTO', 'NO_APTO')),
    evaluado_en TEXT NOT NULL
);
"""


def init_and_seed_db(predictor: MuniMLPredictor, db_path: str = DB_PATH) -> None:
    """Inicializa el esquema 3FN y carga datos iniciales si está vacío."""
    tramites_csv = os.path.join(DATA_DIR, "tramites_historicos.csv")
    cvs_csv = os.path.join(DATA_DIR, "curriculos_cas.csv")
    if not os.path.exists(tramites_csv) or not os.path.exists(cvs_csv):
        generate_data_main()

    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        count_users = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
        if count_users > 0:
            return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        usuarios_seed = [
            ("Christian Mora Damian", "admin@muniyau.gob.pe", hash_password("AdminYau2026!"), "ADMIN", "SG"),
            ("María Elena Quispe", "mesapartes@muniyau.gob.pe", hash_password("MesaYau2026!"), "MESA_PARTES", "SG"),
            ("Ing. Roberto Huamán", "especialista@muniyau.gob.pe", hash_password("EspYau2026!"), "ESPECIALISTA", "GDU"),
            ("Lic. Sofía Paredes", "rrhh@muniyau.gob.pe", hash_password("RrhhYau2026!"), "RRHH", "SG"),
        ]
        conn.executemany(
            "INSERT INTO usuarios (nombre, email, password_hash, rol, area_codigo, activo, creado_en) VALUES (?, ?, ?, ?, ?, 1, ?)",
            [(n, e, p, r, a, now_str) for n, e, p, r, a in usuarios_seed],
        )

        for area in AREAS_MUNICIPALES:
            conn.execute(
                "INSERT INTO areas_municipales (codigo, nombre, sla_horas_base, capacidad_diaria) VALUES (?, ?, ?, ?)",
                (area["codigo"], area["nombre"], area["sla_horas_base"], area["capacidad_diaria"]),
            )

        area_id_map = {
            row["codigo"]: row["id"]
            for row in conn.execute("SELECT id, codigo FROM areas_municipales").fetchall()
        }

        for tipo in TIPOS_TRAMITE:
            conn.execute(
                "INSERT INTO tipos_tramite (codigo, nombre, area_id, sla_dias_tupa, complejidad, requiere_inspeccion) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    tipo["codigo"],
                    tipo["nombre"],
                    area_id_map[tipo["area_codigo"]],
                    tipo["sla_dias_tupa"],
                    tipo["complejidad"],
                    tipo["requiere_inspeccion"],
                ),
            )

        tipo_id_map = {
            row["codigo"]: row["id"]
            for row in conn.execute("SELECT id, codigo FROM tipos_tramite").fetchall()
        }

        ciudadanos_seed = [
            ("72345678", "Juan Carlos Mendoza Pérez", "j.mendoza@correo.pe", "987654321"),
            ("45678912", "Rosa María Rojas Vilca", "r.rojas@correo.pe", "986543210"),
            ("70112233", "Pedro Pablo Salazar Gómez", "p.salazar@correo.pe", "985432109"),
            ("41223344", "Elena Sofía Torres León", "e.torres@correo.pe", "984321098"),
            ("75998877", "Luis Alberto Chávez Díaz", "l.chavez@correo.pe", "983210987"),
            ("44887766", "Carmen Julia Castro Núñez", "c.castro@correo.pe", "982109876"),
        ]
        ciudadano_ids = []
        for dni, nom, mail, tel in ciudadanos_seed:
            cur = conn.execute(
                "INSERT INTO ciudadanos (dni_hash, dni_enmascarado, nombres, correo, telefono, consentimiento_datos) VALUES (?, ?, ?, ?, ?, 1)",
                (hash_dni(dni), mask_dni(dni), nom, mail, tel),
            )
            ciudadano_ids.append(cur.lastrowid)

        # Poblar 28 trámites activos en BD ejecutando inferencia ML real
        df_t = pd.read_csv(tramites_csv).head(28)
        estados_ciclo = ["RECIBIDO", "EN_EVALUACION", "EN_EVALUACION", "OBSERVADO", "RESUELTO"]
        tramite_ids = []
        for idx, row in df_t.iterrows():
            pred = predictor.predict_tramite(
                asunto=str(row["asunto"]),
                descripcion=str(row["descripcion"]),
                tipo_codigo=str(row["tipo_codigo"]),
                canal_ingreso=str(row["canal_ingreso"]),
                folios=int(row["folios"]),
                documentos_completos=int(row["documentos_completos"]),
                carga_area_actual=int(row["carga_area_actual"]),
                dias_transcurridos=int(row["dias_transcurridos"]),
            )
            estado = estados_ciclo[idx % len(estados_ciclo)]
            cid = ciudadano_ids[idx % len(ciudadano_ids)]
            tid = tipo_id_map[str(row["tipo_codigo"])]
            fecha_ing = (datetime.now() - timedelta(days=int(row["dias_transcurridos"]))).strftime("%Y-%m-%d %H:%M:%S")
            cur = conn.execute(
                """
                INSERT INTO tramites (
                    expediente, ciudadano_id, tipo_tramite_id, usuario_registro_id,
                    asunto, descripcion, folios, documentos_completos, canal_ingreso,
                    fecha_ingreso, dias_transcurridos, carga_area_actual,
                    area_derivada_ml, prioridad_ml, score_riesgo_retraso, tiempo_estimado_dias, estado
                ) VALUES (?, ?, ?, 2, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(row["expediente"]),
                    cid,
                    tid,
                    str(row["asunto"]),
                    str(row["descripcion"]),
                    int(row["folios"]),
                    int(row["documentos_completos"]),
                    str(row["canal_ingreso"]),
                    fecha_ing,
                    int(row["dias_transcurridos"]),
                    int(row["carga_area_actual"]),
                    pred["area_derivada_ml"],
                    pred["prioridad_ml"],
                    pred["score_riesgo_retraso"],
                    pred["tiempo_estimado_dias"],
                    estado,
                ),
            )
            tramite_id = cur.lastrowid
            tramite_ids.append((tramite_id, str(row["expediente"]), pred["prioridad_ml"], pred["tiempo_estimado_dias"], estado))

        # Generar alertas en tiempo real iniciales
        for tid, exp, prio, dias_est, est in tramite_ids[:16]:
            canal = "EMAIL" if tid % 2 == 0 else "SMS"
            msg = (
                f"Municipalidad Provincial de Yau: Su expediente {exp} se encuentra en estado {est}. "
                f"Prioridad asignada: {prio}. Tiempo estimado de atención: {dias_est} días."
            )
            conn.execute(
                "INSERT INTO alertas_ciudadano (tramite_id, canal, tipo_alerta, mensaje, estado_envio, fecha_envio) VALUES (?, ?, ?, ?, 'ENVIADA', ?)",
                (tid, canal, f"ESTADO_{est}", msg, now_str),
            )

        # Poblar feedback inicial ciudadano y del personal
        feedback_seed = [
            (tramite_ids[0][0], "CIUDADANO", 5, tramite_ids[0][2], "Recibí la alerta por correo apenas ingresó mi expediente."),
            (tramite_ids[1][0], "PERSONAL", 4, "ALTA", "La priorización ML ayudó a detectar el riesgo de vencimiento a tiempo."),
            (tramite_ids[2][0], "CIUDADANO", 5, tramite_ids[2][2], "Muy claro el seguimiento en línea sin hacer colas."),
        ]
        for tid, autor, cal, prio_real, com in feedback_seed:
            conn.execute(
                "INSERT INTO feedback_tramites (tramite_id, autor_tipo, calificacion, prioridad_real_confirmada, comentario, fecha) VALUES (?, ?, ?, ?, ?, ?)",
                (tid, autor, cal, prio_real, com, now_str),
            )

        # Poblar 18 postulaciones CAS evaluadas por Modelo 4
        df_cv = pd.read_csv(cvs_csv).head(18)
        for _, row in df_cv.iterrows():
            eval_res = predictor.evaluate_cv(
                codigo_cas=str(row["codigo_cas"]),
                texto_cv=str(row["texto_cv"]),
                anios_experiencia=int(row["anios_experiencia"]),
                grado_academico=str(row["grado_academico"]),
                certificaciones_clave=int(row["certificaciones_clave"]),
            )
            conn.execute(
                """
                INSERT INTO convocatorias_cv (
                    codigo_cas, puesto, area_id, postulante_nombre, dni_enmascarado,
                    texto_cv, anios_experiencia, grado_academico, certificaciones_clave,
                    score_afinidad_ml, categoria_ml, evaluado_en
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(row["codigo_cas"]),
                    str(row["puesto"]),
                    area_id_map[str(row["area_codigo"])],
                    str(row["postulante_nombre"]),
                    str(row["dni_enmascarado"]),
                    str(row["texto_cv"]),
                    int(row["anios_experiencia"]),
                    str(row["grado_academico"]),
                    int(row["certificaciones_clave"]),
                    eval_res["score_afinidad_ml"],
                    eval_res["categoria_ml"],
                    now_str,
                ),
            )
