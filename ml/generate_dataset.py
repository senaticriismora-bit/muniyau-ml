"""Generador de datasets históricos sintéticos realistas para la Municipalidad Provincial de Yau.

Produce dos conjuntos de datos:
1. tramites_historicos.csv (1,200 expedientes históricos para enrutamiento documental,
   priorización predictiva y estimación de tiempo de atención).
2. curriculos_cas.csv (300 postulaciones históricas de convocatorias CAS para el módulo
   de selección y clasificación automática de currículos).
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

AREAS_MUNICIPALES = [
    {
        "codigo": "GDE",
        "nombre": "Gerencia de Desarrollo Económico",
        "sla_horas_base": 48,
        "capacidad_diaria": 14,
    },
    {
        "codigo": "GRD",
        "nombre": "Subgerencia de Gestión del Riesgo y Defensa Civil",
        "sla_horas_base": 72,
        "capacidad_diaria": 10,
    },
    {
        "codigo": "GDU",
        "nombre": "Gerencia de Desarrollo Urbano e Infraestructura",
        "sla_horas_base": 120,
        "capacidad_diaria": 8,
    },
    {
        "codigo": "GAT",
        "nombre": "Gerencia de Administración Tributaria",
        "sla_horas_base": 36,
        "capacidad_diaria": 18,
    },
    {
        "codigo": "SG",
        "nombre": "Secretaría General y Registro Civil",
        "sla_horas_base": 24,
        "capacidad_diaria": 22,
    },
]

TIPOS_TRAMITE = [
    {
        "codigo": "LIC-FUNC",
        "nombre": "Licencia de Funcionamiento Comercial",
        "area_codigo": "GDE",
        "sla_dias_tupa": 4,
        "complejidad": 3,
        "requiere_inspeccion": 1,
        "asuntos": [
            "Solicitud de licencia de funcionamiento para bodega comercial",
            "Autorización municipal de apertura de restaurante turístico",
            "Licencia de funcionamiento para farmacia y botica local",
            "Renovación de licencia comercial para taller mecánico",
            "Licencia de funcionamiento indeterminada para librería",
        ],
        "detalles": [
            "Adjunta declaración jurada, RUC activo y plano de ubicación del local comercial.",
            "Solicita evaluación rápida por inicio de operaciones y contrato de alquiler vigente.",
            "Presenta vigencia de poder, zonificación compatible y croquis de distribución.",
        ],
    },
    {
        "codigo": "CERT-ITSE",
        "nombre": "Certificado de Inspección Técnica de Seguridad (ITSE)",
        "area_codigo": "GRD",
        "sla_dias_tupa": 7,
        "complejidad": 4,
        "requiere_inspeccion": 1,
        "asuntos": [
            "Inspección técnica de seguridad ITSE riesgo medio en establecimiento",
            "Certificado de Defensa Civil ITSE para hospedaje provincial",
            "Renovación urgente de certificado ITSE para centro educativo",
            "Evaluación de condiciones de seguridad y extintores en mercado",
            "Solicitud de inspección ITSE posterior al otorgamiento de licencia",
        ],
        "detalles": [
            "Incluye certificado de operatividad de extintores, pozo a tierra y plan de contingencia.",
            "Requiere programación de inspector de Defensa Civil por aforo mayor a 50 personas.",
            "Adjunta memoria descriptiva de señalización de evacuación y luces de emergencia.",
        ],
    },
    {
        "codigo": "LIC-EDIF",
        "nombre": "Licencia de Edificación y Habilitación Urbana",
        "area_codigo": "GDU",
        "sla_dias_tupa": 15,
        "complejidad": 5,
        "requiere_inspeccion": 1,
        "asuntos": [
            "Licencia de edificación modalidad B para vivienda multifamiliar",
            "Conformidad de obra y declaratoria de edificación urbana",
            "Visación de planos y memoria descriptiva para subdivisión de lote",
            "Autorización de obra menor y cerco perimétrico en zona urbana",
            "Habilitación urbana progresiva y certificado de parámetros urbanísticos",
        ],
        "detalles": [
            "Expediente técnico firmado por arquitecto e ingeniero civil colegiado con FUE completo.",
            "Incluye partida registral SUNARP, estudio de suelos y planos estructurales.",
            "Solicita revisión de comisión técnica urbana y verificación de linderos en campo.",
        ],
    },
    {
        "codigo": "FRAC-TRIB",
        "nombre": "Fraccionamiento de Impuesto Predial y Arbitrios",
        "area_codigo": "GAT",
        "sla_dias_tupa": 3,
        "complejidad": 2,
        "requiere_inspeccion": 0,
        "asuntos": [
            "Solicitud de fraccionamiento de deuda de impuesto predial",
            "Exoneración de arbitrios municipales para adulto mayor",
            "Rectificación de declaración jurada de autovalúo predial",
            "Constancia de no adeudo tributario municipal",
            "Prescripción de deuda tributaria de años anteriores",
        ],
        "detalles": [
            "Presenta copia de DNI, recibo de cuota inicial y estado de cuenta corriente tributario.",
            "Solicita aplicación de beneficio tributario según ordenanza municipal vigente.",
            "Requiere cruce de información catastral y cálculo actualizado de intereses.",
        ],
    },
    {
        "codigo": "PART-REG",
        "nombre": "Copia Certificada de Partida y Registro Civil",
        "area_codigo": "SG",
        "sla_dias_tupa": 2,
        "complejidad": 1,
        "requiere_inspeccion": 0,
        "asuntos": [
            "Copia certificada de partida de nacimiento en archivo municipal",
            "Rectificación administrativa de acta de matrimonio civil",
            "Expedición de partida de defunción y constancia registral",
            "Solicitud de acceso a la información pública Ley 27806",
            "Constancia de posesión y certificación de firma vecinal",
        ],
        "detalles": [
            "Indica año de registro, folio y libro para búsqueda rápida en archivo central.",
            "Adjunta tasa administrativa pagada en caja municipal y sustento documental.",
            "Solicita atención prioritaria por vencimiento de plazo de trámite externo.",
        ],
    },
]

PERFILES_CAS = [
    {
        "codigo_cas": "CAS-001-2026",
        "puesto": "Analista de Gestión Documental y Datos",
        "area_codigo": "SG",
        "experiencia_min_anios": 2,
        "perfil_requerido": (
            "Bachiller o titulado en Ingeniería de Sistemas, Administración o afines. "
            "Experiencia en mesa de partes digital, gestión documental, SQL, Python, "
            "análisis de datos, Ley 29733 y atención al ciudadano en municipalidades."
        ),
        "keywords_positivas": [
            "gestión documental",
            "mesa de partes",
            "python",
            "sql",
            "análisis de datos",
            "municipalidad",
            "tupa",
            "ley 29733",
            "automatización",
            "power bi",
        ],
    },
    {
        "codigo_cas": "CAS-002-2026",
        "puesto": "Especialista Técnico en Inspecciones y Catastro",
        "area_codigo": "GDU",
        "experiencia_min_anios": 3,
        "perfil_requerido": (
            "Ingeniero Civil o Arquitecto colegiado con experiencia en licencias de edificación, "
            "inspecciones ITSE, AutoCAD, GIS catastral, normativa RNE y evaluación de expedientes."
        ),
        "keywords_positivas": [
            "ingeniero civil",
            "arquitecto",
            "edificación",
            "itse",
            "autocad",
            "gis",
            "catastro",
            "rne",
            "defensa civil",
            "expediente técnico",
        ],
    },
    {
        "codigo_cas": "CAS-003-2026",
        "puesto": "Especialista en Desarrollo de Software e IA Municipal",
        "area_codigo": "GDE",
        "experiencia_min_anios": 2,
        "perfil_requerido": (
            "Ingeniero de Software o Sistemas con dominio de Python, scikit-learn, FastAPI, "
            "APIs REST, bases de datos relacionales, Docker y modelos predictivos de Machine Learning."
        ),
        "keywords_positivas": [
            "python",
            "machine learning",
            "scikit-learn",
            "fastapi",
            "api rest",
            "sql",
            "docker",
            "clasificación",
            "nlp",
            "desarrollo web",
        ],
    },
]


def generate_tramites_dataset(n_samples: int = 1200, seed: int = 42) -> pd.DataFrame:
    """Genera registros históricos realistas de trámites administrativos en Yau."""
    rng = np.random.default_rng(seed)
    area_map = {a["codigo"]: a for a in AREAS_MUNICIPALES}
    canales = ["PRESENCIAL", "MESA_VIRTUAL", "MESA_VIRTUAL", "PORTAL_WEB"]
    palabras_urgencia = [
        "urgente por vencimiento de plazo",
        "requiere inspección prioritaria",
        "reclamo por demora previa",
        "solicitud ordinaria en ventanilla",
        "trámite regular ingresado hoy",
    ]

    rows = []
    start_date = datetime(2026, 1, 5, 8, 0, 0)
    for i in range(n_samples):
        tipo = TIPOS_TRAMITE[int(rng.integers(0, len(TIPOS_TRAMITE)))]
        area = area_map[tipo["area_codigo"]]
        asunto_base = tipo["asuntos"][int(rng.integers(0, len(tipo["asuntos"])))]
        detalle_base = tipo["detalles"][int(rng.integers(0, len(tipo["detalles"])))]
        urg_idx = int(rng.choice([0, 1, 2, 3, 4], p=[0.16, 0.14, 0.12, 0.30, 0.28]))
        asunto = f"{asunto_base} ({palabras_urgencia[urg_idx]})"
        # En 4% de casos reales de Mesa de Partes, el ciudadano redacta un texto mixto/ambiguo
        if rng.random() < 0.04:
            otra_desc = TIPOS_TRAMITE[int(rng.integers(0, len(TIPOS_TRAMITE)))]["detalles"][0]
            descripcion = f"{detalle_base} Consulta complementaria: {otra_desc}"
        else:
            descripcion = f"{detalle_base}"

        folios = int(np.clip(rng.normal(tipo["complejidad"] * 7 + 4, 5), 2, 65))
        documentos_completos = int(rng.choice([1, 0], p=[0.74, 0.26]))
        canal = str(rng.choice(canales))
        carga_area = int(np.clip(rng.normal(area["capacidad_diaria"] * 1.15, 5.5), 3, 42))
        dias_transcurridos = int(np.clip(rng.exponential(2.2), 0, 16))

        # Modelo latente realista de riesgo de incumplir SLA y demora real
        ratio_carga = carga_area / area["capacidad_diaria"]
        ratio_plazo = dias_transcurridos / max(tipo["sla_dias_tupa"], 1)
        urgencia_flag = 1.0 if urg_idx in (0, 1, 2) else 0.0

        risk_logit = (
            -3.45
            + 1.65 * ratio_plazo
            + 1.05 * ratio_carga
            + 0.25 * tipo["complejidad"]
            + 1.10 * (1 - documentos_completos)
            + 0.55 * tipo["requiere_inspeccion"]
            + 1.25 * urgencia_flag
            + 0.012 * folios
            + rng.normal(0, 0.12)
        )
        risk_prob = float(1.0 / (1.0 + np.exp(-risk_logit)))

        if risk_prob >= 0.74:
            prioridad = "CRITICA"
        elif risk_prob >= 0.52:
            prioridad = "ALTA"
        elif risk_prob >= 0.30:
            prioridad = "MEDIA"
        else:
            prioridad = "BAJA"

        tiempo_real_dias = float(
            np.clip(
                tipo["sla_dias_tupa"] * (0.45 + 0.52 * ratio_carga)
                + (1 - documentos_completos) * 2.6
                + tipo["requiere_inspeccion"] * 1.4
                + 0.04 * folios
                + rng.normal(0, 0.75),
                0.8,
                28.0,
            )
        )
        retrasado = int(tiempo_real_dias > tipo["sla_dias_tupa"])
        fecha_ing = start_date + timedelta(days=int(rng.integers(0, 300)), hours=int(rng.integers(0, 8)))

        rows.append(
            {
                "expediente": f"EXP-2026-{i+1:04d}",
                "tipo_codigo": tipo["codigo"],
                "tipo_nombre": tipo["nombre"],
                "area_codigo": tipo["area_codigo"],
                "area_nombre": area["nombre"],
                "asunto": asunto,
                "descripcion": descripcion,
                "texto_completo": f"{asunto}. {descripcion}",
                "folios": folios,
                "documentos_completos": documentos_completos,
                "canal_ingreso": canal,
                "complejidad": tipo["complejidad"],
                "requiere_inspeccion": tipo["requiere_inspeccion"],
                "sla_dias_tupa": tipo["sla_dias_tupa"],
                "carga_area_actual": carga_area,
                "dias_transcurridos": dias_transcurridos,
                "fecha_ingreso": fecha_ing.strftime("%Y-%m-%d %H:%M:%S"),
                "prioridad": prioridad,
                "retrasado": retrasado,
                "tiempo_resolucion_dias": round(tiempo_real_dias, 2),
            }
        )

    return pd.DataFrame(rows)


def generate_cvs_dataset(n_samples: int = 300, seed: int = 99) -> pd.DataFrame:
    """Genera 300 CVs históricos para convocatorias CAS municipales."""
    rng = np.random.default_rng(seed)
    nombres_pool = [
        "Carlos Quispe Huamán",
        "Lucía Mendoza Torres",
        "José Ramos Vilca",
        "Ana Paredes Rojas",
        "Miguel Ángel Chávez",
        "Rosa Elena Flores",
        "Diego Salazar Núñez",
        "Valeria Castro León",
        "Jorge Luis Díaz",
        "Camila Gutiérrez Vega",
    ]
    grados = ["TECNICO", "BACHILLER", "TITULADO", "MAESTRIA"]
    grado_peso = {"TECNICO": 0.45, "BACHILLER": 0.72, "TITULADO": 0.90, "MAESTRIA": 1.0}
    distractores = [
        "atención en caja comercial",
        "ventas de mostrador",
        "reparto logístico local",
        "soporte básico de impresoras",
        "digitación general de formularios",
        "archivo físico tradicional",
    ]

    rows = []
    for i in range(n_samples):
        perfil = PERFILES_CAS[int(rng.integers(0, len(PERFILES_CAS)))]
        # Determinar nivel base del postulante
        tier = str(rng.choice(["ALTO", "MEDIO", "BAJO"], p=[0.30, 0.42, 0.28]))
        if tier == "ALTO":
            n_kw = int(rng.integers(5, len(perfil["keywords_positivas"]) + 1))
            anios_exp = int(rng.integers(perfil["experiencia_min_anios"] + 1, 9))
            grado = str(rng.choice(["TITULADO", "MAESTRIA"], p=[0.7, 0.3]))
            certificaciones = int(rng.integers(2, 5))
        elif tier == "MEDIO":
            n_kw = int(rng.integers(3, 6))
            anios_exp = int(rng.integers(max(1, perfil["experiencia_min_anios"] - 1), 5))
            grado = str(rng.choice(["BACHILLER", "TITULADO"], p=[0.6, 0.4]))
            certificaciones = int(rng.integers(1, 3))
        else:
            n_kw = int(rng.integers(0, 3))
            anios_exp = int(rng.integers(0, max(1, perfil["experiencia_min_anios"])))
            grado = str(rng.choice(["TECNICO", "BACHILLER"], p=[0.65, 0.35]))
            certificaciones = int(rng.integers(0, 2))

        matched_kws = list(rng.choice(perfil["keywords_positivas"], size=n_kw, replace=False))
        noise_kws = list(rng.choice(distractores, size=int(rng.integers(1, 3)), replace=False))

        texto_cv = (
            f"Postulante a {perfil['puesto']}. Grado académico: {grado}. "
            f"Experiencia laboral de {anios_exp} años. Competencias y experiencia comprobada en: "
            f"{', '.join(matched_kws + noise_kws)}. "
            f"Cuenta con {certificaciones} certificaciones especializadas vigentes."
        )

        # Cálculo de etiqueta real consistente con comité evaluador
        match_ratio = len(matched_kws) / len(perfil["keywords_positivas"])
        exp_ratio = min(anios_exp / max(perfil["experiencia_min_anios"], 1), 1.5) / 1.5
        score_latente = (
            45.0 * match_ratio
            + 25.0 * exp_ratio
            + 18.0 * grado_peso[grado]
            + 12.0 * min(certificaciones / 3.0, 1.0)
            + rng.normal(0, 4.0)
        )
        score_latente = float(np.clip(score_latente, 8.0, 99.0))

        if score_latente >= 72.0 and anios_exp >= perfil["experiencia_min_anios"]:
            categoria = "APTO_PRIORITARIO"
        elif score_latente >= 50.0:
            categoria = "APTO"
        else:
            categoria = "NO_APTO"

        nombre = f"{nombres_pool[i % len(nombres_pool)]}"
        rows.append(
            {
                "codigo_cas": perfil["codigo_cas"],
                "puesto": perfil["puesto"],
                "area_codigo": perfil["area_codigo"],
                "perfil_requerido": perfil["perfil_requerido"],
                "postulante_nombre": nombre,
                "dni_enmascarado": f"****{1000 + (i * 37) % 9000}",
                "anios_experiencia": anios_exp,
                "experiencia_min_req": perfil["experiencia_min_anios"],
                "grado_academico": grado,
                "certificaciones_clave": certificaciones,
                "coincidencias_clave": len(matched_kws),
                "texto_cv": texto_cv,
                "score_objetivo": round(score_latente, 2),
                "categoria": categoria,
            }
        )

    return pd.DataFrame(rows)


def main() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    df_tramites = generate_tramites_dataset()
    df_cvs = generate_cvs_dataset()

    tramites_path = os.path.join(DATA_DIR, "tramites_historicos.csv")
    cvs_path = os.path.join(DATA_DIR, "curriculos_cas.csv")
    df_tramites.to_csv(tramites_path, index=False, encoding="utf-8")
    df_cvs.to_csv(cvs_path, index=False, encoding="utf-8")

    print(f"Generado {tramites_path}: {len(df_tramites)} registros")
    print("Distribución prioridad:", df_tramites["prioridad"].value_counts().to_dict())
    print(f"Generado {cvs_path}: {len(df_cvs)} registros")
    print("Distribución CVs:", df_cvs["categoria"].value_counts().to_dict())


if __name__ == "__main__":
    main()
