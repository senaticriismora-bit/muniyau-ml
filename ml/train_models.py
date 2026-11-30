"""Entrenamiento y evaluación de los 4 modelos de Machine Learning de MuniYau ML.

Modelos entrenados con scikit-learn (sin reglas fijas ni métricas simuladas):
1. Enrutador Documental (TF-IDF + LogisticRegression): clasifica el área municipal
   competente a partir del asunto y descripción del documento.
2. Predictor de Prioridad Crítica y Riesgo de Retraso (ColumnTransformer con TF-IDF +
   variables tabulares + RandomForestClassifier balanceado): asigna prioridad
   (CRITICA, ALTA, MEDIA, BAJA) y probabilidad de riesgo.
3. Estimador de Tiempo de Resolución (ColumnTransformer + GradientBoostingRegressor):
   predice los días estimados de atención para alertas ciudadanas y detección de cuellos de botella.
4. Clasificador/Rankeador de Currículos CAS (TF-IDF + variables curriculares +
   RandomForestClassifier): evalúa candidatos en APTO_PRIORITARIO, APTO o NO_APTO.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.generate_dataset import DATA_DIR, main as generate_data_main

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")

PRIORITY_ORDER = ["BAJA", "MEDIA", "ALTA", "CRITICA"]
CV_ORDER = ["NO_APTO", "APTO", "APTO_PRIORITARIO"]


SPANISH_STOP_WORDS = [
    "de", "la", "el", "en", "y", "para", "por", "con", "del", "a", "al", "los", "las", "un", "una", "su", "sus",
]


AREA_CAPACIDAD = {"GDE": 14.0, "GRD": 10.0, "GDU": 8.0, "GAT": 18.0, "SG": 22.0}


def _add_ratio_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    cap = out["area_codigo"].map(AREA_CAPACIDAD).fillna(14.0)
    out["ratio_plazo"] = out["dias_transcurridos"] / out["sla_dias_tupa"].clip(lower=1)
    out["ratio_carga"] = out["carga_area_actual"] / cap
    return out


def train_all_models(extra_feedback_df: pd.DataFrame | None = None) -> dict[str, Any]:
    """Entrena los 4 modelos, persiste artefactos .joblib y guarda métricas reales."""
    os.makedirs(MODELS_DIR, exist_ok=True)
    tramites_path = os.path.join(DATA_DIR, "tramites_historicos.csv")
    cvs_path = os.path.join(DATA_DIR, "curriculos_cas.csv")
    if not os.path.exists(tramites_path) or not os.path.exists(cvs_path):
        generate_data_main()

    df_t = pd.read_csv(tramites_path)
    if extra_feedback_df is not None and len(extra_feedback_df) > 0:
        df_t = pd.concat([df_t, extra_feedback_df], ignore_index=True)

    df_cv = pd.read_csv(cvs_path)

    # ------------------------------------------------------------------
    # MODELO 1: Enrutamiento documental (NLP TF-IDF + Regresión Logística)
    # ------------------------------------------------------------------
    X1 = df_t["texto_completo"].fillna("")
    y1 = df_t["area_codigo"]
    X1_train, X1_test, y1_train, y1_test = train_test_split(
        X1, y1, test_size=0.20, random_state=42, stratify=y1
    )
    routing_pipeline = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=1200, min_df=2)),
            ("clf", LogisticRegression(max_iter=1000, C=2.0)),
        ]
    )
    routing_pipeline.fit(X1_train, y1_train)
    y1_pred = routing_pipeline.predict(X1_test)
    m1_metrics = {
        "nombre": "Enrutador Documental NLP (TF-IDF + LogisticRegression)",
        "muestras_entrenamiento": int(len(X1_train)),
        "muestras_prueba": int(len(X1_test)),
        "accuracy": round(float(accuracy_score(y1_test, y1_pred)), 4),
        "f1_macro": round(float(f1_score(y1_test, y1_pred, average="macro")), 4),
        "precision_macro": round(float(precision_score(y1_test, y1_pred, average="macro")), 4),
        "recall_macro": round(float(recall_score(y1_test, y1_pred, average="macro")), 4),
    }

    # ------------------------------------------------------------------
    # MODELO 2: Priorización predictiva de trámites críticos
    # ------------------------------------------------------------------
    feature_cols_t = [
        "texto_completo",
        "tipo_codigo",
        "area_codigo",
        "canal_ingreso",
        "folios",
        "documentos_completos",
        "complejidad",
        "requiere_inspeccion",
        "sla_dias_tupa",
        "carga_area_actual",
        "dias_transcurridos",
    ]
    X2 = _add_ratio_features(df_t[feature_cols_t])
    y2 = df_t["prioridad"]

    X2_train, X2_test, y2_train, y2_test = train_test_split(
        X2, y2, test_size=0.20, random_state=42, stratify=y2
    )

    preprocessor_t = ColumnTransformer(
        transformers=[
            (
                "txt",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    max_features=70,
                    min_df=4,
                    stop_words=SPANISH_STOP_WORDS,
                ),
                "texto_completo",
            ),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["tipo_codigo", "area_codigo", "canal_ingreso"]),
            (
                "num",
                StandardScaler(),
                [
                    "folios",
                    "documentos_completos",
                    "complejidad",
                    "requiere_inspeccion",
                    "sla_dias_tupa",
                    "carga_area_actual",
                    "dias_transcurridos",
                    "ratio_plazo",
                    "ratio_carga",
                ],
            ),
        ]
    )

    priority_pipeline = Pipeline(
        [
            ("prep", preprocessor_t),
            (
                "clf",
                GradientBoostingClassifier(
                    n_estimators=220,
                    max_depth=3,
                    learning_rate=0.06,
                    subsample=0.9,
                    random_state=42,
                ),
            ),
        ]
    )
    priority_pipeline.fit(X2_train, y2_train)
    y2_pred = priority_pipeline.predict(X2_test)
    y2_proba = priority_pipeline.predict_proba(X2_test)

    classes_order = [c for c in PRIORITY_ORDER if c in priority_pipeline.classes_]
    cm2 = confusion_matrix(y2_test, y2_pred, labels=classes_order).tolist()
    try:
        roc_auc_2 = float(
            roc_auc_score(y2_test, y2_proba, multi_class="ovr", average="macro", labels=priority_pipeline.classes_)
        )
    except ValueError:
        roc_auc_2 = 0.0

    # Importancia agregada de variables numéricas/categóricas
    rf_model = priority_pipeline.named_steps["clf"]
    feat_names = priority_pipeline.named_steps["prep"].get_feature_names_out()
    importances = rf_model.feature_importances_
    grouped_imp: dict[str, float] = {}
    for name, val in zip(feat_names, importances):
        if name.startswith("txt__"):
            key = "Texto del Asunto (TF-IDF)"
        elif name.startswith("cat__tipo_codigo"):
            key = "Tipo de Trámite"
        elif name.startswith("cat__area_codigo"):
            key = "Área Municipal"
        elif name.startswith("cat__canal_ingreso"):
            key = "Canal de Ingreso"
        else:
            key = name.replace("num__", "")
        grouped_imp[key] = grouped_imp.get(key, 0.0) + float(val)
    top_features_priority = [
        {"feature": k, "importance": round(v, 4)}
        for k, v in sorted(grouped_imp.items(), key=lambda x: x[1], reverse=True)[:8]
    ]

    m2_metrics = {
        "nombre": "Clasificador de Prioridad y Riesgo (GradientBoostingClassifier)",
        "muestras_entrenamiento": int(len(X2_train)),
        "muestras_prueba": int(len(X2_test)),
        "accuracy": round(float(accuracy_score(y2_test, y2_pred)), 4),
        "f1_macro": round(float(f1_score(y2_test, y2_pred, average="macro")), 4),
        "precision_macro": round(float(precision_score(y2_test, y2_pred, average="macro")), 4),
        "recall_macro": round(float(recall_score(y2_test, y2_pred, average="macro")), 4),
        "roc_auc_ovr": round(roc_auc_2, 4),
        "labels": classes_order,
        "confusion_matrix": cm2,
        "feature_importance": top_features_priority,
    }

    # ------------------------------------------------------------------
    # MODELO 3: Estimación de tiempo de resolución en días (Regresión)
    # ------------------------------------------------------------------
    y3 = df_t["tiempo_resolucion_dias"]
    X3_train, X3_test, y3_train, y3_test = train_test_split(X2, y3, test_size=0.20, random_state=42)
    preprocessor_reg = ColumnTransformer(
        transformers=[
            ("txt", TfidfVectorizer(ngram_range=(1, 1), max_features=120, min_df=2), "texto_completo"),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["tipo_codigo", "area_codigo", "canal_ingreso"]),
            (
                "num",
                StandardScaler(),
                [
                    "folios",
                    "documentos_completos",
                    "complejidad",
                    "requiere_inspeccion",
                    "sla_dias_tupa",
                    "carga_area_actual",
                    "dias_transcurridos",
                ],
            ),
        ]
    )
    time_pipeline = Pipeline(
        [
            ("prep", preprocessor_reg),
            (
                "reg",
                GradientBoostingRegressor(
                    n_estimators=160, max_depth=4, learning_rate=0.06, random_state=42
                ),
            ),
        ]
    )
    time_pipeline.fit(X3_train, y3_train)
    y3_pred = time_pipeline.predict(X3_test)
    m3_metrics = {
        "nombre": "Estimador de Tiempo de Atención (GradientBoostingRegressor)",
        "muestras_entrenamiento": int(len(X3_train)),
        "muestras_prueba": int(len(X3_test)),
        "mae_dias": round(float(mean_absolute_error(y3_test, y3_pred)), 4),
        "rmse_dias": round(float(root_mean_squared_error(y3_test, y3_pred)), 4),
        "r2": round(float(r2_score(y3_test, y3_pred)), 4),
    }

    # ------------------------------------------------------------------
    # MODELO 4: Clasificación y selección automática de currículos (CAS)
    # ------------------------------------------------------------------
    X4 = df_cv[
        [
            "texto_cv",
            "codigo_cas",
            "grado_academico",
            "anios_experiencia",
            "experiencia_min_req",
            "certificaciones_clave",
            "coincidencias_clave",
        ]
    ].copy()
    y4 = df_cv["categoria"]
    X4_train, X4_test, y4_train, y4_test = train_test_split(
        X4, y4, test_size=0.20, random_state=42, stratify=y4
    )
    prep_cv = ColumnTransformer(
        transformers=[
            ("txt", TfidfVectorizer(ngram_range=(1, 2), max_features=300, min_df=2), "texto_cv"),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["codigo_cas", "grado_academico"]),
            (
                "num",
                StandardScaler(),
                ["anios_experiencia", "experiencia_min_req", "certificaciones_clave", "coincidencias_clave"],
            ),
        ]
    )
    cv_pipeline = Pipeline(
        [
            ("prep", prep_cv),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=160,
                    max_depth=10,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    cv_pipeline.fit(X4_train, y4_train)
    y4_pred = cv_pipeline.predict(X4_test)
    cv_labels = [c for c in CV_ORDER if c in cv_pipeline.classes_]
    m4_metrics = {
        "nombre": "Selector de Currículos CAS NLP (TF-IDF + RandomForestClassifier)",
        "muestras_entrenamiento": int(len(X4_train)),
        "muestras_prueba": int(len(X4_test)),
        "accuracy": round(float(accuracy_score(y4_test, y4_pred)), 4),
        "f1_macro": round(float(f1_score(y4_test, y4_pred, average="macro")), 4),
        "precision_macro": round(float(precision_score(y4_test, y4_pred, average="macro")), 4),
        "recall_macro": round(float(recall_score(y4_test, y4_pred, average="macro")), 4),
        "labels": cv_labels,
        "confusion_matrix": confusion_matrix(y4_test, y4_pred, labels=cv_labels).tolist(),
    }

    # Guardar modelos
    joblib.dump(routing_pipeline, os.path.join(MODELS_DIR, "routing_model.joblib"))
    joblib.dump(priority_pipeline, os.path.join(MODELS_DIR, "priority_model.joblib"))
    joblib.dump(time_pipeline, os.path.join(MODELS_DIR, "time_model.joblib"))
    joblib.dump(cv_pipeline, os.path.join(MODELS_DIR, "cv_model.joblib"))

    metrics_report = {
        "entrenado_en": datetime.now().isoformat(timespec="seconds"),
        "registros_feedback_extra": int(len(extra_feedback_df)) if extra_feedback_df is not None else 0,
        "modelo_enrutamiento": m1_metrics,
        "modelo_prioridad": m2_metrics,
        "modelo_tiempo": m3_metrics,
        "modelo_curriculos": m4_metrics,
    }
    with open(os.path.join(MODELS_DIR, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics_report, f, indent=2, ensure_ascii=False)

    return metrics_report


if __name__ == "__main__":
    report = train_all_models()
    print(json.dumps(report, indent=2, ensure_ascii=False))
