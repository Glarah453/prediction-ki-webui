# **Prediction-ki-webui**

## Instalaciön de entornos y librerias

### Librerias y versiones:

 - [Python 3.11.9](https://www.python.org/downloads/release/python-3119/)
 - fastapi 0.124.4
 - uvicorn 0.38.0
 - jinja2 3.1.6
 - python-multipart 0.0.21
 - pandas 2.3.3
 - scikit-learn 1.8.0
 - xgboost 3.1.2
 - lightgbm 4.6.0
 - sqlalchemy 2.0.45
 - psycopg2-binary 2.9.11
 - openpyxl 3.1.5


### Instalación de entorno python

```bash
python3 -m venv .venv
```

### Activación del entorno

```bash
.venv\Scripts\activate.bat 
```

### Instalación de librerias

```bash
pip install -r requirements.txt 
```

## Ejecutar el servidor fastapi

```bash
uvicorn app.main:app --reload
```

## Estructura del proyecto:

```txt
ki_platform/
│
├── app/
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── ranking_cache.py
│   │   └── templates.py
│   │
│   ├── db/
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── crud_features.py
│   │   └── crud.py
│   │
│   ├── ml/
│   │   ├── datasets/
│   │   │   ├── dataset_builder.py
│   │   │   └── dataset_cache.py
│   │   │
│   │   ├── evaluation/
│   │   │   ├── compare_models.py
│   │   │   └── evaluate_model.py
│   │   │
│   │   ├── features/
│   │   │   ├── protein_features.py
│   │   │   └── voc_features.py
│   │   │
│   │   ├── preprocessing/
│   │   │   └── preprocess.py
│   │   │
│   │   ├── prediction/
│   │   │   └── predictor.py
│   │   │
│   │   ├── models/
│   │   │   ├── base_model.py
│   │   │   ├── xgb_model.py
│   │   │   └── lgbm_model.py
│   │   │
│   │   ├── optimization/
│   │   │   ├── base_optimizer.py
│   │   │   ├── xgb_bayes_opt.py
│   │   │   └── lgbm_bayes_opt.py
│   │   │
│   │   ├── registry/
│   │   │   ├── model_registry.py
│   │   │   └── model_metadata.json
│   │   │
│   │   └── artifacts/
│   │       └── models/
│   │           ├── xgb_v0/
│   │           │    ├── model.pkl
│   │           │    ├── scaler.pkl
│   │           │    ├── features.json
│   │           │    └── feature_config.json
│   │           └── lgbm_v0/
│   │                ├── model.pkl
│   │                ├── scaler.pkl
│   │                ├── features.json
│   │                └── feature_config.json
│   │
│   ├── routers/
│   │   ├── home.py
│   │   ├── dataset.py
│   │   ├── models.py
│   │   ├── train.py
│   │   └── predict.py
│   │
│   ├── scripts_data/
│   │   ├── build_dataset_test.py
│   │   ├── create_tables.py
│   │   └── load_inital_data.py
│   │
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── dataset.html
│   │   ├── models.html
│   │   ├── train.html
│   │   ├── predict.html
│   │   └── new_protein.html
│   │
│   ├── static/
│   │   └── style.css
│   │
│   ├── services/
│   │   ├── feature_pipeline.py
│   │   └── excel_loader.py
│   │
│   └── main.py
│
├── cache/
├── original_data/
│   ├── cov_descriptors.xlsx
│   ├── dataset_cov_obps_4 - 1459x3427.xlsx
│   ├── dataset_smina - 1459x3057.xlsx
│   └── pbp_gobp_descriptors.xlsx
│
├── uploaded_excels/
├── .venv/
│
├── .env
├── .gitignore
├── README.md
└── requirements.txt
```
