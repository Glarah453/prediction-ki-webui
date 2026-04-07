from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse, FileResponse

from fastapi.templating import Jinja2Templates
from app.core.templates import templates

import uuid
import os
import io
import pandas as pd
# from sqlalchemy.orm import Session

# from app.core.templates import templates
# from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
# from app.db.database import get_db
# from app.services.excel_loader import load_excel, normalize_columns
# from app.services.feature_pipeline import ingest_dataset
from app.db.utils import load_excel, normalize_columns
from app.db.actions import ingest_dataset
from app.core.ranking_cache import save_ranking, get_ranking, delete_ranking, cleanup_expired_rankings
from app.db.crud import (
    voc_alls,
    voc_info_by_id,
    voc_info_by_name, 
    vocs_ki_interactions, 
    obp_alls,
    obp_info_by_id,
    obp_info_by_name,
    proteins_ki_interactions,
    get_training_interaction_data,
    # update_protein_data,
    update_training_interaction_data,
)
from app.ml.py3Dmol.view import view_voc_mol2, view_pdb
import urllib.parse
from pathlib import Path
from typing import Optional


router = APIRouter()
# templates = Jinja2Templates(directory="app/templates")


@router.get("/protein/{id_obp}", response_class=HTMLResponse)
def get_data_protein(request: Request, id_obp: str):

    # db: Session = SessionLocal()
    try:
        # protein = db.query(Protein).order_by(Protein.name).all()
        # real_name = name_obp.replace("_", " ")

        # print(real_name)

        # protein = db.query(Protein).filter(Protein.name == real_name).first()

        # print(protein.name, protein.id)

        # result_obp, name_obp, sequence_obp, pdb_obp = proteins_ki_interactions(db, id_obp)
        result_obp, name_obp, sequence_obp, pdb_obp, pdbqt_obp = proteins_ki_interactions(id_obp)
        
        cleanup_expired_rankings()
        data_id = save_ranking(
            df=result_obp,
            title=f"data ki protein {name_obp}"
        )

        estruct_2d_len = len(sequence_obp)

        # pdb_view = view_pdb(pdb_obp)
        pdb_view = view_pdb(pdb_obp, style_name="stick")

        return templates.TemplateResponse(
            "data.html",
            {
                "request": request,
                "success": True,
                # "result_obp": result_obp,
                "id_obp": id_obp,
                "name_obp": name_obp,
                "sequence_obp_len": estruct_2d_len,
                "sequence_obp": sequence_obp,
                "pdb_view": pdb_view,
                "pdb_path_obp": pdb_obp,
                "pdbqt_path_obp": pdbqt_obp,
                "result_obp": result_obp.to_dict(orient="records"),
                # "result_voc": None,
                # "result_voc": result_voc.to_dict(orient="records"),
                "data_id": data_id,
                # "active_tab": "searchs_vocs_proteins"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "data.html",
            {
                "request": request,
                "error": str(e),
                # "active_tab": "searchs_vocs_proteins"
            }
        )

    # finally:
    #     db.close()


@router.get("/compound/{id_voc}", response_class=HTMLResponse)
def get_data_protein(request: Request, id_voc: str):

    # db: Session = SessionLocal()
    try:
        # protein = db.query(Protein).order_by(Protein.name).all()
        # real_name = name_voc.replace("_", " ")

        # voc = db.query(VOC).filter(VOC.name == real_name).first()

        # result_voc, name_voc, smile_voc, mol2_voc = vocs_ki_interactions(db, id_voc)
        result_voc, name_voc, smile_voc, pdb_voc, mol2_voc, pdbqt_voc = vocs_ki_interactions(id_voc)

        cleanup_expired_rankings()
        data_id = save_ranking(
            df=result_voc,
            title=f"data ki voc {name_voc}"
        )

        estruct_2d_len = len(smile_voc)

        mol2_view = view_voc_mol2(mol2_voc, style_name="stick")

        return templates.TemplateResponse(
            "data.html",
            {
                "request": request,
                "success": True,
                "id_voc": id_voc,
                "name_voc": name_voc,
                "smile_voc_len": estruct_2d_len,
                "smile_voc": smile_voc,
                "mol2_view": mol2_view,
                "pdb_path_voc": pdb_voc,
                "mol2_path": mol2_voc,
                "pdbqt_path_voc": pdbqt_voc,
                "result_voc": result_voc.to_dict(orient="records"),
                "data_id": data_id,
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "data.html",
            {
                "request": request,
                "error": str(e),
            }
        )

    # finally:
    #     db.close()


@router.get("/interactions/{id_pair}/edit", response_class=HTMLResponse)
def edit_interactions_page(
    request: Request,
    id_pair: str,
    type_data: str,
    id_data: str,
):
    user = request.session.get("user")
    # if user and user["role"] == "admin":
    if user:
        training_data = get_training_interaction_data(id_pair)
        # print(training_data.id)
        # print(training_data[1])
        # print(training_data[2])
        
        return templates.TemplateResponse("data/interaction_edit.html", {
            "request": request,
            "id_pair": id_pair,
            "type_data": type_data,
            "id_data": id_data,
            "training_data": training_data,
            # "npn_concentration": training_data.npn_concentration,
            # "ic50": training_data.ic50,
            "affinity_ki": training_data.affinity
        })
    else:
        return RedirectResponse(url=f"/data/{type_data}/{id_data}", status_code=303)




@router.post("/interactions/{id_pair}/edit")
def edit_update_interactions_page(
    request: Request,
    id_pair: str,
    type_data: str = Form(...),
    id_data: int = Form(...),
    # npn_concentration: float = Form(...),
    ic50: Optional[float] = Form(None),
    affinity: Optional[float] = Form(None), # <--- Campo opcional
):
    user = request.session.get("user")
    # if not user and not user["role"] == "admin":
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    try:
        training_data = get_training_interaction_data(id_pair)
        user_id = user["id"]
        # Pasamos el rol y la afinidad a la función de la DB
        training_data_result = update_training_interaction_data(
            user_id, id_pair, ic50, affinity, user.get("role")
            # user_id, id_pair, npn_concentration, ic50, affinity, user.get("role")
        )

        return RedirectResponse(url=f"/data/{type_data}/{id_data}", status_code=303)

    except Exception as e:
        return templates.TemplateResponse(
            "data/interaction_edit.html",
            {
                "request": request,
                "error": str(e),
                "training_data": training_data,
                # "npn_concentration": npn_concentration,
                "ic50": ic50,
                "affinity_ki": affinity # Mantener el valor en caso de error
            }
        )


@router.get("/pdb-view", response_class=HTMLResponse)
async def pdb_view_api(style: str = "stick", path: str = ""):
    html = view_pdb(path, style_name=style)
    return HTMLResponse(content=html)

@router.get("/mol2-view", response_class=HTMLResponse)
async def mol2_view_api(style: str = "stick", path: str = ""):
    html = view_voc_mol2(path, style_name=style)
    return HTMLResponse(content=html)


@router.get("/download-file")
async def download_file(path: str):
    BASE_DIR = Path.cwd()
    parts = Path(path).parts

    if "files_3D" in parts:
        idx = parts.index("files_3D")
        relative_path = Path(*parts[idx:])
    else:
        relative_path = Path(path).name

    full_path = BASE_DIR / relative_path

    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Archivo no encontrado")

    # Determinar el media_type según extensión
    suffix = full_path.suffix.lower()
    media_types = {
        ".pdb":  "chemical/x-pdb",
        ".mol2": "chemical/x-mol2",
        ".pdbqt": "chemical/x-pdbqt",
    }
    media_type = media_types.get(suffix, "application/octet-stream")

    return FileResponse(
        path=full_path,
        filename=full_path.name,   # nombre que tendrá al descargarse
        media_type=media_type
    )


# @router.get("/protein/{id_obp}/edit", response_class=HTMLResponse)
# def edit_interactions_page(
#     request: Request,
#     id_obp: str,
# ):
#     user = request.session.get("user")
#     if user:
#         protein_data = obp_info_by_id(id_obp)
#
#         return templates.TemplateResponse("data/protein_edit.html", {
#             "request": request,
#             "id_obp": id_obp,
#             "protein_data": protein_data,
#         })
#     else:
#         return RedirectResponse(url=f"/data/protein/{id_obp}", status_code=303)
#
#
# @router.post("/protein/{id_obp}/edit")
# def edit_update_interactions_page(
#     request: Request,
#     id_obp: str,
#     kd: float = Form(...),
# ):
#     user = request.session.get("user")
#     if user:
#         try:
#             user_id = user["id"]
#
#             # ✅ Verificar usuario
#             protein_data = update_protein_data(user_id, id_obp, kd)
#
#             return RedirectResponse(url=f"/data/protein/{id_obp}", status_code=303)
#
#         except Exception as e:
#             return templates.TemplateResponse(
#                 "data/interaction_edit.html",
#                 {
#                     "request": request,
#                     "error": str(e),
#                     "kd": kd,
#                     # "ic50": ic50,
#                 }
#             )
#     else:
#         return RedirectResponse(url=f"/data/protein/{id_obp}", status_code=303)


@router.get("/export")
def export_rankings(data_id: str):
    cached = get_ranking(data_id)

    if not cached:
        return {"error": "No hay Data para exportar"}

    df = cached["df"]
    title = cached["title"]

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Dataset", index=False)

    output.seek(0)

    filename = f"{title.replace(' ', '_')}.xlsx"

    # delete_ranking(data_id)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


