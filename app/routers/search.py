from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates

# import shutil
import uuid
import os
import io
import pandas as pd
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
# from app.core.templates import templates
from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
from app.db.database import get_db
# from app.services.excel_loader import load_excel, normalize_columns
# from app.services.feature_pipeline import ingest_dataset
from app.core.ranking_cache import save_ranking, get_ranking, delete_ranking
from app.db.crud import proteins_ki_interactions, vocs_ki_interactions, search_items
from app.ml.py3Dmol.view import view_voc_mol2, view_pdb


router = APIRouter()
# templates = Jinja2Templates(directory="app/templates")

UPLOAD_DIR = "uploaded_excels"
os.makedirs(UPLOAD_DIR, exist_ok=True)



@router.get("/", response_class=HTMLResponse)
def dataset_page(request: Request):
    # db: Session = SessionLocal()
    
    # try:
        # vocs = db.query(VOC).order_by(VOC.name).all()
        # proteins = db.query(Protein).order_by(Protein.name).all()

    return templates.TemplateResponse(
        "search.html",
        {
            "request": request,
            # "vocs": vocs,
            # "proteins": proteins,
            # "active_tab": "searchs_vocs_proteins"
        }
    )

    # finally:
    #     db.close()



@router.get("/search_all")
def search(query: str, db: Session = Depends(get_db)):
    if len(query) < 2:
        return []

    return search_items(db, query)        
   
        



# @router.post("/search_data_obp", response_class=HTMLResponse)
# def search_data_obp(
#     request: Request,
#     protein_id: int = Form(...)
# ):
#     db: Session = SessionLocal()
#
#     try:
#         vocs = db.query(VOC).order_by(VOC.name).all()
#         proteins = db.query(Protein).order_by(Protein.name).all()
#
#         # result = None
#         error = None
#
#         # if protein_id:
#         result_obp, name_obp, sequence_obp, pdb_obp = proteins_ki_interactions(db, protein_id)
#         data_id = save_ranking(
#             df=result_obp,
#             title=f"data ki protein {name_obp}"
#         )
#
#         pdb_view = view_pdb(pdb_obp)
#
#         return templates.TemplateResponse(
#             "search.html",
#             {
#                 "request": request,
#                 "vocs": vocs,
#                 "proteins": proteins,
#                 "success": True,
#                 # "result_obp": result_obp,
#                 "name_obp": name_obp,
#                 "sequence_obp": sequence_obp,
#                 "pdb_view": pdb_view,
#                 "result_obp": result_obp.to_dict(orient="records"),
#                 # "result_voc": None,
#                 # "result_voc": result_voc.to_dict(orient="records"),
#                 "data_id": data_id,
#                 # "active_tab": "searchs_vocs_proteins"
#             }
#         )
#
#     except Exception as e:
#         return templates.TemplateResponse(
#             "search.html",
#             {
#                 "request": request,
#                 "vocs": vocs,
#                 "proteins": proteins,
#                 "error": str(e),
#                 # "active_tab": "searchs_vocs_proteins"
#             }
#         )
#
# @router.post("/search_data_voc", response_class=HTMLResponse)
# def search_data_voc(
#     request: Request,
#     voc_id: int = Form(...),
# ):
#     db: Session = SessionLocal()
#
#     try:
#         vocs = db.query(VOC).order_by(VOC.name).all()
#         proteins = db.query(Protein).order_by(Protein.name).all()
#
#         # result = None
#         error = None
#
#         result_voc, id_voc, name_voc, smile_voc, mol2_voc = vocs_ki_interactions(db, voc_id)
#         data_id = save_ranking(
#             df=result_voc,
#             title=f"data ki voc {id_voc}"
#         )
#
#         mol2_view = view_voc_mol2(mol2_voc)
#
#         return templates.TemplateResponse(
#             "search.html",
#             {
#                 "request": request,
#                 "vocs": vocs,
#                 "proteins": proteins,
#                 "success": True,
#                 "name_voc": name_voc,
#                 "smile_voc": smile_voc,
#                 "mol2_view": mol2_view,
#                 "result_obp": None,
#                 # "result_obp": result_obp.to_dict(orient="records"),
#                 "result_voc": result_voc.to_dict(orient="records"),
#                 "data_id": data_id,
#                 # "active_tab": "searchs_vocs_proteins"
#             }
#         )
#
#     except Exception as e:
#         return templates.TemplateResponse(
#             "search.html",
#             {
#                 "request": request,
#                 "vocs": vocs,
#                 "proteins": proteins,
#                 "error": str(e),
#                 # "active_tab": "searchs_vocs_proteins"
#             }
#         )
#
# @router.get("/search_data/export")
# def export_rankings(data_id: str):
#     cached = get_ranking(data_id)
#
#     if not cached:
#         return {"error": "No hay Data para exportar"}
#
#     df = cached["df"]
#     title = cached["title"]
#
#     output = io.BytesIO()
#     with pd.ExcelWriter(output, engine="openpyxl") as writer:
#         df.to_excel(writer, sheet_name="Dataset", index=False)
#
#     output.seek(0)
#
#     filename = f"{title.replace(' ', '_')}.xlsx"
#
#     delete_ranking(data_id)
#
#     return StreamingResponse(
#         output,
#         media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#         headers={
#             "Content-Disposition": f"attachment; filename={filename}"
#         }
#     )

