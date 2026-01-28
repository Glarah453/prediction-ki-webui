

from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, StreamingResponse
# from fastapi.responses import StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import pandas as pd
import io

from app.db.database import get_db
from app.db.database import SessionLocal
# from app.db.models import VOC, Protein
from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
from app.ml.prediction.predictor import KiPredictor
from app.ml.registry.model_registry import ModelRegistry
from app.core.ranking_cache import save_ranking, get_ranking, delete_ranking
# from app.core.ranking_cache import get_ranking, delete_ranking

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")



@router.get("/", response_class=HTMLResponse)
def predict_page(request: Request):
    db: Session = SessionLocal()
    try:
        vocs = db.query(VOC).order_by(VOC.name).all()
        proteins = db.query(Protein).order_by(Protein.name).all()

        registry = ModelRegistry()
        models = registry.list_models()

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "models": models,
                "result": None,
                "error": None,
                "active_tab": "single"
            }
        )
    finally:
        db.close()


@router.post("/", response_class=HTMLResponse)
def predict_submit(
    request: Request,
    voc_id: int = Form(...),
    protein_id: int = Form(...),
    model_name: str = Form(...)
):
    db: Session = SessionLocal()
    try:
        vocs = db.query(VOC).order_by(VOC.name).all()
        proteins = db.query(Protein).order_by(Protein.name).all()

        registry = ModelRegistry()
        models = registry.list_models()

        result = None
        error = None
        
        # print(model_bundle)

        try:
            # predictor = KiPredictor(db, model_name=model_name)
            
            # print(model_name)
            
            voc = db.query(VOC).filter(VOC.id == voc_id).first()
            protein = db.query(Protein).filter(Protein.id == protein_id).first()

            # print("DEBUG FORM:", voc_id, protein_id, model_name)
            
            if model_name.startswith("xgb"):
                predictor = KiPredictor(db, model_name=model_name)
                # print("dentro del if1 : ",model_name)
                # print(voc.name)
                # print(protein.name)
                # print("pasoo")
                prediction = predictor.predict(voc_id, protein_id)

            # else: 
            elif model_name.startswith("lgbm"):
                predictor = KiPredictor(db, model_name=model_name)
                # print("dentro del if2 : ",model_name)
                # print(voc.name)
                # print(protein.name)
                # print("pasoo")
                prediction = predictor.predict_smina(voc.name, protein.name)

            else:
                raise ValueError(f"Modelo no soportado: {model_name}")

            # 🔹 obtener nombres
            # voc = db.query(VOC).get(voc_id)
            # protein = db.query(Protein).get(protein_id)
            
            result = {
                "voc_name": voc.name if voc else f"VOC id={voc_id}",
                "protein_name": protein.name if protein else f"Protein id={protein_id}",
                "Affinity_log": prediction["Affinity_log"],
                "Ki_nM": prediction["Ki_nM"],
                "Ki_uM": prediction["Ki_uM"]
            }
                    
            # print("RESULT SENT TO TEMPLATE:", result)

        except Exception as e:
            import traceback
            traceback.print_exc()
            error = str(e)

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "models": models,
                "result": result,
                "error": error,
                "active_tab": "single"
            }
        )
    finally:
        db.close()



@router.post("/ranking_obp_x_vocs", response_class=HTMLResponse)
def predict_ranking_obp(
    request: Request,
    protein_id: int = Form(...),
    top_k: int = Form(20),
    model_name: str = Form(...)
):
    db = SessionLocal()
    vocs = db.query(VOC).order_by(VOC.name).all()
    proteins = db.query(Protein).order_by(Protein.name).all()

    registry = ModelRegistry()
    models = registry.list_models()

    try:
        protein = db.query(Protein).filter_by(id=protein_id).first()
        # predictor = KiPredictor(db)
        predictor = KiPredictor(db, model_name=model_name)

        protein_features = predictor._get_protein_features(protein.id)

        voc_rows = (
            db.query(VOC.id, VOC.name, VOCFeatures.features)
            .join(VOCFeatures)
            .filter(VOCFeatures.feature_set == predictor.voc_feature_set)
            .all()
        )

        rows = []

        for voc_id, voc_name, voc_feat in voc_rows:
            row = {}

            for k, v in voc_feat.items():
                # row[f"voc_{k}"] = v
                row[k] = v
            for k, v in protein_features.items():
                # row[f"prot_{k}"] = v
                row[k] = v

            row["voc_id"] = voc_id
            row["voc_name"] = voc_name
            rows.append(row)

        df = pd.DataFrame(rows).set_index(["voc_id", "voc_name"])
        df = df.reindex(columns=predictor.expected_features, fill_value=0)

        X_scaled = predictor.scaler.transform(df)
        y_pred = predictor.model.predict(X_scaled)

        df["Affinity_log"] = y_pred
        df["Ki_nM"] = 10 ** (-y_pred) * 1e9
        df["Ki_uM"] = 10 ** (-y_pred) * 1e6

        df = df.sort_values("Affinity_log", ascending=False)
        df_top = df.head(top_k).reset_index()

        export_df = df_top[["voc_name", "Affinity_log", "Ki_nM"]]

        ranking_id = save_ranking(
            df=export_df,
            title=f"ranking {model_name} protein {protein.name} best top {top_k}"
        )

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "models": models,
                "ranking_obp": df_top.to_dict(orient="records"),
                "ranking_protein_id": protein.id,
                "ranking_obp_top_k": top_k,
                "ranking_obp_model_name": model_name,
                "ranking_id": ranking_id,
                "active_tab": "ranking_obp_x_vocs"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "models": models,
                "error": str(e),
                "active_tab": "ranking_obp_x_vocs"
            }
        )

    finally:
        db.close()



@router.post("/ranking_voc_x_obps", response_class=HTMLResponse)
def predict_ranking_voc(
    request: Request,
    voc_id: int = Form(...),
    top_k: int = Form(20),
    model_name: str = Form(...)
):
    db = SessionLocal()

    vocs = db.query(VOC).order_by(VOC.name).all()
    proteins = db.query(Protein).order_by(Protein.name).all()

    registry = ModelRegistry()
    models = registry.list_models()

    try:
        voc = db.query(VOC).filter_by(id=voc_id).first()
        # predictor = KiPredictor(db)
        predictor = KiPredictor(db, model_name=model_name)

        vocs_features = predictor._get_voc_features(voc.id)

        protein_rows = (
            db.query(Protein.id, Protein.name, ProteinFeatures.features)
            .join(ProteinFeatures)
            .filter(ProteinFeatures.feature_set == predictor.protein_feature_set)
            .all()
        )

        rows = []

        for prot_id, prot_name, prot_feat in protein_rows:
            row = {}

            for k, v in prot_feat.items():
                # row[f"voc_{k}"] = v
                row[k] = v
            for k, v in vocs_features.items():
                # row[f"prot_{k}"] = v
                row[k] = v

            row["obp_id"] = prot_id
            row["obp_name"] = prot_name
            rows.append(row)

        df = pd.DataFrame(rows).set_index(["obp_id", "obp_name"])
        df = df.reindex(columns=predictor.expected_features, fill_value=0)

        X_scaled = predictor.scaler.transform(df)
        y_pred = predictor.model.predict(X_scaled)

        df["Affinity_log"] = y_pred
        df["Ki_nM"] = 10 ** (-y_pred) * 1e9
        df["Ki_uM"] = 10 ** (-y_pred) * 1e6

        df = df.sort_values("Affinity_log", ascending=False)
        df_top = df.head(top_k).reset_index()

        export_df = df_top[["obp_name", "Affinity_log", "Ki_nM"]]

        ranking_id = save_ranking(
            df=export_df,
            title=f"ranking {model_name} voc {voc.id} best top {top_k}"
        )

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "models": models,
                "ranking_voc": df_top.to_dict(orient="records"),
                "ranking_voc_id": voc.id,
                "ranking_voc_top_k": top_k,
                "ranking_voc_model_name": model_name,
                "ranking_id": ranking_id,
                "active_tab": "ranking_voc_x_obps"
            }
        )
    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "models": models,
                "error": str(e),
                "active_tab": "ranking_voc_x_obps"
            }
        )

    finally:
        db.close()

@router.get("/ranking/export")
def export_rankings(ranking_id: str):
    cached = get_ranking(ranking_id)

    if not cached:
        return {"error": "No hay ranking para exportar"}

    df = cached["df"]
    title = cached["title"]

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Ranking", index=False)

    output.seek(0)

    filename = f"{title.replace(' ', '_')}.xlsx"

    delete_ranking(ranking_id)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )



@router.post("/ranking_new_protein", response_class=HTMLResponse)
def ranking_new_protein(
    request: Request,
    protein_name: str = Form(...),
    sequence: str = Form(...),
    top_k: int = Form(20),
    # model_name: str = Form(...)
    db: Session = Depends(get_db)
):
    try:
        #predictor = model_registry.get(model_name)
        predictor = KiPredictor(db, model_name='xgb_v0')

        vocs = db.query(VOC).all()

        sequence = "".join(sequence.split())

        df_top = predictor.rank_new_protein(
            protein_name=protein_name,
            protein_sequence=sequence,
            vocs=vocs,
            top_k=top_k
        )

        # request.session["ranking_df_obp"] = df_top.to_dict("records")
        # request.session["ranking_title_obp"] = f"Ranking proteína nueva: {protein_name}"

        ranking_id = save_ranking(
            df=df_top,
            title=f"Ranking proteína nueva: {protein_name}"
        )


        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "protein_name": protein_name,
                "sequence": sequence,
                "top_k": top_k,
                "ranking_results_voc": df_top.to_dict("records"),
                "ranking_id": ranking_id,
                "active_tab": "ranking_new_protein"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "ranking_new_protein"
            }
        )
    
    finally:
        db.close()



@router.get("/ranking_new_protein/export")
def export_ranking_new_protein(ranking_id: str):
    cached = get_ranking(ranking_id)

    if not cached:
        return {"error": "No hay ranking para exportar"}

    df = cached["df"]
    title = cached["title"]

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Ranking", index=False)

    output.seek(0)

    filename = f"{title.replace(' ', '_')}.xlsx"

    # opcional: limpiar cache
    delete_ranking(ranking_id)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )

    
@router.post("/ranking_new_voc", response_class=HTMLResponse)
def ranking_new_voc(
    request: Request,
    voc_name: str = Form(...),
    smile: str = Form(...),
    top_k: int = Form(20),
    # model_name: str = Form(...)
    db: Session = Depends(get_db)
):
    try:
        #predictor = model_registry.get(model_name)
        predictor = KiPredictor(db, model_name='xgb_v0')

        # vocs = db.query(VOC).all()
        proteins = db.query(Protein).all()

        smile = "".join(smile.split())

        df_top = predictor.rank_new_voc(
            voc_name=voc_name,
            voc_smile=smile,
            proteins=proteins,
            top_k=top_k
        )
        # request.session["ranking_df_voc"] = df_top.to_dict("records")
        # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

        ranking_id = save_ranking(
            df=df_top,
            title=f"Ranking VOC nuevo: {voc_name}"
        )

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "voc_name": voc_name,
                "smiles": smile,
                "top_k": top_k,
                "ranking_results_obp": df_top.to_dict("records"),
                "ranking_id": ranking_id,
                "active_tab": "ranking_new_voc"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "ranking_new_voc"
            }
        )
    
    finally:
        db.close()



@router.get("/ranking_new_voc/export")
def export_ranking_new_voc(ranking_id: str):
    cached = get_ranking(ranking_id)

    if not cached:
        return {"error": "No hay ranking para exportar"}

    df = cached["df"]
    title = cached["title"]

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Ranking", index=False)

    output.seek(0)

    filename = f"{title.replace(' ', '_')}.xlsx"

    delete_ranking(ranking_id)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )



# @router.post("/rank/voc-by-protein")
# def rank_vocs_for_protein(
#     protein_id: int = Form(...),
#     model_name: str = Form(...),
#     top_k: int = Form(20),
#     db: Session = Depends(SessionLocal)
# ):
#     predictor = KiPredictor(db)
#
#     vocs = db.query(VOC).all()
#     results = []
#
#     for voc in vocs:
#         try:
#             pred = predictor.predict(voc.id, protein_id)
#             results.append({
#                 "voc_id": voc.id,
#                 "voc_name": voc.name,
#                 "affinity_log": pred["affinity_log"],
#                 "ki_nM": pred["ki_nM"]
#             })
#         except Exception:
#             continue
#
#     df = pd.DataFrame(results)
#     df = df.sort_values("affinity_log", ascending=False).head(top_k)
#
#     return df.to_dict(orient="records")
