"""API REST FastAPI de MuniYau ML — Gestión Documental, Priorización ML, Alertas y Selección de CVs."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.db import DB_PATH, get_conn, hash_dni, init_and_seed_db, mask_dni, verify_password
from ml.generate_dataset import AREAS_MUNICIPALES, PERFILES_CAS, TIPOS_TRAMITE
from ml.predictor import MuniMLPredictor
from ml.train_models import train_all_models

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
TOKEN_SECRET = os.environ.get("MUNIYAU_SECRET", "muniyau-yau-2026-ml-secret-key").encode("utf-8")

predictor = MuniMLPredictor()


def create_token(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii")
    sig = hmac.new(TOKEN_SECRET, b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def decode_token(token: str) -> dict[str, Any]:
    if "." not in token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido")
    b64, sig = token.split(".", 1)
    expected = hmac.new(TOKEN_SECRET, b64.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Firma de token inválida")
    return json.loads(base64.urlsafe_b64decode(b64.encode("ascii")).decode("utf-8"))


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Autenticación requerida")
    token = authorization.split(" ", 1)[1].strip()
    return decode_token(token)


def require_roles(*roles: str):
    def _checker(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if user.get("rol") not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso denegado para rol {user.get('rol')}. Se requiere: {', '.join(roles)}",
            )
        return user

    return _checker


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_and_seed_db(predictor, DB_PATH)
    yield


app = FastAPI(
    title="MuniYau ML — Gestión Documental, Priorización y Selección de CVs",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# Esquemas Pydantic
# ------------------------------------------------------------------
class LoginRequest(BaseModel):
    email: str
    password: str


class TramiteCreateRequest(BaseModel):
    dni: str = Field(..., min_length=8, max_length=12)
    nombres_ciudadano: str = Field(..., min_length=3, max_length=120)
    correo: str = Field(..., min_length=5, max_length=120)
    telefono: str = Field(default="999000111", min_length=6, max_length=20)
    consentimiento_datos: bool = True
    tipo_codigo: str
    asunto: str = Field(..., min_length=5, max_length=220)
    descripcion: str = Field(..., min_length=5, max_length=800)
    folios: int = Field(default=6, ge=1, le=200)
    documentos_completos: bool = True
    canal_ingreso: str = Field(default="MESA_VIRTUAL")


class EstadoUpdateRequest(BaseModel):
    estado: str = Field(..., pattern="^(RECIBIDO|EN_EVALUACION|OBSERVADO|RESUELTO)$")
    observacion: str = ""


class CVEvaluarRequest(BaseModel):
    codigo_cas: str
    postulante_nombre: str = Field(..., min_length=3, max_length=120)
    dni: str = Field(..., min_length=8, max_length=12)
    texto_cv: str = Field(..., min_length=15, max_length=2500)
    anios_experiencia: int = Field(..., ge=0, le=40)
    grado_academico: str = Field(..., pattern="^(TECNICO|BACHILLER|TITULADO|MAESTRIA)$")
    certificaciones_clave: int = Field(default=1, ge=0, le=20)


class FeedbackCreateRequest(BaseModel):
    tramite_id: int
    autor_tipo: str = Field(..., pattern="^(CIUDADANO|PERSONAL)$")
    calificacion: int = Field(..., ge=1, le=5)
    prioridad_real_confirmada: str | None = Field(default=None, pattern="^(CRITICA|ALTA|MEDIA|BAJA)$")
    comentario: str = Field(..., min_length=3, max_length=500)


# ------------------------------------------------------------------
# Endpoints de Autenticación y Catálogos
# ------------------------------------------------------------------
@app.post("/api/auth/login")
def login(req: LoginRequest) -> dict[str, Any]:
    with get_conn(DB_PATH) as conn:
        user = conn.execute("SELECT * FROM usuarios WHERE email = ? AND activo = 1", (req.email,)).fetchone()
        if not user or not verify_password(req.password, user["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas")
        payload = {
            "id": user["id"],
            "nombre": user["nombre"],
            "email": user["email"],
            "rol": user["rol"],
            "area_codigo": user["area_codigo"],
        }
        return {"token": create_token(payload), "usuario": payload}


@app.get("/api/auth/me")
def me(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"usuario": user}


@app.get("/api/catalogos")
def catalogos() -> dict[str, Any]:
    return {
        "areas": AREAS_MUNICIPALES,
        "tipos_tramite": [
            {k: v for k, v in t.items() if k not in ("asuntos", "detalles")}
            for t in TIPOS_TRAMITE
        ],
        "perfiles_cas": PERFILES_CAS,
    }


# ------------------------------------------------------------------
# Dashboard Ejecutivo & Cuellos de Botella
# ------------------------------------------------------------------
@app.get("/api/dashboard")
def dashboard(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    with get_conn(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT t.*, tt.codigo AS tipo_codigo, tt.nombre AS tipo_nombre,
                   tt.sla_dias_tupa, a.codigo AS area_codigo, a.nombre AS area_nombre,
                   c.nombres AS ciudadano_nombre, c.dni_enmascarado
            FROM tramites t
            JOIN tipos_tramite tt ON tt.id = t.tipo_tramite_id
            JOIN areas_municipales a ON a.id = tt.area_id
            JOIN ciudadanos c ON c.id = t.ciudadano_id
            ORDER BY t.score_riesgo_retraso DESC, t.id DESC
            """
        ).fetchall()
        tramites = [dict(r) for r in rows]

        total = len(tramites)
        criticos = sum(1 for t in tramites if t["prioridad_ml"] == "CRITICA")
        altos = sum(1 for t in tramites if t["prioridad_ml"] == "ALTA")
        resueltos = sum(1 for t in tramites if t["estado"] == "RESUELTO")
        riesgo_prom = round(sum(t["score_riesgo_retraso"] for t in tramites) / max(total, 1) * 100, 1)
        tiempo_prom = round(sum(t["tiempo_estimado_dias"] for t in tramites) / max(total, 1), 2)

        total_alertas = conn.execute("SELECT COUNT(*) FROM alertas_ciudadano").fetchone()[0]
        total_cvs = conn.execute("SELECT COUNT(*) FROM convocatorias_cv").fetchone()[0]
        cvs_prioritarios = conn.execute(
            "SELECT COUNT(*) FROM convocatorias_cv WHERE categoria_ml = 'APTO_PRIORITARIO'"
        ).fetchone()[0]

        # Cuellos de botella por área municipal
        por_area: dict[str, dict[str, Any]] = {}
        for t in tramites:
            ac = t["area_codigo"]
            if ac not in por_area:
                por_area[ac] = {
                    "area_codigo": ac,
                    "area_nombre": t["area_nombre"],
                    "cantidad": 0,
                    "criticos": 0,
                    "riesgo_suma": 0.0,
                    "dias_suma": 0.0,
                }
            por_area[ac]["cantidad"] += 1
            if t["prioridad_ml"] in ("CRITICA", "ALTA"):
                por_area[ac]["criticos"] += 1
            por_area[ac]["riesgo_suma"] += t["score_riesgo_retraso"]
            por_area[ac]["dias_suma"] += t["tiempo_estimado_dias"]

        cuellos_botella = []
        for item in por_area.values():
            n = max(item["cantidad"], 1)
            cuellos_botella.append(
                {
                    "area_codigo": item["area_codigo"],
                    "area_nombre": item["area_nombre"],
                    "cantidad": item["cantidad"],
                    "criticos_o_altos": item["criticos"],
                    "riesgo_promedio_pct": round(item["riesgo_suma"] / n * 100, 1),
                    "tiempo_estimado_prom_dias": round(item["dias_suma"] / n, 2),
                }
            )
        cuellos_botella.sort(key=lambda x: x["riesgo_promedio_pct"], reverse=True)

        dist_prioridad = {
            p: sum(1 for t in tramites if t["prioridad_ml"] == p)
            for p in ("CRITICA", "ALTA", "MEDIA", "BAJA")
        }

        return {
            "kpis": {
                "total_tramites": total,
                "tramites_criticos": criticos,
                "tramites_altos": altos,
                "tramites_resueltos": resueltos,
                "riesgo_retraso_promedio_pct": riesgo_prom,
                "tiempo_estimado_promedio_dias": tiempo_prom,
                "alertas_enviadas": total_alertas,
                "cvs_evaluados": total_cvs,
                "cvs_apto_prioritario": cvs_prioritarios,
            },
            "distribucion_prioridad": dist_prioridad,
            "cuellos_botella": cuellos_botella,
            "cola_critica": tramites[:6],
            "metricas_ml": predictor.get_metrics(),
        }


# ------------------------------------------------------------------
# Gestión Documental y Priorización Predictiva de Trámites
# ------------------------------------------------------------------
@app.get("/api/tramites")
def listar_tramites(
    prioridad: str | None = None,
    estado: str | None = None,
    area: str | None = None,
    user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    query = """
        SELECT t.*, tt.codigo AS tipo_codigo, tt.nombre AS tipo_nombre, tt.sla_dias_tupa,
               a.codigo AS area_codigo, a.nombre AS area_nombre,
               c.nombres AS ciudadano_nombre, c.dni_enmascarado
        FROM tramites t
        JOIN tipos_tramite tt ON tt.id = t.tipo_tramite_id
        JOIN areas_municipales a ON a.id = tt.area_id
        JOIN ciudadanos c ON c.id = t.ciudadano_id
        WHERE 1=1
    """
    params: list[Any] = []
    if prioridad:
        query += " AND t.prioridad_ml = ?"
        params.append(prioridad)
    if estado:
        query += " AND t.estado = ?"
        params.append(estado)
    if area:
        query += " AND a.codigo = ?"
        params.append(area)
    query += " ORDER BY t.score_riesgo_retraso DESC, t.id DESC"

    with get_conn(DB_PATH) as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]


@app.post("/api/tramites", status_code=status.HTTP_201_CREATED)
def crear_tramite(
    req: TramiteCreateRequest,
    user: dict[str, Any] = Depends(require_roles("ADMIN", "MESA_PARTES", "ESPECIALISTA")),
) -> dict[str, Any]:
    if not req.consentimiento_datos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ley N.° 29733: Se requiere consentimiento expreso del ciudadano para tratar sus datos.",
        )

    with get_conn(DB_PATH) as conn:
        tipo = conn.execute(
            "SELECT tt.*, a.codigo AS area_codigo, a.capacidad_diaria FROM tipos_tramite tt JOIN areas_municipales a ON a.id = tt.area_id WHERE tt.codigo = ?",
            (req.tipo_codigo,),
        ).fetchone()
        if not tipo:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tipo de trámite no encontrado")

        # Carga actual real en la base de datos para esa área
        carga_actual = conn.execute(
            """
            SELECT COUNT(*) FROM tramites t
            JOIN tipos_tramite tt ON tt.id = t.tipo_tramite_id
            WHERE tt.area_id = ? AND t.estado != 'RESUELTO'
            """,
            (tipo["area_id"],),
        ).fetchone()[0] + 10

        pred = predictor.predict_tramite(
            asunto=req.asunto,
            descripcion=req.descripcion,
            tipo_codigo=req.tipo_codigo,
            canal_ingreso=req.canal_ingreso,
            folios=req.folios,
            documentos_completos=1 if req.documentos_completos else 0,
            carga_area_actual=carga_actual,
            dias_transcurridos=0,
        )

        # Ley N.° 29733: almacenar DNI enmascarado + hash irreversible
        d_hash = hash_dni(req.dni)
        d_mask = mask_dni(req.dni)
        ciudadano = conn.execute("SELECT id FROM ciudadanos WHERE dni_hash = ?", (d_hash,)).fetchone()
        if ciudadano:
            ciudadano_id = ciudadano["id"]
        else:
            cur_c = conn.execute(
                "INSERT INTO ciudadanos (dni_hash, dni_enmascarado, nombres, correo, telefono, consentimiento_datos) VALUES (?, ?, ?, ?, ?, 1)",
                (d_hash, d_mask, req.nombres_ciudadano, req.correo, req.telefono),
            )
            ciudadano_id = cur_c.lastrowid

        next_num = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM tramites").fetchone()[0]
        expediente = f"EXP-2026-{next_num:04d}"
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cur_t = conn.execute(
            """
            INSERT INTO tramites (
                expediente, ciudadano_id, tipo_tramite_id, usuario_registro_id,
                asunto, descripcion, folios, documentos_completos, canal_ingreso,
                fecha_ingreso, dias_transcurridos, carga_area_actual,
                area_derivada_ml, prioridad_ml, score_riesgo_retraso, tiempo_estimado_dias, estado
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, 'RECIBIDO')
            """,
            (
                expediente,
                ciudadano_id,
                tipo["id"],
                user["id"],
                req.asunto,
                req.descripcion,
                req.folios,
                1 if req.documentos_completos else 0,
                req.canal_ingreso,
                now_str,
                carga_actual,
                pred["area_derivada_ml"],
                pred["prioridad_ml"],
                pred["score_riesgo_retraso"],
                pred["tiempo_estimado_dias"],
            ),
        )
        tramite_id = cur_t.lastrowid

        # Alerta automática en tiempo real al ciudadano
        mensaje_alerta = (
            f"Municipalidad Provincial de Yau: Su expediente {expediente} fue registrado y derivado a "
            f"{pred['area_derivada_nombre']}. Prioridad ML: {pred['prioridad_ml']}. "
            f"Tiempo estimado de atención: {pred['tiempo_estimado_dias']} días."
        )
        canal_alerta = "EMAIL" if "@" in req.correo else "SMS"
        conn.execute(
            "INSERT INTO alertas_ciudadano (tramite_id, canal, tipo_alerta, mensaje, estado_envio, fecha_envio) VALUES (?, ?, 'REGISTRO_INICIAL', ?, 'ENVIADA', ?)",
            (tramite_id, canal_alerta, mensaje_alerta, now_str),
        )

        return {
            "id": tramite_id,
            "expediente": expediente,
            "prediccion_ml": pred,
            "alerta_generada": mensaje_alerta,
        }


@app.patch("/api/tramites/{tramite_id}/estado")
def actualizar_estado(
    tramite_id: int,
    req: EstadoUpdateRequest,
    user: dict[str, Any] = Depends(require_roles("ADMIN", "MESA_PARTES", "ESPECIALISTA")),
) -> dict[str, Any]:
    with get_conn(DB_PATH) as conn:
        tr = conn.execute("SELECT * FROM tramites WHERE id = ?", (tramite_id,)).fetchone()
        if not tr:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trámite no encontrado")
        conn.execute("UPDATE tramites SET estado = ? WHERE id = ?", (req.estado, tramite_id))

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        extra = f" Detalle: {req.observacion}" if req.observacion else ""
        msg = (
            f"Actualización en tiempo real ({tr['expediente']}): Estado cambiado a {req.estado}.{extra}"
        )
        conn.execute(
            "INSERT INTO alertas_ciudadano (tramite_id, canal, tipo_alerta, mensaje, estado_envio, fecha_envio) VALUES (?, 'PORTAL', ?, ?, 'ENVIADA', ?)",
            (tramite_id, f"CAMBIO_{req.estado}", msg, now_str),
        )
        return {"expediente": tr["expediente"], "nuevo_estado": req.estado, "alerta_enviada": msg}


# ------------------------------------------------------------------
# Alertas Ciudadanas y Portal Público de Transparencia (Ley 27806)
# ------------------------------------------------------------------
@app.get("/api/alertas")
def listar_alertas(user: dict[str, Any] = Depends(get_current_user)) -> list[dict[str, Any]]:
    with get_conn(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT a.*, t.expediente, t.prioridad_ml, t.estado AS estado_tramite,
                   c.nombres AS ciudadano_nombre, c.dni_enmascarado
            FROM alertas_ciudadano a
            JOIN tramites t ON t.id = a.tramite_id
            JOIN ciudadanos c ON c.id = t.ciudadano_id
            ORDER BY a.id DESC
            LIMIT 60
            """
        ).fetchall()
        return [dict(r) for r in rows]


@app.get("/api/public/seguimiento/{expediente}")
def seguimiento_publico(expediente: str) -> dict[str, Any]:
    """Consulta pública transparente sin exponer datos personales sensibles (Ley 29733 + Ley 27806)."""
    with get_conn(DB_PATH) as conn:
        tr = conn.execute(
            """
            SELECT t.expediente, t.asunto, t.estado, t.prioridad_ml,
                   t.score_riesgo_retraso, t.tiempo_estimado_dias, t.fecha_ingreso,
                   tt.nombre AS tipo_tramite, a.nombre AS area_responsable,
                   c.dni_enmascarado
            FROM tramites t
            JOIN tipos_tramite tt ON tt.id = t.tipo_tramite_id
            JOIN areas_municipales a ON a.id = tt.area_id
            JOIN ciudadanos c ON c.id = t.ciudadano_id
            WHERE UPPER(t.expediente) = UPPER(?)
            """,
            (expediente.strip(),),
        ).fetchone()
        if not tr:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expediente no encontrado")

        alertas = conn.execute(
            """
            SELECT ac.canal, ac.tipo_alerta, ac.mensaje, ac.fecha_envio
            FROM alertas_ciudadano ac
            JOIN tramites t ON t.id = ac.tramite_id
            WHERE UPPER(t.expediente) = UPPER(?)
            ORDER BY ac.id DESC
            """,
            (expediente.strip(),),
        ).fetchall()
        return {"expediente": dict(tr), "historial_alertas": [dict(a) for a in alertas]}


# ------------------------------------------------------------------
# Selección y Clasificación de Currículos CAS mediante ML (RRHH)
# ------------------------------------------------------------------
@app.get("/api/cvs")
def listar_cvs(
    codigo_cas: str | None = None,
    user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    query = """
        SELECT cv.*, a.codigo AS area_codigo, a.nombre AS area_nombre
        FROM convocatorias_cv cv
        JOIN areas_municipales a ON a.id = cv.area_id
        WHERE 1=1
    """
    params: list[Any] = []
    if codigo_cas:
        query += " AND cv.codigo_cas = ?"
        params.append(codigo_cas)
    query += " ORDER BY cv.score_afinidad_ml DESC, cv.id DESC"
    with get_conn(DB_PATH) as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]


@app.post("/api/cvs/evaluar", status_code=status.HTTP_201_CREATED)
def evaluar_cv(
    req: CVEvaluarRequest,
    user: dict[str, Any] = Depends(require_roles("ADMIN", "RRHH")),
) -> dict[str, Any]:
    perfil = next((p for p in PERFILES_CAS if p["codigo_cas"] == req.codigo_cas), None)
    if not perfil:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Convocatoria CAS no encontrada")

    res = predictor.evaluate_cv(
        codigo_cas=req.codigo_cas,
        texto_cv=req.texto_cv,
        anios_experiencia=req.anios_experiencia,
        grado_academico=req.grado_academico,
        certificaciones_clave=req.certificaciones_clave,
    )
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn(DB_PATH) as conn:
        area_row = conn.execute(
            "SELECT id FROM areas_municipales WHERE codigo = ?", (perfil["area_codigo"],)
        ).fetchone()
        cur = conn.execute(
            """
            INSERT INTO convocatorias_cv (
                codigo_cas, puesto, area_id, postulante_nombre, dni_enmascarado,
                texto_cv, anios_experiencia, grado_academico, certificaciones_clave,
                score_afinidad_ml, categoria_ml, evaluado_en
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                perfil["codigo_cas"],
                perfil["puesto"],
                area_row["id"],
                req.postulante_nombre,
                mask_dni(req.dni),
                req.texto_cv,
                req.anios_experiencia,
                req.grado_academico,
                req.certificaciones_clave,
                res["score_afinidad_ml"],
                res["categoria_ml"],
                now_str,
            ),
        )
        res["id"] = cur.lastrowid
    return res


# ------------------------------------------------------------------
# Feedback Continuo y Reentrenamiento del Modelo ML
# ------------------------------------------------------------------
@app.get("/api/feedback")
def listar_feedback(user: dict[str, Any] = Depends(get_current_user)) -> list[dict[str, Any]]:
    with get_conn(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT f.*, t.expediente, t.prioridad_ml
            FROM feedback_tramites f
            JOIN tramites t ON t.id = f.tramite_id
            ORDER BY f.id DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/feedback", status_code=status.HTTP_201_CREATED)
def registrar_feedback(
    req: FeedbackCreateRequest,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn(DB_PATH) as conn:
        tr = conn.execute("SELECT id, expediente FROM tramites WHERE id = ?", (req.tramite_id,)).fetchone()
        if not tr:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trámite no encontrado")
        cur = conn.execute(
            "INSERT INTO feedback_tramites (tramite_id, autor_tipo, calificacion, prioridad_real_confirmada, comentario, fecha) VALUES (?, ?, ?, ?, ?, ?)",
            (req.tramite_id, req.autor_tipo, req.calificacion, req.prioridad_real_confirmada, req.comentario, now_str),
        )
        return {"id": cur.lastrowid, "expediente": tr["expediente"], "mensaje": "Feedback registrado"}


@app.post("/api/ml/retrain")
def reentrenar_modelos(user: dict[str, Any] = Depends(require_roles("ADMIN", "ESPECIALISTA"))) -> dict[str, Any]:
    """Reentrena los modelos incorporando las confirmaciones de prioridad del feedback."""
    with get_conn(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT t.expediente, tt.codigo AS tipo_codigo, tt.nombre AS tipo_nombre,
                   a.codigo AS area_codigo, a.nombre AS area_nombre,
                   t.asunto, t.descripcion, t.folios, t.documentos_completos,
                   t.canal_ingreso, tt.complejidad, tt.requiere_inspeccion,
                   tt.sla_dias_tupa, t.carga_area_actual, t.dias_transcurridos,
                   t.fecha_ingreso, f.prioridad_real_confirmada AS prioridad,
                   t.tiempo_estimado_dias AS tiempo_resolucion_dias
            FROM feedback_tramites f
            JOIN tramites t ON t.id = f.tramite_id
            JOIN tipos_tramite tt ON tt.id = t.tipo_tramite_id
            JOIN areas_municipales a ON a.id = tt.area_id
            WHERE f.prioridad_real_confirmada IS NOT NULL
            """
        ).fetchall()

    extra_df = None
    if rows:
        recs = []
        for r in rows:
            d = dict(r)
            d["texto_completo"] = f"{d['asunto']}. {d['descripcion']}"
            d["retrasado"] = 1 if d["prioridad"] in ("CRITICA", "ALTA") else 0
            recs.append(d)
        extra_df = pd.DataFrame(recs)

    metrics = train_all_models(extra_feedback_df=extra_df)
    predictor.load_or_train()
    return {"mensaje": "Modelos reentrenados exitosamente con feedback", "metricas": metrics}


@app.get("/api/ml/metrics")
def ml_metrics(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return predictor.get_metrics()


# ------------------------------------------------------------------
# Frontend Estático
# ------------------------------------------------------------------
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
