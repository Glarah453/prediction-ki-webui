

from fastapi import APIRouter, Request, Depends, Form, Response
from fastapi.responses import HTMLResponse, StreamingResponse
# from fastapi.responses import StreamingResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates
# from sqlalchemy.orm import Session
import numpy as np
import pandas as pd
import json
from datetime import datetime, timedelta
import io
import traceback

# from app.db.database import get_db
# from app.db.database import SessionLocal
# from app.db.models import VOC, Protein
from app.db.crud import (
    count_total_vocs,
    count_total_obps,
    protein_exists,
    voc_exists,
    voc_alls,
    voc_info_by_id,
    voc_info_by_name, 
    vocs_ki_interactions, 
    obp_alls,
    obp_info_by_id,
    obp_info_by_name,
    proteins_ki_interactions, 
    get_voc_features,
    get_mordred_features,
    get_protein_features,
    get_smina_features,
    get_all_voc_features,
    get_all_protein_features,
    get_all_voc_mordred_features,
)
# from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
from app.ml.prediction.predictor import KiPredictor
from app.ml.registry.model_registry import ModelRegistry
from app.core.ranking_cache import save_ranking, get_ranking, delete_ranking
# from app.core.ranking_cache import get_ranking, delete_ranking

router = APIRouter()
# templates = Jinja2Templates(directory="app/templates")



@router.get("/", response_class=HTMLResponse)
def predict_page(request: Request):
    # db: Session = SessionLocal()
    try:
        # vocs = db.query(VOC).order_by(VOC.name).all()
        # proteins = db.query(Protein).order_by(Protein.name).all()

        vocs = voc_alls()
        proteins = obp_alls()
        count_vocs = count_total_vocs()
        count_obps = count_total_obps()

        # print(count_obps)

        registry = ModelRegistry()
        models = registry.list_all_models()

        last_prediction = None

        if "last_prediction" in request.cookies:
            try:
                last_prediction = json.loads(request.cookies["last_prediction"])
            except Exception:
                last_prediction = None

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "result": last_prediction,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "result": None,
                "error": None,
                "active_tab": "single"
            }
        )
    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "single"
            }
        )

    # finally:
        # db.close()


@router.post("/", response_class=HTMLResponse)
def predict_submit(
    request: Request,
    voc_id: int = Form(...),
    protein_id: int = Form(...),
    kd: float = Form(...),
    npn: float = Form(...),
    model_name: str = Form(...)
):
    # db: Session = SessionLocal()
    try:
        # vocs = db.query(VOC).order_by(VOC.name).all()
        # proteins = db.query(Protein).order_by(Protein.name).all()

        vocs = voc_alls()
        proteins = obp_alls()
        count_vocs = count_total_vocs()
        count_obps = count_total_obps()

        registry = ModelRegistry()
        models = registry.list_all_models()

        result = None
        error = None
        
        # print(model_bundle)

        try:
            # predictor = KiPredictor(db, model_name=model_name)
            
            # print(model_name)
            
            # voc = db.query(VOC).filter(VOC.id == voc_id).first()
            # protein = db.query(Protein).filter(Protein.id == protein_id).first()

            voc = voc_info_by_id(voc_id)
            protein = obp_info_by_id(protein_id)
            # print("DEBUG FORM:", voc_id, protein_id, model_name)
            
            if model_name.startswith("xgb"):
                # predictor = KiPredictor(db, model_name=model_name)

                model_bundle = request.app.state.model_manager.get_model(model_name)

                # predictor = KiPredictor(model_name=model_name)
                predictor = KiPredictor(model_bundle)
                # print("dentro del if1 : ",model_name)
                # print(voc.name)
                # print(protein.name)
                # print("pasoo")
                prediction = predictor.predict(voc_id, protein_id, kd, npn)

            # else: 
            elif model_name.startswith("lgbm"):
                # predictor = KiPredictor(db, model_name=model_name)
                model_bundle = request.app.state.model_manager.get_model(model_name)
                # predictor = KiPredictor(model_name=model_name)
                predictor = KiPredictor(model_bundle)
                # print("dentro del if2 : ",model_name)
                # print(voc.name)
                # print(protein.name)
                # print("pasoo")
                # prediction = predictor.predict_smina(voc.name, protein.name)
                prediction = predictor.predict_smina(voc_id, protein_id, kd, npn)

            else:
                raise ValueError(f"Modelo no soportado: {model_name}")

            # 🔹 obtener nombres
            # voc = db.query(VOC).get(voc_id)
            # protein = db.query(Protein).get(protein_id)
            
            result = {
                "voc_id": voc_id,
                "voc_name": voc.name if voc else f"VOC id={voc_id}",
                "protein_id": protein_id,
                "protein_name": protein.name if protein else f"Protein id={protein_id}",
                "Affinity_log": prediction["Affinity_log"],
                "Ki_nM": prediction["Ki_nM"],
                "ic50_uM": prediction["ic50_uM"],
                "Ki_uM": prediction["Ki_uM"]
            }
                    
            # print("RESULT SENT TO TEMPLATE:", result)

        except Exception as e:
            # traceback.print_exc()
            error = str(e)

        # return templates.TemplateResponse(
        #     "predict.html",
        #     {
        #         "request": request,
        #         "vocs": vocs,
        #         "proteins": proteins,
        #         "models": models,
        #         "result": result,
        #         "error": error,
        #         "active_tab": "single"
        #     }
        # )

        response = templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "result": result,
                "error": error,
                "active_tab": "single"
            }
        )

        if result:
            response.set_cookie(
                key="last_prediction",
                value=json.dumps(result),
                max_age=7 * 24 * 60 * 60,  # 1 semana
                httponly=True,
                samesite="lax"
            )

        return response

    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "error": str(e),
                "active_tab": "single"
            }
        )

    # finally:
    #     db.close()



@router.post("/ranking_obp_x_vocs", response_class=HTMLResponse)
def predict_ranking_obp(
    request: Request,
    protein_id: int = Form(...),
    kd: float = Form(...),
    npn: float = Form(...),
    top_k: int = Form(...),
    model_name: str = Form(...)
):
    # db = SessionLocal()

    # vocs = db.query(VOC).order_by(VOC.name).all()
    # proteins = db.query(Protein).order_by(Protein.name).all()

    vocs = voc_alls()
    proteins = obp_alls()
    count_vocs = count_total_vocs()
    count_obps = count_total_obps()

    registry = ModelRegistry()
    models = registry.list_all_models()

    try:
        # protein = db.query(Protein).filter_by(id=protein_id).first()

        protein = obp_info_by_id(protein_id)
        
        # predictor = KiPredictor(db)
        # predictor = KiPredictor(db, model_name=model_name)
        model_bundle = request.app.state.model_manager.get_model(model_name)
        # predictor = KiPredictor(model_name=model_name)
        predictor = KiPredictor(model_bundle)

        # protein_features = predictor._get_protein_features(protein.id)
        protein_features = get_protein_features(protein.id)

        voc_rows = get_all_voc_features(predictor.voc_feature_set)
        # voc_rows_mordred = get_all_voc_mordred_features(predictor.voc_feature_mordred_set)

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
        # df["Ki_nM"] = 10 ** (-y_pred) * 1e9
        df["Ki_uM"] = 10 ** (-y_pred) * 1e6

        # reemplazar None por 0
        kd = kd or 0
        npn = npn or 0

        # evitar división por 0
        if kd == 0:
            df["ic50_uM"] = df["Ki_uM"]
        else:
            df["ic50_uM"] = df["Ki_uM"] * (1 + (npn / kd))

        df = df.sort_values("Affinity_log", ascending=False)
        df_top = df.head(top_k).reset_index()

        export_df = df_top[["voc_id", "voc_name", "Affinity_log", "Ki_uM", "ic50_uM"]]

        ranking_id = save_ranking(
            df=export_df,
            title=f"ranking {model_name} protein {protein.name} best top {top_k}",
            meta={
                "type": "ranking_obp_x_vocs",
                "model": model_name,
                "protein_id": protein.id,
                "top_k": top_k
            }
        )

        # return templates.TemplateResponse(
        #     "predict.html",
        #     {
        #         "request": request,
        #         "vocs": vocs,
        #         "proteins": proteins,
        #         "models": models,
        #         "ranking_obp": df_top.to_dict(orient="records"),
        #         "ranking_protein_id": protein.id,
        #         "ranking_obp_top_k": top_k,
        #         "ranking_obp_model_name": model_name,
        #         "ranking_id": ranking_id,
        #         "active_tab": "ranking_obp_x_vocs"
        #     }
        # )
        #
        response = templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "ranking_obp": df_top.to_dict(orient="records"),
                "ranking_protein_id": protein.id,
                "ranking_protein_name": protein.name,
                "ranking_obp_top_k": top_k,
                "ranking_obp_model_name": model_name,
                "ranking_id": ranking_id,
                "active_tab": "ranking_obp_x_vocs"
            }
        )

        response.set_cookie(
            key="last_ranking_id",
            value=ranking_id,
            max_age=7 * 24 * 60 * 60,
            httponly=True,
            samesite="lax"
        )

        return response

    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "error": str(e),
                "active_tab": "ranking_obp_x_vocs"
            }
        )

    # finally:
    #     db.close()



@router.post("/ranking_voc_x_obps", response_class=HTMLResponse)
def predict_ranking_voc(
    request: Request,
    voc_id: int = Form(...),
    npn: float = Form(...),
    top_k: int = Form(...),
    model_name: str = Form(...)
):
    # db = SessionLocal()

    # vocs = db.query(VOC).order_by(VOC.name).all()
    # proteins = db.query(Protein).order_by(Protein.name).all()

    vocs = voc_alls()
    proteins = obp_alls()
    count_vocs = count_total_vocs()
    count_obps = count_total_obps()

    registry = ModelRegistry()
    models = registry.list_all_models()

    try:
        # voc = db.query(VOC).filter_by(id=voc_id).first()

        voc = voc_info_by_id(voc_id)

        # predictor = KiPredictor(db)
        # predictor = KiPredictor(db, model_name=model_name)
        model_bundle = request.app.state.model_manager.get_model(model_name)
        # predictor = KiPredictor(model_name=model_name)
        predictor = KiPredictor(model_bundle)

        # vocs_features = predictor._get_voc_features(voc.id)
        vocs_features = get_voc_features(voc.id)
        # vocs_features_mordred = get_mordred_features(voc.id)


        protein_rows = get_all_protein_features(predictor.protein_feature_set)

        rows = []

        for prot_id, prot_name, prot_kd, prot_feat in protein_rows:
            row = {}

            for k, v in prot_feat.items():
                # row[f"voc_{k}"] = v
                row[k] = v
            for k, v in vocs_features.items():
                # row[f"prot_{k}"] = v
                row[k] = v

            row["obp_id"] = prot_id
            row["obp_name"] = prot_name
            row["obp_kd"] = prot_kd
            rows.append(row)

        df = pd.DataFrame(rows).set_index(["obp_id", "obp_name", "obp_kd"])
        df = df.reindex(columns=predictor.expected_features, fill_value=0)

        X_scaled = predictor.scaler.transform(df)
        y_pred = predictor.model.predict(X_scaled)

        df["Affinity_log"] = y_pred
        # df["Ki_nM"] = 10 ** (-y_pred) * 1e9
        df["Ki_uM"] = 10 ** (-y_pred) * 1e6

        
        # calcular IC50
        npn = npn or 0
        kds = pd.Series(df.index.get_level_values("obp_kd")).fillna(0).to_numpy()

        if npn == 0:
            df["ic50_uM"] = df["Ki_uM"]
        else:
            # df["ic50_uM"] = df["Ki_uM"] * (1 + (npn / df.index.get_level_values("obp_kd")))
            df["ic50_uM"] = df["Ki_uM"] * (
                1 + np.divide(npn, kds, out=np.zeros_like(kds, dtype=float), where=kds!=0)
            )


        df = df.sort_values("Affinity_log", ascending=False)
        df_top = df.head(top_k).reset_index()

        export_df = df_top[["obp_id", "obp_name", "Affinity_log", "Ki_uM", "ic50_uM"]]

        ranking_id = save_ranking(
            df=export_df,
            title=f"ranking {model_name} voc {voc.id} best top {top_k}",
            meta={
                "type": "ranking_voc_x_obps",
                "model": model_name,
                "protein_id": voc.id,
                "top_k": top_k
            }

        )
        
        # response.set_cookie(
        #     key="last_ranking_id",
        #     value=ranking_id,
        #     max_age=7 * 24 * 60 * 60,
        #     httponly=True,
        #     samesite="lax"
        # )

        # return templates.TemplateResponse(
        #     "predict.html",
        #     {
        #         "request": request,
        #         "vocs": vocs,
        #         "proteins": proteins,
        #         "models": models,
        #         "ranking_voc": df_top.to_dict(orient="records"),
        #         "ranking_voc_id": voc.id,
        #         "ranking_voc_top_k": top_k,
        #         "ranking_voc_model_name": model_name,
        #         "ranking_id": ranking_id,
        #         "active_tab": "ranking_voc_x_obps"
        #     }
        # )

        response = templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "ranking_voc": df_top.to_dict(orient="records"),
                "ranking_voc_id": voc.id,
                "ranking_voc_name": voc.name,
                "ranking_voc_top_k": top_k,
                "ranking_voc_model_name": model_name,
                "ranking_id": ranking_id,
                "active_tab": "ranking_voc_x_obps"
            }
        )

        response.set_cookie(
            key="last_ranking_id",
            value=ranking_id,
            max_age=7 * 24 * 60 * 60,
            httponly=True,
            samesite="lax"
        )

        return response

    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "error": str(e),
                "active_tab": "ranking_voc_x_obps"
            }
        )

    # finally:
    #     db.close()

@router.get("/export")
def export_results_in_excel(ranking_id: str):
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
    kd: float = Form(...),
    npn: float = Form(...),
    top_k: int = Form(...),
    model_name: str = Form(...)
    # db: Session = Depends(get_db)
):
    try:
        vocs = voc_alls()
        proteins = obp_alls()
        count_vocs = count_total_vocs()
        count_obps = count_total_obps()

        registry = ModelRegistry()
        models = registry.list_all_models()
        print(models)
        model_xgb = registry.list_by_framework("xgb")
        print(model_xgb)

        # sequence = "".join(sequence.split())
        sequence = "".join(str(sequence or "").split()).upper()
        
        #predictor = model_registry.get(model_name)
        # predictor = KiPredictor(db, model_name='xgb_v0')
        
        if model_name.startswith("xgb"):
            model_bundle = request.app.state.model_manager.get_model(model_name)
            # predictor = KiPredictor(model_name='xgb_v0')
            predictor = KiPredictor(model_bundle)

            df_top = predictor.rank_new_protein(
                protein_name=protein_name,
                protein_sequence=sequence,
                vocs=vocs,
                kd=kd,
                npn=npn,
                top_k=top_k
            )
            # request.session["ranking_df_voc"] = df_top.to_dict("records")
            # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

            ranking_id = save_ranking(
                df=df_top,
                title=f"Ranking proteína nueva {protein_name} best top {top_k}"
            )

        elif model_name.startswith("lgbm"):
            model_bundle = request.app.state.model_manager.get_model('xgb_v0')
            # predictor = KiPredictor(model_name='xgb_v0')
            predictor = KiPredictor(model_bundle)

            df_top = predictor.rank_new_protein(
                protein_name=protein_name,
                protein_sequence=sequence,
                vocs=vocs,
                kd=kd,
                npn=npn,
                top_k=top_k
            )
            # request.session["ranking_df_voc"] = df_top.to_dict("records")
            # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

            ranking_id = save_ranking(
                df=df_top,
                title=f"Ranking proteína nueva {protein_name} best top {top_k}"
            )

        else:
            raise ValueError(f"Modelo no soportado: {model_name}")


        # return templates.TemplateResponse(
        #     "predict.html",
        #     {
        #         "request": request,
        #         "protein_name": protein_name,
        #         "sequence": sequence,
        #         "top_k": top_k,
        #         "ranking_results_voc": df_top.to_dict("records"),
        #         "ranking_id": ranking_id,
        #         "active_tab": "ranking_new_protein"
        #     }
        # )

        response = templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "protein_name": protein_name,
                "sequence": sequence,
                "top_k": top_k,
                "ranking_results_voc": df_top.to_dict("records"),
                # "ranking_protein_id": protein.id,
                # "ranking_obp_top_k": top_k,
                # "ranking_obp_model_name": model_name,
                "ranking_id": ranking_id,
                "active_tab": "ranking_new_protein"
            }
        )

        response.set_cookie(
            key="last_ranking_id",
            value=ranking_id,
            max_age=7 * 24 * 60 * 60,
            httponly=True,
            samesite="lax"
        )

        return response

    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "error": str(e),
                "active_tab": "ranking_new_protein"
            }
        )
    
    
@router.post("/ranking_new_voc", response_class=HTMLResponse)
def ranking_new_voc(
    request: Request,
    voc_name: str = Form(...),
    smile: str = Form(...),
    npn: float = Form(...),
    top_k: int = Form(...),
    model_name: str = Form(...)
    # db: Session = Depends(get_db)
):
    try:
        vocs = voc_alls()
        proteins = obp_alls()
        count_vocs = count_total_vocs()
        count_obps = count_total_obps()

        registry = ModelRegistry()
        models = registry.list_all_models()
        print(models)
        model_type = registry.list_by_framework("xgb")
        print(model_type)

        # smile = "".join(smile.split())
        smile = "".join(str(smile or "").split()).upper()

        #predictor = model_registry.get(model_name)
        # predictor = KiPredictor(db, model_name='xgb_v0')
        if model_name.startswith("xgb"):
            model_bundle = request.app.state.model_manager.get_model(model_name)
            # predictor = KiPredictor(model_name='xgb_v0')
            predictor = KiPredictor(model_bundle)

            df_top = predictor.rank_new_voc(
                voc_name=voc_name,
                voc_smile=smile,
                proteins=proteins,
                npn=npn,
                top_k=top_k
            )
            # request.session["ranking_df_voc"] = df_top.to_dict("records")
            # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

            ranking_id = save_ranking(
                df=df_top,
                title=f"Ranking VOC nuevo {voc_name} best top {top_k}"
            )

        elif model_name.startswith("lgbm"):
            model_bundle = request.app.state.model_manager.get_model('xgb_v0')
            # predictor = KiPredictor(model_name='xgb_v0')
            predictor = KiPredictor(model_bundle)

            df_top = predictor.rank_new_voc(
                voc_name=voc_name,
                voc_smile=smile,
                proteins=proteins,
                npn=npn,
                top_k=top_k
            )
            # request.session["ranking_df_voc"] = df_top.to_dict("records")
            # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

            ranking_id = save_ranking(
                df=df_top,
                title=f"Ranking VOC nuevo {voc_name} best top {top_k}"
            )

        else:
            raise ValueError(f"Modelo no soportado: {model_name}")

        # return templates.TemplateResponse(
        #     "predict.html",
        #     {
        #         "request": request,
        #         "voc_name": voc_name,
        #         "smiles": smile,
        #         "top_k": top_k,
        #         "ranking_results_obp": df_top.to_dict("records"),
        #         "ranking_id": ranking_id,
        #         "active_tab": "ranking_new_voc"
        #     }
        # )

        response = templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "voc_name": voc_name,
                "smiles": smile,
                "top_k": top_k,
                "ranking_results_obp": df_top.to_dict("records"),
                # "ranking_protein_id": protein.id,
                # "ranking_obp_top_k": top_k,
                # "ranking_obp_model_name": model_name,
                "ranking_id": ranking_id,
                "active_tab": "ranking_new_voc"
            }
        )

        response.set_cookie(
            key="last_ranking_id",
            value=ranking_id,
            max_age=7 * 24 * 60 * 60,
            httponly=True,
            samesite="lax"
        )

        return response

    except Exception as e:
        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "error": str(e),
                "active_tab": "ranking_new_voc"
            }
        )
    

# @router.get("/ranking_new_voc/export")
# def export_ranking_new_voc(ranking_id: str):
#     cached = get_ranking(ranking_id)
#
#     if not cached:
#         return {"error": "No hay ranking para exportar"}
#
#     df = cached["df"]
#     title = cached["title"]
#
#     output = io.BytesIO()
#     with pd.ExcelWriter(output, engine="openpyxl") as writer:
#         df.to_excel(writer, sheet_name="Ranking", index=False)
#
#     output.seek(0)
#
#     filename = f"{title.replace(' ', '_')}.xlsx"
#
#     delete_ranking(ranking_id)
#
#     return StreamingResponse(
#         output,
#         media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#         headers={
#             "Content-Disposition": f"attachment; filename={filename}"
#         }
#     )


@router.get("/ranking/export/last")
def export_last_ranking(request: Request):
    ranking_id = request.cookies.get("last_ranking_id")

    if not ranking_id:
        return {"error": "No hay ranking previo"}

    cached = get_ranking(ranking_id)
    if not cached:
        return {"error": "Ranking expirado"}

    # ...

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
