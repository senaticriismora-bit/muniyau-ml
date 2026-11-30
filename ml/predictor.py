"""Inferencia en tiempo real sobre los 4 modelos entrenados de MuniYau ML."""

from __future__ import annotations

import json
import os
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ml.generate_dataset import AREAS_MUNICIPALES, PERFILES_CAS, TIPOS_TRAMITE
from ml.train_models import AREA_CAPACIDAD, MODELS_DIR, train_all_models


class MuniMLPredictor:
    """Carga y ejecuta los artefactos joblib entrenados para trámites y CVs."""

    def __init__(self) -> None:
        self._routing = None
        self._priority = None
        self._time = None
        self._cv = None
        self._metrics: dict[str, Any] = {}
        self.load_or_train()

    def load_or_train(self) -> None:
        required = [
            "routing_model.joblib",
            "priority_model.joblib",
            "time_model.joblib",
            "cv_model.joblib",
            "metrics.json",
        ]
        if not all(os.path.exists(os.path.join(MODELS_DIR, f)) for f in required):
            train_all_models()

        self._routing = joblib.load(os.path.join(MODELS_DIR, "routing_model.joblib"))
        self._priority = joblib.load(os.path.join(MODELS_DIR, "priority_model.joblib"))
        self._time = joblib.load(os.path.join(MODELS_DIR, "time_model.joblib"))
        self._cv = joblib.load(os.path.join(MODELS_DIR, "cv_model.joblib"))
        with open(os.path.join(MODELS_DIR, "metrics.json"), "r", encoding="utf-8") as f:
            self._metrics = json.load(f)

    def get_metrics(self) -> dict[str, Any]:
        return self._metrics

    def predict_tramite(
        self,
        *,
        asunto: str,
        descripcion: str,
        tipo_codigo: str,
        canal_ingreso: str,
        folios: int,
        documentos_completos: int,
        carga_area_actual: int,
        dias_transcurridos: int = 0,
    ) -> dict[str, Any]:
        """Predice área sugerida, prioridad crítica, riesgo de retraso y días estimados."""
        tipo_info = next((t for t in TIPOS_TRAMITE if t["codigo"] == tipo_codigo), TIPOS_TRAMITE[0])
        texto = f"{asunto}. {descripcion}".strip()

        # 1. Enrutamiento NLP basado en texto
        area_pred = str(self._routing.predict([texto])[0])
        routing_probs = self._routing.predict_proba([texto])[0]
        routing_conf = float(np.max(routing_probs))
        area_name = next((a["nombre"] for a in AREAS_MUNICIPALES if a["codigo"] == area_pred), area_pred)

        # Usar el área del tipo de trámite como respaldo si confianza NLP < 0.45
        area_para_modelo = area_pred if routing_conf >= 0.45 else tipo_info["area_codigo"]

        X = pd.DataFrame(
            [
                {
                    "texto_completo": texto,
                    "tipo_codigo": tipo_info["codigo"],
                    "area_codigo": area_para_modelo,
                    "canal_ingreso": canal_ingreso,
                    "folios": folios,
                    "documentos_completos": documentos_completos,
                    "complejidad": tipo_info["complejidad"],
                    "requiere_inspeccion": tipo_info["requiere_inspeccion"],
                    "sla_dias_tupa": tipo_info["sla_dias_tupa"],
                    "carga_area_actual": carga_area_actual,
                    "dias_transcurridos": dias_transcurridos,
                    "ratio_plazo": dias_transcurridos / max(tipo_info["sla_dias_tupa"], 1),
                    "ratio_carga": carga_area_actual / AREA_CAPACIDAD.get(area_para_modelo, 14.0),
                }
            ]
        )

        # 2. Prioridad y probabilidad ponderada de riesgo crítico/alto
        prioridad_pred = str(self._priority.predict(X)[0])
        proba_vec = self._priority.predict_proba(X)[0]
        class_probs = {cls: float(p) for cls, p in zip(self._priority.classes_, proba_vec)}
        score_riesgo = float(
            np.clip(
                class_probs.get("CRITICA", 0.0) * 1.0
                + class_probs.get("ALTA", 0.0) * 0.72
                + class_probs.get("MEDIA", 0.0) * 0.35
                + class_probs.get("BAJA", 0.0) * 0.08,
                0.02,
                0.99,
            )
        )

        # 3. Tiempo estimado de resolución
        dias_est = float(np.clip(self._time.predict(X)[0], 0.5, 30.0))

        return {
            "area_derivada_ml": area_pred,
            "area_derivada_nombre": area_name,
            "confianza_enrutamiento": round(routing_conf, 4),
            "prioridad_ml": prioridad_pred,
            "score_riesgo_retraso": round(score_riesgo, 4),
            "probabilidades_prioridad": {k: round(v, 4) for k, v in class_probs.items()},
            "tiempo_estimado_dias": round(dias_est, 2),
        }

    def evaluate_cv(
        self,
        *,
        codigo_cas: str,
        texto_cv: str,
        anios_experiencia: int,
        grado_academico: str,
        certificaciones_clave: int,
    ) -> dict[str, Any]:
        """Evalúa un CV con similitud coseno TF-IDF y RandomForestClassifier."""
        perfil = next((p for p in PERFILES_CAS if p["codigo_cas"] == codigo_cas), PERFILES_CAS[0])
        texto_lower = texto_cv.lower()
        matched = [kw for kw in perfil["keywords_positivas"] if kw in texto_lower]

        # Similitud coseno entre texto del CV y perfil requerido del puesto
        vec = TfidfVectorizer(ngram_range=(1, 2))
        mat = vec.fit_transform([perfil["perfil_requerido"], texto_cv])
        sim_coseno = float(cosine_similarity(mat[0:1], mat[1:2])[0, 0])

        X = pd.DataFrame(
            [
                {
                    "texto_cv": texto_cv,
                    "codigo_cas": perfil["codigo_cas"],
                    "grado_academico": grado_academico,
                    "anios_experiencia": anios_experiencia,
                    "experiencia_min_req": perfil["experiencia_min_anios"],
                    "certificaciones_clave": certificaciones_clave,
                    "coincidencias_clave": len(matched),
                }
            ]
        )

        categoria_pred = str(self._cv.predict(X)[0])
        proba = self._cv.predict_proba(X)[0]
        probs = {cls: float(p) for cls, p in zip(self._cv.classes_, proba)}

        score_afinidad = float(
            np.clip(
                probs.get("APTO_PRIORITARIO", 0.0) * 92.0
                + probs.get("APTO", 0.0) * 64.0
                + probs.get("NO_APTO", 0.0) * 24.0
                + sim_coseno * 12.0,
                5.0,
                99.5,
            )
        )

        return {
            "codigo_cas": perfil["codigo_cas"],
            "puesto": perfil["puesto"],
            "categoria_ml": categoria_pred,
            "score_afinidad_ml": round(score_afinidad, 2),
            "similitud_textual": round(sim_coseno, 4),
            "competencias_detectadas": matched,
            "probabilidades": {k: round(v, 4) for k, v in probs.items()},
        }
