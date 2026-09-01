from fastapi import APIRouter, UploadFile, File, Form, Body, Request, Depends, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse, FileResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates

# import shutil
import uuid
import os
import io
import pandas as pd
from pathlib import Path
from typing import Optional
# from sqlalchemy.orm import Session
# from app.db.database import SessionLocal
# from app.db.database import get_db

# from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
# from app.services.excel_loader import load_excel, normalize_columns
# from app.services.feature_pipeline import ingest_dataset
from app.db.utils import load_excel, normalize_columns
from app.db.actions import ingest_dataset, ingest_interaction
from app.core.dependencies import require_role
# from app.core.ranking_cache import save_ranking, get_ranking, delete_ranking
# from app.db.crud import (
#     voc_alls,
#     voc_info_by_name, 
#     vocs_ki_interactions, 
#     obp_alls,
#     obp_info_by_name,
#     proteins_ki_interactions, 
# )
# from app.ml.py3Dmol.view import view_voc_mol2, view_pdb
from app.core.task_cache import (
    create_task_list,
    get_task,
    append_task_message,
    update_task,
    fail_task,
    # TASK_LOGS,
    TASK_CANCEL_FLAGS
)

# router = APIRouter()
router = APIRouter(dependencies=[Depends(require_role("user", "trainer", "admin"))])
# templates = Jinja2Templates(directory="app/templates")

UPLOAD_DIR = "uploaded_excels"
os.makedirs(UPLOAD_DIR, exist_ok=True)



@router.get("/", response_class=HTMLResponse)
def dataset_page(request: Request):
    # db: Session = SessionLocal()
    
    try:
        # vocs = db.query(VOC).order_by(VOC.name).all()
        # proteins = db.query(Protein).order_by(Protein.name).all()
        # vocs = voc_alls()
        # proteins = obp_alls()

        return templates.TemplateResponse(
            "contribute.html",
            {
                "request": request,
                # "vocs": vocs,
                # "proteins": proteins,
                "active_tab": "subir_excel"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "contribute.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "subir_excel"
            }
        )

    # finally:
    #     db.close()
    #


# @router.post("/upload")
# async def upload_dataset(file: UploadFile = File(...)):
#     # aquí luego conectas Excel → pandas → PostgreSQL
#     return {"status": "Dataset uploaded", "filename": file.filename}


@router.post("/upload_excel", response_class=HTMLResponse)
def upload_dataset(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    # voc_feature_set: str = Form(...),
    # protein_feature_set: str = Form(...),
    # db: Session = Depends(get_db)
):
    try:
        # vocs = db.query(VOC).order_by(VOC.name).all()
        # proteins = db.query(Protein).order_by(Protein.name).all()
        # vocs = voc_alls()
        # proteins = obp_alls()
        
        user = request.session.get("user")
        user_id = user["id"]
        task_id = create_task_list()
        
        filename = f"{uuid.uuid4()}_{file.filename}"
        filepath = os.path.join(UPLOAD_DIR, filename)

        with open(filepath, "wb") as f:
            f.write(file.file.read())

        df = load_excel(filepath, task_id)
        # df = normalize_columns(df, task_id)
        # result = ingest_dataset(df, db)

        # result = ingest_dataset(
        #     df=df,
        #     # db=db,
        #     voc_feature_set=voc_feature_set,
        #     protein_feature_set=protein_feature_set
        # )

        background_tasks.add_task(
            ingest_dataset,
            df,
            user_id,
            task_id,
            filepath
        )

        return templates.TemplateResponse(
            "contribute.html",
            {
                "request": request,
                "loading_excel": True,  # <--- FUERZA ESTO AQUÍ
                "loading": True,
                # "vocs": vocs,
                # "proteins": proteins,
                "task_id": task_id,
                # "result": result,
                "active_tab": "subir_excel"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "contribute.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "subir_excel"
            }
        )
    
    # finally:
    #     db.close()


@router.post("/insert_interaction", response_class=HTMLResponse)
def insert_interaction(
    request: Request,
    background_tasks: BackgroundTasks,
    compound_name: str = Form(...),
    protein_name: str = Form(...),
    specie_name: str = Form(...),
    smile: str = Form(...),
    sequence: str = Form(...),
    # npn: str = Form(None), 
    # kd: str = Form(None),
    ic50: str = Form(None),    
    affinity: float = Form(...),
):
    try:
        # # Función rápida para convertir a float o dejar en None
        def to_float(val):
            if val is None or str(val).strip() == "":
                return None
            try:
                return float(str(val).replace(',', '.'))
            except:
                return None
        #
        # # Ahora sí, tienes los valores listos para la DB o el modelo de ML
        # val_npn = to_float(npn)
        # val_kd = to_float(kd)
        val_ic50 = to_float(ic50)
        
        user = request.session.get("user")
        user_id = user["id"]
        task_id = create_task_list()
        
        # df = normalize_columns(df, task_id)
        # result = ingest_dataset(df, db)

        # result = ingest_dataset(
        #     df=df,
        #     # db=db,
        #     voc_feature_set=voc_feature_set,
        #     protein_feature_set=protein_feature_set
        # )

        background_tasks.add_task(
            ingest_interaction,
            compound_name,
            protein_name,
            smile,
            sequence,
            # val_npn,
            # val_kd,
            val_ic50,
            affinity,
            user_id,
            task_id,
        )

        return templates.TemplateResponse(
            "contribute.html",
            {
                "request": request,
                "loading_insert": True,  # <--- FUERZA ESTO AQUÍ
                # "loading_create": True,
                # "vocs": vocs,
                # "proteins": proteins,
                "task_id": task_id,
                # "result": result,
                "active_tab": "create_single_interaction"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "contribute.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "create_single_interaction"
            }
        )
    
    # finally:
    #     db.close()



@router.get("/download_template")
async def download_template():

    project_root = Path(__file__).resolve().parents[2]

    file_path = (
        project_root
        / "original_data"
        / "plantilla"
        / "data_contribution_template.xlsx"
    )

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Plantilla no encontrada"
        )

    return FileResponse(
        path=file_path,
        filename="data_contribution_template.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        
    )
