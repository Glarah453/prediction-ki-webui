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
│   │   └── templates.py
│   │
│   ├── db/
│   │   ├── database.py
│   │   ├── models.py
│   │   └── crud.py
│   │
│   ├── routers/
│   │   ├── home.py
│   │   ├── dataset.py
│   │   ├── models.py
│   │   ├── train.py
│   │   └── predict.py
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
│   │   └── excel_loader.py
│   │
│   └── main.py
│
├── uploaded_excels/
├── .venv/
│
├── .env
├── .gitignore
├── README.md
└── requirements.txt
```
