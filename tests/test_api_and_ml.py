"""Pruebas automatizadas de los modelos ML, API REST, RBAC, Ley 29733 y alertas."""

from __future__ import annotations

import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.main import app


def _get_token(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()["token"]


def test_ml_metrics_and_dashboard():
    with TestClient(app) as client:
        token = _get_token(client, "admin@muniyau.gob.pe", "AdminYau2026!")
        res = client.get("/api/dashboard", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        data = res.json()
        assert data["kpis"]["total_tramites"] >= 28
        assert data["metricas_ml"]["modelo_enrutamiento"]["accuracy"] >= 0.90
        assert data["metricas_ml"]["modelo_prioridad"]["roc_auc_ovr"] >= 0.85
        assert data["metricas_ml"]["modelo_tiempo"]["r2"] >= 0.90
        assert data["metricas_ml"]["modelo_curriculos"]["accuracy"] >= 0.75


def test_ley_29733_consent_and_pii_masking():
    with TestClient(app) as client:
        token = _get_token(client, "mesapartes@muniyau.gob.pe", "MesaYau2026!")
        # Sin consentimiento debe bloquearse (Ley 29733)
        bad = client.post(
            "/api/tramites",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "dni": "71234567",
                "nombres_ciudadano": "Ciudadano Prueba",
                "correo": "prueba@correo.pe",
                "consentimiento_datos": False,
                "tipo_codigo": "CERT-ITSE",
                "asunto": "Inspección urgente ITSE",
                "descripcion": "Local comercial requiere inspección",
            },
        )
        assert bad.status_code == 400

        # Con consentimiento: predice ML, crea alerta automática y enmascara DNI en seguimiento público
        ok = client.post(
            "/api/tramites",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "dni": "71234567",
                "nombres_ciudadano": "Ciudadano Prueba",
                "correo": "prueba@correo.pe",
                "consentimiento_datos": True,
                "tipo_codigo": "CERT-ITSE",
                "asunto": "Renovación urgente de certificado ITSE (requiere inspección prioritaria)",
                "descripcion": "Adjunta extintores y plan de contingencia.",
                "folios": 15,
                "documentos_completos": False,
            },
        )
        assert ok.status_code == 201
        body = ok.json()
        assert body["prediccion_ml"]["prioridad_ml"] in ("CRITICA", "ALTA", "MEDIA", "BAJA")
        assert "Municipalidad Provincial de Yau" in body["alerta_generada"]

        exp = body["expediente"]
        pub = client.get(f"/api/public/seguimiento/{exp}")
        assert pub.status_code == 200
        pub_data = pub.json()
        assert pub_data["expediente"]["dni_enmascarado"] == "****4567"
        assert "71234567" not in str(pub_data)
        assert len(pub_data["historial_alertas"]) >= 1


def test_rbac_and_cv_screening_and_feedback_retrain():
    with TestClient(app) as client:
        mesa_token = _get_token(client, "mesapartes@muniyau.gob.pe", "MesaYau2026!")
        # Mesa de Partes no puede evaluar CVs de RRHH
        forbidden = client.post(
            "/api/cvs/evaluar",
            headers={"Authorization": f"Bearer {mesa_token}"},
            json={
                "codigo_cas": "CAS-003-2026",
                "postulante_nombre": "Postulante Test",
                "dni": "76543219",
                "texto_cv": "Experiencia en Python, FastAPI, scikit-learn, Docker y SQL.",
                "anios_experiencia": 4,
                "grado_academico": "TITULADO",
                "certificaciones_clave": 3,
            },
        )
        assert forbidden.status_code == 403

        rrhh_token = _get_token(client, "rrhh@muniyau.gob.pe", "RrhhYau2026!")
        ok_cv = client.post(
            "/api/cvs/evaluar",
            headers={"Authorization": f"Bearer {rrhh_token}"},
            json={
                "codigo_cas": "CAS-003-2026",
                "postulante_nombre": "Postulante IA Senior",
                "dni": "76543219",
                "texto_cv": "Ingeniero de Software con experiencia en Python, scikit-learn, FastAPI, API REST, SQL, Docker, machine learning y NLP.",
                "anios_experiencia": 5,
                "grado_academico": "MAESTRIA",
                "certificaciones_clave": 4,
            },
        )
        assert ok_cv.status_code == 201
        cv_data = ok_cv.json()
        assert cv_data["categoria_ml"] in ("APTO_PRIORITARIO", "APTO")
        assert cv_data["score_afinidad_ml"] >= 60.0

        # Feedback y reentrenamiento por ADMIN
        admin_token = _get_token(client, "admin@muniyau.gob.pe", "AdminYau2026!")
        fb = client.post(
            "/api/feedback",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "tramite_id": 1,
                "autor_tipo": "PERSONAL",
                "calificacion": 5,
                "prioridad_real_confirmada": "CRITICA",
                "comentario": "Confirmado en prueba automatizada.",
            },
        )
        assert fb.status_code == 201

        retrain = client.post("/api/ml/retrain", headers={"Authorization": f"Bearer {admin_token}"})
        assert retrain.status_code == 200
        assert retrain.json()["metricas"]["registros_feedback_extra"] >= 1
