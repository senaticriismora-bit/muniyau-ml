# MuniYau ML 🏛️

> Sistema automatizado de gestión documental y selección de currículos mediante Machine Learning para la **Municipalidad Provincial de Yau**.

**Alumno:** MORA DAMIAN CHRISTIAN ALFREDO · ID 1556590  
**Carrera:** Ingeniería de Software con Inteligencia Artificial · Semestre V  
**Módulo:** PIAD-528 — Taller de Desarrollo de Aplicaciones con Machine Learning · SENATI

---

## ✨ Características principales

| Módulo | Tecnología | Métrica real |
|--------|-----------|-------------|
| Enrutamiento documental NLP | TF-IDF + LogisticRegression | Accuracy **100%** |
| Priorización de trámites críticos | GradientBoostingClassifier | ROC-AUC **92.5%** |
| Estimación de tiempo SLA | GradientBoostingRegressor | R² **0.978** |
| Selección de currículos CAS | TF-IDF Coseno + RandomForest | Accuracy **81.7%** |

- 🔒 **Privacidad:** enmascaramiento y hash SHA-256 de DNI (Ley N.° 29733)
- 📢 **Transparencia:** alertas Email/SMS/Portal en tiempo real (Ley N.° 27806)
- 🗃️ **BD relacional 3FN:** 8 tablas con integridad referencial en SQLite
- 🐳 **Docker:** imagen `python:3.12-slim` sin usuario root
- ✅ **Pruebas:** 3/3 tests pytest aprobados (API + ML)

---

## 🗂️ Estructura del proyecto

```
muniyau-ml/
├── backend/          # FastAPI + SQLAlchemy + RBAC
│   ├── main.py       # Endpoints REST y lógica de negocio
│   └── db.py         # Modelos ORM y esquema 3FN
├── ml/               # Pipeline de Machine Learning
│   ├── generate_dataset.py   # Generación de dataset histórico
│   ├── train_models.py       # Entrenamiento de los 4 modelos
│   └── predictor.py          # Inferencia en tiempo real
├── frontend/         # SPA HTML5/CSS3/JS (sin framework)
│   ├── index.html
│   ├── styles.css    # Paleta Violet/Teal/Slate
│   └── app.js
├── models/           # Artefactos .joblib entrenados
├── data/             # Dataset CSV + base de datos SQLite
├── assets/           # Figuras y diagramas PNG
├── scripts/
│   ├── generate_assets.py    # Captura screenshots del sistema
│   └── fill_senati_docx.py   # Genera entregable SENATI
├── tests/
│   └── test_api_and_ml.py    # Suite pytest
├── Dockerfile
└── requirements.txt
```

---

## 🚀 Inicio rápido (local)

### Requisitos
- Python ≥ 3.11
- (Opcional) Docker Desktop

### Instalación
```bash
git clone https://github.com/TU_USUARIO/muniyau-ml.git
cd muniyau-ml
pip install -r requirements.txt
```

### Entrenar modelos
```bash
python ml/generate_dataset.py
python ml/train_models.py
```

### Levantar servidor
```bash
uvicorn backend.main:app --reload --port 8000
# Abrir http://localhost:8000
```

### Ejecutar pruebas
```bash
pytest tests/ -v
```

### Docker
```bash
docker build -t muniyau-ml .
docker run -p 8000:8000 muniyau-ml
```

---

## 📐 Arquitectura

```
┌─────────────────── Capa de Presentación ───────────────────┐
│  Panel SPA · Mesa de Partes · Portal Transparencia          │
└─────────────────────────────────────────────────────────────┘
                    ▼ HTTPS / JSON / RBAC
┌─────────────── Capa de Lógica ML (FastAPI) ────────────────┐
│  Enrutador NLP · Predictor Prioridad · Estimador SLA        │
│  Selector CVs CAS                                           │
└─────────────────────────────────────────────────────────────┘
                 ▼ ORM / SQL Parametrizado
┌──────────────── Capa de Datos (SQLite 3FN) ────────────────┐
│  8 tablas normalizadas · Hash DNI · Artefactos Joblib       │
└─────────────────────────────────────────────────────────────┘
```

---

## 📋 Normativa aplicada

- **Ley N.° 29733** — Protección de Datos Personales (hash + enmascaramiento de DNI)
- **Ley N.° 27806** — Transparencia y Acceso a la Información Pública
- **ISO/IEC 25010** — Calidad del software
- **OWASP API Security** — Seguridad de API REST

---

## 📄 Licencia

Proyecto académico SENATI — uso educativo.
