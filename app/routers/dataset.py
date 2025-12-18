from fastapi import APIRouter, Request, UploadFile, File
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

import shutil
import os

from app.db.database import SessionLocal
from app.services.excel_loader import load_excel
from app.db import crud


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

UPLOAD_DIR = "uploaded_excels"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.get("/", response_class=HTMLResponse)
def dataset_page(request: Request):
    return templates.TemplateResponse(
        "dataset.html",
        {"request": request}
    )

@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):
    # aquí luego conectas Excel → pandas → PostgreSQL
    return {"status": "Dataset uploaded", "filename": file.filename}

@router.post("/upload_excel")
def upload_excel_dataset(file: UploadFile = File(...)):
    """
    Próximo paso:
    - leer Excel con pandas
    - normalizar columnas
    - insertar en PostgreSQL
    """
    file_path = f"{UPLOAD_DIR}/{file.filename}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    df = load_excel(file_path)
    db = SessionLocal()

    inserted = 0
    for _, row in df.iterrows():
        protein = crud.get_or_create_protein(db, row["protein"])
        voc = crud.get_or_create_voc(db, row["voc"])
        crud.insert_pair(db, protein.id, voc.id, row["ki_log"])
        inserted += 1

    db.close()

    return {
        "status": "Excel procesado",
        "rows_inserted": inserted
    }

