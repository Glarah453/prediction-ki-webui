from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

# import shutil
import uuid
import os
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
# from app.core.templates import templates
from app.db.database import get_db
from app.services.excel_loader import load_excel, normalize_columns
from app.services.feature_pipeline import ingest_dataset
from app.db import crud


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

UPLOAD_DIR = "uploaded_excels"
os.makedirs(UPLOAD_DIR, exist_ok=True)



@router.get("/", response_class=HTMLResponse)
def dataset_page(request: Request):
    return templates.TemplateResponse(
        "dataset.html",
        {
            "request": request,
            "active_tab": "subir_excel_1D_2D"
        }
    )



# @router.post("/upload")
# async def upload_dataset(file: UploadFile = File(...)):
#     # aquí luego conectas Excel → pandas → PostgreSQL
#     return {"status": "Dataset uploaded", "filename": file.filename}


@router.post("/upload_excel_1D_2D", response_class=HTMLResponse)
def upload_dataset(
    request: Request,
    file: UploadFile = File(...),
    voc_feature_set: str = Form(...),
    protein_feature_set: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        filename = f"{uuid.uuid4()}_{file.filename}"
        filepath = os.path.join(UPLOAD_DIR, filename)

        with open(filepath, "wb") as f:
            f.write(file.file.read())

        df = load_excel(filepath)
        df = normalize_columns(df)
        # result = ingest_dataset(df, db)

        result = ingest_dataset(
            df=df,
            db=db,
            voc_feature_set=voc_feature_set,
            protein_feature_set=protein_feature_set
        )

        return templates.TemplateResponse(
            "dataset.html",
            {
                "request": request,
                "success": True,
                "result": result,
                "active_tab": "subir_excel_1D_2D"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "dataset.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "subir_excel_1D_2D"
            }
        )





# @router.post("/upload_excel")
# def upload_excel_dataset(file: UploadFile = File(...)):
#     """
#     Próximo paso:
#     - leer Excel con pandas
#     - normalizar columnas
#     - insertar en PostgreSQL
#     """
#     file_path = f"{UPLOAD_DIR}/{file.filename}"
#
#     with open(file_path, "wb") as buffer:
#         shutil.copyfileobj(file.file, buffer)
#
#     df = load_excel(file_path)
#     db = SessionLocal()
#
#     inserted = 0
#     for _, row in df.iterrows():
#         protein = crud.get_or_create_protein(db, row["protein"])
#         voc = crud.get_or_create_voc(db, row["voc"])
#         crud.insert_pair(db, protein.id, voc.id, row["ki_log"])
#         inserted += 1
#
#     db.close()
#
#     return {
#         "status": "Excel procesado",
#         "rows_inserted": inserted
#     }

