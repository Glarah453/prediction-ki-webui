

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

        try:
            
            predictor = KiPredictor(db, model_name=model_name)
            prediction = predictor.predict(voc_id, protein_id)

            # 🔹 obtener nombres
            # voc = db.query(VOC).get(voc_id)
            # protein = db.query(Protein).get(protein_id)
            voc = db.query(VOC).filter(VOC.id == voc_id).first()
            protein = db.query(Protein).filter(Protein.id == protein_id).first()

            result = {
                "voc_name": voc.name if voc else f"VOC id={voc_id}",
                "protein_name": protein.name if protein else f"Protein id={protein_id}",
                "affinity_log": prediction["affinity_log"],
                "ki_nM": prediction["ki_nM"]
            }
                    
            print("RESULT SENT TO TEMPLATE:", result)

        except Exception as e:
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

        df["affinity_log"] = y_pred
        df["ki_nM"] = 10 ** (-y_pred) * 1e9

        df = df.sort_values("affinity_log", ascending=False)
        df_top = df.head(top_k).reset_index()

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "ranking_obp": df_top.to_dict(orient="records"),
                "ranking_protein_id": protein.id,
                "ranking_obp_top_k": top_k,
                "ranking_obp_model_name": model_name,
                "active_tab": "ranking_obp_x_vocs"
            }
        )

    finally:
        db.close()


@router.get("/ranking_obp/export")
def export_ranking_obp_excel(
    protein_id: int,
    top_k: int,
    model_name: str
):

    db = SessionLocal()

    try:
        # predictor = KiPredictor(db)
        predictor = KiPredictor(db, model_name=model_name)
        protein = db.query(Protein).filter_by(id=protein_id).first()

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
            # row["voc_name"] = voc_name
            row["VOC"] = voc_name
            rows.append(row)

        # df = pd.DataFrame(rows).set_index(["voc_id", "voc_name"])
        df = pd.DataFrame(rows)

        meta_cols = ["VOC", "voc_id"]
        # X = df.drop(columns=meta_cols)
        X = df.reindex(columns=predictor.expected_features, fill_value=0)

        # df = df.reindex(columns=predictor.expected_features, fill_value=0)

        # X_scaled = predictor.scaler.transform(df)
        X_scaled = predictor.scaler.transform(X)
        y_pred = predictor.model.predict(X_scaled)

        df["Affinity_log"] = y_pred
        df["Ki_nM"] = 10 ** (-y_pred) * 1e9

     
        df = df.sort_values("Affinity_log", ascending=False)
        df_top = df.head(top_k)
        # export_df = df[["VOC", "Affinity_log", "Ki_nM"]]
        export_df = df_top[["VOC", "Affinity_log", "Ki_nM"]]

        # print(export_df)

        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            # df[["Affinity_log", "Ki_nM"]].to_excel(
            export_df.to_excel(
                writer,
                sheet_name="Ranking",
                index=False
            )

        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename=ranking_{model_name}_protein_{protein.name}_best_top_{top_k}.xlsx"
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

        df["affinity_log"] = y_pred
        df["ki_nM"] = 10 ** (-y_pred) * 1e9

        df = df.sort_values("affinity_log", ascending=False)
        df_top = df.head(top_k).reset_index()

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "ranking_voc": df_top.to_dict(orient="records"),
                "ranking_voc_id": voc.id,
                "ranking_voc_top_k": top_k,
                "ranking_voc_model_name": model_name,
                "active_tab": "ranking_voc_x_obps"
            }
        )

    finally:
        db.close()


@router.get("/ranking_voc/export")
def export_ranking_voc_excel(
    voc_id: int,
    top_k: int,
    model_name: str
):

    db = SessionLocal()

    try:
        predictor = KiPredictor(db, model_name=model_name)
        voc = db.query(VOC).filter_by(id=voc_id).first()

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
            row["Proteina"] = prot_name
            rows.append(row)

        df = pd.DataFrame(rows)

        meta_cols = ["Proteina", "obp_id"]
        # X = df.drop(columns=meta_cols)
        X = df.reindex(columns=predictor.expected_features, fill_value=0)

        X_scaled = predictor.scaler.transform(X)
        y_pred = predictor.model.predict(X_scaled)

        df["Affinity_log"] = y_pred
        df["Ki_nM"] = 10 ** (-y_pred) * 1e9

     
        df = df.sort_values("Affinity_log", ascending=False)
        df_top = df.head(top_k)
        # export_df = df[["VOC", "Affinity_log", "Ki_nM"]]
        export_df = df_top[["Proteina", "Affinity_log", "Ki_nM"]]

        # print(export_df)

        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            # df[["Affinity_log", "Ki_nM"]].to_excel(
            export_df.to_excel(
                writer,
                sheet_name="Ranking",
                index=False
            )

        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename=ranking_{model_name}_voc_{voc.id}_best_top_{top_k}.xlsx"
            }
        )


    finally:
        db.close()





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
        predictor = KiPredictor(db)

        vocs = db.query(VOC).all()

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

# @router.get("/ranking_new_protein/export")
# def export_ranking_new_protein(request: Request):
#     if "ranking_df_obp" not in request.session:
#         return {"error": "No hay ranking para exportar"}
#
#     df = pd.DataFrame(request.session["ranking_df_obp"])
#     title = request.session.get("ranking_title_obp", "ranking_proteina_nueva")
#
#     output = io.BytesIO()
#     with pd.ExcelWriter(output, engine="openpyxl") as writer:
#         df.to_excel(
#             writer,
#             sheet_name="Ranking",
#             index=False
#         )
#
#     output.seek(0)
#
#     filename = f"{title.replace(' ', '_')}.xlsx"
#
#     return StreamingResponse(
#         output,
#         media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#         headers={
#             "Content-Disposition": f"attachment; filename={filename}"
#         }
#     )
# @router.get("/ranking_new_protein/export")
# def export_ranking_new_protein(
#     request: Request,
#     protein_name: str,
#     sequence: str,
#     top_k: int,
# ):
#
#     db = SessionLocal()
#     # if "ranking_df" not in request.session:
#     #     return {"error": "No hay ranking para exportar"}
#     #
#     # df = pd.DataFrame(request.session["ranking_df"])
#
#     try:
#         #predictor = model_registry.get(model_name)
#         predictor = KiPredictor(db)
#
#         vocs = db.query(VOC).all()
#
#         df_top = predictor.rank_new_protein(
#             protein_name=protein_name,
#             protein_sequence=sequence,
#             vocs=vocs,
#             top_k=top_k
#         )
#
#         # return templates.TemplateResponse(
#         #     "predict.html",
#         #     {
#         #         "request": request,
#         #         # "Protein": protein_name,
#         #         "protein_name":protein_name,
#         #         "sequence": sequence,
#         #         "ranking_results_voc": df_top.to_dict("records"),
#         #         "active_tab": "ranking_new_protein"
#         #     }
#         # )
#         # title = request.session.get("ranking_title", "ranking_proteina_nueva")
#
#         output = io.BytesIO()
#         with pd.ExcelWriter(output, engine="openpyxl") as writer:
#             df_top.to_excel(
#                 writer,
#                 sheet_name="Ranking",
#                 index=False
#             )
#
#         output.seek(0)
#
#         filename = f"ranking_new_protein_{protein_name}_best_top_{top_k}.xlsx"
#
#         return StreamingResponse(
#             output,
#             media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#             headers={
#                 "Content-Disposition": f"attachment; filename={filename}"
#             }
#         )
#
#
#     except Exception as e:
#         return templates.TemplateResponse(
#             "predict.html",
#             {
#                 "request": request,
#                 "error": str(e),
#                 "active_tab": "ranking_new_protein"
#             }
#         )
#
#     finally:
#         db.close()

    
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
        predictor = KiPredictor(db)

        # vocs = db.query(VOC).all()
        proteins = db.query(Protein).all()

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
