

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
import urllib.parse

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
from app.db.crud_features import get_smina_dataset_filtered, build_smina_prediction_dataset, build_prediction_dataset
# from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
from app.ml.prediction.predictor import KiPredictor
from app.ml.registry.model_registry import ModelRegistry
from app.core.ranking_cache import save_ranking, get_ranking, delete_ranking, cleanup_expired_rankings
# from app.core.ranking_cache import get_ranking, delete_ranking

router = APIRouter()
# templates = Jinja2Templates(directory="app/templates")




def get_all_persisted_data(request: Request):
    """
    Recupera los 4 rankings desde el caché y la predicción simple desde la cookie.
    """
    # Mapeo de: { Nombre_en_Template : Nombre_de_la_Cookie }
    mapping = {
        "ranking_obp": "last_ranking_obp_id",
        "ranking_voc": "last_ranking_voc_id",
        "ranking_new_obp": "last_ranking_new_obp_id",
        "ranking_new_voc": "last_ranking_new_voc_id"
    }
    
    persisted = {}

    # 1. Recuperar los 4 Rankings desde RANKING_CACHE
    for template_key, cookie_name in mapping.items():
        r_id = request.cookies.get(cookie_name)
        item = get_ranking(r_id) if r_id else None # Tu función de caché
        
        if item:
            meta = item.get("meta", {})
            # Guardamos el Dataset
            persisted[template_key] = item["df"].to_dict(orient="records")
            persisted[f"{template_key}_id"] = r_id
            
            # Extraer Metadatos específicos según la pestaña
            if template_key == "ranking_obp":
                persisted["ranking_protein_id"] = meta.get("ranking_protein_id")
                persisted["ranking_protein_name"] = meta.get("ranking_protein_name")
                persisted["model_rank_prot"] = meta.get("model_rank_prot")
            
            elif template_key == "ranking_voc":
                # Aquí asumo los nombres de tus metas para el ranking de VOCs
                persisted["rank_voc_id"] = meta.get("rank_voc_id")
                persisted["rank_voc_name"] = meta.get("rank_voc_name")
                persisted["model_rank_voc"] = meta.get("model_rank_voc")

            elif template_key == "ranking_new_obp":
                # Aquí asumo los nombres de tus metas para el ranking de VOCs
                # persisted["rank_voc_id"] = meta.get("rank_voc_id")
                persisted["new_protein_name"] = meta.get("new_protein_name")
                persisted["model_rank_new_prot"] = meta.get("model_rank_new_prot")

            elif template_key == "ranking_new_voc":
                # Aquí asumo los nombres de tus metas para el ranking de VOCs
                # persisted["rank_voc_id"] = meta.get("rank_voc_id")
                persisted["new_voc_name"] = meta.get("new_voc_name")
                persisted["model_rank_new_voc"] = meta.get("model_rank_new_voc")
                
            # Puedes seguir con los otros tipos (ranking_new_obp, etc.)
        else:
            persisted[template_key] = None
            persisted[f"{template_key}_id"] = None

            # Inicializamos en None para evitar errores en Jinja2
            if template_key == "ranking_obp":
                persisted["ranking_protein_id"] = None
                persisted["ranking_protein_name"] = None
                persisted["model_rank_prot"] = None
            # Inicializamos en None para evitar errores en Jinja2
            elif template_key == "ranking_voc":
                persisted["rank_voc_id"] = None
                persisted["rank_voc_name"] = None
                persisted["model_rank_voc"] = None

            elif template_key == "ranking_new_obp":
                persisted["new_protein_name"] = None
                persisted["model_rank_new_prot"] = None

            elif template_key == "ranking_new_voc":
                persisted["new_voc_name"] = None
                persisted["model_rank_new_voc"] = None

    # 2. Recuperar la predicción simple (el JSON de 2 valores)
    pred_raw = request.cookies.get("last_prediction")
    persisted["last_prediction"] = None
    if pred_raw:
        try:
            # Importante: decodificar caracteres URL (%22 -> ")
            decoded = urllib.parse.unquote(pred_raw)
            persisted["last_prediction"] = json.loads(decoded)
        except: pass

    return persisted

# ══════════════════════════════════════════════════════════════════
#  HELPER — verifica sesión admin
# ══════════════════════════════════════════════════════════════════
 
def get_models_by_permission(request: Request, registry):
    # 1. Obtenemos el usuario de la sesión
    user = request.session.get("user")
    
    # 2. Si hay usuario y su rol es "admin", tiene acceso total
    if user and user.get("role") == "admin":
        return registry.list_all_models()
    
    # 3. Si es usuario normal o público (no logueado), solo ve los no bloqueados
    return registry.list_all_models_no_blocked()


def get_models_framework_by_permission(request: Request, registry):
    # 1. Obtenemos el usuario de la sesión
    user = request.session.get("user")
    
    # 2. Si hay usuario y su rol es "admin", tiene acceso total
    if user and user.get("role") == "admin":
        return registry.list_by_framework("xgb")
    
    # 3. Si es usuario normal o público (no logueado), solo ve los no bloqueados
    return registry.list_by_framework_no_blocked("xgb")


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

        # registry = ModelRegistry()
        registry = request.app.state.model_manager.registry


        # models = registry.list_all_models()
        # models2 = registry.list_all_models_and_blocked()
        # models_xgb = registry.list_by_framework("xgb")
        # models_xgb = registry.list_by_framework_and_blocked("xgb")

        models = get_models_by_permission(request, registry)

        models_xgb = get_models_framework_by_permission(request, registry)
        # print("\n models: ", models)
        # print("\n models_xgb: ", models_xgb)



        data = get_all_persisted_data(request)
        cleanup_expired_rankings()

        # smina_voc = get_smina_dataset_filtered(voc_id=223)
        # smina_voc2 = build_smina_prediction_dataset(voc_id=223)
        # #
        # print("smina_voc : \n", smina_voc)
        # print("\nsmina_voc2 : \n", smina_voc2)
        # print("\nsmina_voc2 MP: \n", smina_voc2["MP"])
        #
        #
        # # print("voc_1d : \n", vocs_features)
        #
        #
        # smina_obp = get_smina_dataset_filtered(protein_id=64)
        # smina_obp2 = build_smina_prediction_dataset(protein_id=64)
        #
        #
        # print("\nsmina_obp : \n", smina_obp)
        # print("\nsmina_obp2 : \n", smina_obp2)
        # print("\nsmina_obp2 MP: \n", smina_obp2["MP"])
        # print("protein_1d : \n", protein_features)

        # last_prediction = None
        #
        # if "last_prediction" in request.cookies:
        #     try:
        #         last_prediction = json.loads(request.cookies["last_prediction"])
        #     except Exception:
        #         last_prediction = None

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                # "result": last_prediction,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "models_xgb": models_xgb,
                # Pasamos los resultados recuperados
                "result": data["last_prediction"],
                "ranking_obp": data["ranking_obp"],
                "ranking_obp_id": data["ranking_obp_id"],
                "ranking_protein_id": data["ranking_protein_id"],
                "ranking_protein_name": data["ranking_protein_name"],
                "model_rank_prot": data["model_rank_prot"],
                "ranking_voc": data["ranking_voc"],
                "ranking_voc_id": data["rank_voc_id"],
                "rank_voc_id": data["ranking_protein_id"],
                "rank_voc_name": data["rank_voc_name"],
                "model_rank_voc": data["model_rank_voc"],
                "ranking_new_obp": data["ranking_new_obp"],
                "ranking_new_obp_id": data["ranking_new_obp_id"],
                "new_protein_name": data["new_protein_name"],
                "model_rank_new_prot": data["model_rank_new_prot"],
                "ranking_new_voc": data["ranking_new_voc"],
                "ranking_new_voc_id": data["ranking_new_voc_id"],
                "new_voc_name": data["new_voc_name"],
                "model_rank_new_voc": data["model_rank_new_voc"],
                # "result": None,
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

        # registry = ModelRegistry()
        registry = request.app.state.model_manager.registry

        models = get_models_by_permission(request, registry)

        models_xgb = get_models_framework_by_permission(request, registry)

        # models = registry.list_all_models()
        # models_xgb = registry.list_by_framework("xgb")

        data = get_all_persisted_data(request)
        cleanup_expired_rankings()

        result = None
        error = None
        
        # print(model_bundle)

        try:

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
                prediction = predictor.predict(voc_id, protein_id)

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
                prediction = predictor.predict_smina(voc_id, protein_id)

            else:
                raise ValueError(f"Modelo no soportado: {model_name}")

            # 🔹 obtener nombres
            # voc = db.query(VOC).get(voc_id)
            # protein = db.query(Protein).get(protein_id)
            
            result = {
                "voc_id": voc_id,
                "voc_name": voc.name if voc else f"VOC id={voc_id}",
                "protein_id": protein_id,
                "model_name": model_name,
                "protein_name": protein.name if protein else f"Protein id={protein_id}",
                "Affinity_log": prediction["Affinity_log"],
                "Ki_nM": prediction["Ki_nM"],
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
                "models_xgb": models_xgb,
                "result": result,
                # "result": data["last_prediction"],
                "ranking_obp": data["ranking_obp"],
                "ranking_obp_id": data["ranking_obp_id"],
                "ranking_protein_id": data["ranking_protein_id"],
                "ranking_protein_name": data["ranking_protein_name"],
                "model_rank_prot": data["model_rank_prot"],
                "ranking_voc": data["ranking_voc"],
                "ranking_voc_id": data["rank_voc_id"],
                "rank_voc_id": data["ranking_protein_id"],
                "rank_voc_name": data["rank_voc_name"],
                "model_rank_voc": data["model_rank_voc"],
                "ranking_new_obp": data["ranking_new_obp"],
                "ranking_new_obp_id": data["ranking_new_obp_id"],
                "new_protein_name": data["new_protein_name"],
                "model_rank_new_prot": data["model_rank_new_prot"],
                "ranking_new_voc": data["ranking_new_voc"],
                "ranking_new_voc_id": data["ranking_new_voc_id"],
                "new_voc_name": data["new_voc_name"],
                "model_rank_new_voc": data["model_rank_new_voc"],
                "error": error,
                "active_tab": "single"
            }
        )

        if result:
            response.set_cookie(
                key="last_prediction",
                value=json.dumps(result),
                # max_age=7 * 24 * 60 * 60,  # 1 semana
                max_age=60 * 60,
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
                "models_xgb": models_xgb,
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
    top_k: int = Form(...),
    model_name: str = Form(...)
):
    vocs = voc_alls()
    proteins = obp_alls()
    count_vocs = count_total_vocs()
    count_obps = count_total_obps()

    # registry = ModelRegistry()
    registry = request.app.state.model_manager.registry

    models = get_models_by_permission(request, registry)

    models_xgb = get_models_framework_by_permission(request, registry)

    # models = registry.list_all_models()
    # print(models)
    # models_xgb = registry.list_by_framework("xgb")


    try:
        # protein = db.query(Protein).filter_by(id=protein_id).first()

        protein = obp_info_by_id(protein_id)
        
        # predictor = KiPredictor(db)
        # predictor = KiPredictor(db, model_name=model_name)
        model_bundle = request.app.state.model_manager.get_model(model_name)
        # predictor = KiPredictor(model_name=model_name)
        predictor = KiPredictor(model_bundle)

        if model_name.startswith("xgb"):
            # protein_features = predictor._get_protein_features(protein.id)
            # protein_features = get_protein_features(protein.id)
            #
            # # voc_rows = get_all_voc_features(predictor.voc_feature_set)
            # voc_rows = get_all_voc_features()
            # # voc_rows_mordred = get_all_voc_mordred_features(predictor.voc_feature_mordred_set)
            #
            # rows = []
            #
            # for voc_id, voc_name, voc_feat in voc_rows:
            #     row = {}
            #
            #     for k, v in voc_feat.items():
            #         # row[f"voc_{k}"] = v
            #         row[k] = v
            #     for k, v in protein_features.items():
            #         # row[f"prot_{k}"] = v
            #         row[k] = v
            #
            #     row["voc_id"] = voc_id
            #     row["voc_name"] = voc_name
            #     rows.append(row)
            #
            # df = pd.DataFrame(rows).set_index(["voc_id", "voc_name"])

            df = build_prediction_dataset(protein_id=protein.id)

        elif model_name.startswith("lgbm"):
        
            df = build_smina_prediction_dataset(protein_id=protein.id)




        # print(df)
        df = df.replace('', 0)
        df = df.reindex(columns=predictor.expected_features, fill_value=0)

        X_scaled = predictor.scaler.transform(df)
        y_pred = predictor.model.predict(X_scaled)

        df["Affinity_Prediction_log"] = y_pred
        # df["Ki_nM"] = 10 ** (-y_pred) * 1e9
        df["Affinity_Prediction_Ki_uM"] = 10 ** (-y_pred) * 1e6

        df = df.sort_values("Affinity_Prediction_log", ascending=False)
        df_top = df.head(top_k).reset_index()

        # export_df = df_top[["voc_id", "voc_name", "Affinity_log", "Ki_uM", "ic50_uM"]]
        export_df = df_top[["voc_id", "voc_name", "Affinity_Prediction_log", "Affinity_Prediction_Ki_uM"]]

        data = get_all_persisted_data(request)

        cleanup_expired_rankings()
        ranking_id = save_ranking(
            df=export_df,
            title=f"ranking {model_name} protein {protein.name} best top {top_k}",
            meta={
                "type": "ranking_obp_x_vocs",
                "model_rank_prot": model_name,
                "ranking_protein_id": protein.id,
                "ranking_protein_name": protein.name,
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
        
        response = templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "count_vocs": count_vocs,
                "count_obps": count_obps,
                "models": models,
                "models_xgb": models_xgb,
                "ranking_obp": df_top.to_dict(orient="records"),
                "ranking_protein_id": protein.id,
                "ranking_protein_name": protein.name,
                "model_rank_prot": model_name,
                "ranking_obp_top_k": top_k,
                "ranking_obp_model_name": model_name,
                # "ranking_id": ranking_id,
                "ranking_obp_id": ranking_id,
                # Datos recuperados de las OTRAS pestañas:
                "result": data["last_prediction"],
                "ranking_voc": data["ranking_voc"],
                "ranking_voc_id": data["ranking_voc_id"],
                "rank_voc_id": data["rank_voc_id"],
                "rank_voc_name": data["rank_voc_name"],
                "model_rank_voc": data["model_rank_voc"],
                "ranking_new_obp": data["ranking_new_obp"],
                "ranking_new_obp_id": data["ranking_new_obp_id"],
                "model_rank_new_prot": data["model_rank_new_prot"],
                "new_protein_name": data["new_protein_name"],
                "ranking_new_voc": data["ranking_new_voc"],
                "ranking_new_voc_id": data["ranking_new_voc_id"],
                "new_voc_name": data["new_voc_name"],
                "model_rank_new_voc": data["model_rank_new_voc"],
                "active_tab": "ranking_obp_x_vocs"
            }
        )

        response.set_cookie(
            key="last_ranking_obp_id",
            value=ranking_id,
            # max_age=7 * 24 * 60 * 60,
            max_age=60 * 60,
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
                "models_xgb": models_xgb,
                "error": str(e),
                "active_tab": "ranking_obp_x_vocs"
            }
        )



@router.post("/ranking_voc_x_obps", response_class=HTMLResponse)
def predict_ranking_voc(
    request: Request,
    voc_id: int = Form(...),
    top_k: int = Form(...),
    model_name: str = Form(...)
):

    vocs = voc_alls()
    proteins = obp_alls()
    count_vocs = count_total_vocs()
    count_obps = count_total_obps()

    # registry = ModelRegistry()
    registry = request.app.state.model_manager.registry

    # models = registry.list_all_models()
    # models_xgb = registry.list_by_framework("xgb")

    models = get_models_by_permission(request, registry)

    models_xgb = get_models_framework_by_permission(request, registry)

    try:
        # voc = db.query(VOC).filter_by(id=voc_id).first()

        voc = voc_info_by_id(voc_id)

        # predictor = KiPredictor(db)
        # predictor = KiPredictor(db, model_name=model_name)
        model_bundle = request.app.state.model_manager.get_model(model_name)
        # predictor = KiPredictor(model_name=model_name)
        predictor = KiPredictor(model_bundle)

        if model_name.startswith("xgb"):
            # vocs_features = predictor._get_voc_features(voc.id)
            # vocs_features = get_voc_features(voc.id)
            # # vocs_features_mordred = get_mordred_features(voc.id)
            #
            #
            # # protein_rows = get_all_protein_features(predictor.protein_feature_set)
            # protein_rows = get_all_protein_features()
            #
            # rows = []
            #
            # for prot_id, prot_name, prot_feat in protein_rows:
            #     row = {}
            #
            #     for k, v in prot_feat.items():
            #         # row[f"voc_{k}"] = v
            #         row[k] = v
            #     for k, v in vocs_features.items():
            #         # row[f"prot_{k}"] = v
            #         row[k] = v
            #
            #     row["obp_id"] = prot_id
            #     row["obp_name"] = prot_name
            #     # row["obp_kd"] = prot_kd
            #     rows.append(row)
            #
            # df = pd.DataFrame(rows).set_index(["obp_id", "obp_name"])

            df = build_prediction_dataset(voc_id=voc.id)

        elif model_name.startswith("lgbm"):
        
            df = build_smina_prediction_dataset(voc_id=voc.id)
            

        # print(df)


        df = df.replace('', 0)
        df = df.reindex(columns=predictor.expected_features, fill_value=0)

        X_scaled = predictor.scaler.transform(df)
        y_pred = predictor.model.predict(X_scaled)

        df["Affinity_log"] = y_pred
        # df["Ki_nM"] = 10 ** (-y_pred) * 1e9
        df["Ki_uM"] = 10 ** (-y_pred) * 1e6


        df = df.sort_values("Affinity_log", ascending=False)
        df_top = df.head(top_k).reset_index()

        export_df = df_top[["protein_id", "protein_name", "Affinity_log", "Ki_uM"]]


        data = get_all_persisted_data(request)

        cleanup_expired_rankings()
        ranking_id = save_ranking(
            df=export_df,
            title=f"ranking {model_name} voc {voc.id} best top {top_k}",
            meta={
                "type": "ranking_voc_x_obps",
                "model_rank_voc": model_name,
                "rank_voc_id": voc.id,
                "rank_voc_name": voc.name,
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
                "models_xgb": models_xgb,
                "ranking_voc": df_top.to_dict(orient="records"),
                "rank_voc_id": voc.id,
                "rank_voc_name": voc.name,
                "model_rank_voc": model_name,
                "ranking_voc_top_k": top_k,
                "ranking_voc_model_name": model_name,
                "result": data["last_prediction"],
                "ranking_obp": data["ranking_obp"],
                "ranking_obp_id": data["ranking_obp_id"],
                "ranking_protein_id": data["ranking_protein_id"],
                "ranking_protein_name": data["ranking_protein_name"],
                "model_rank_prot": data["model_rank_prot"],
                # "ranking_voc": data["ranking_voc"],
                # "ranking_voc_id": data["ranking_voc_id"],
                "ranking_new_obp": data["ranking_new_obp"],
                "ranking_new_obp_id": data["ranking_new_obp_id"],
                "new_protein_name": data["new_protein_name"],
                "model_rank_new_prot": data["model_rank_new_prot"],
                "ranking_new_voc": data["ranking_new_voc"],
                "ranking_new_voc_id": data["ranking_new_voc_id"],
                "new_voc_name": data["new_voc_name"],
                "model_rank_new_voc": data["model_rank_new_voc"],
                # "ranking_id": ranking_id,
                "ranking_voc_id": ranking_id,
                "active_tab": "ranking_voc_x_obps"
            }
        )

        response.set_cookie(
            key="last_ranking_voc_id",
            value=ranking_id,
            # max_age=7 * 24 * 60 * 60,
            max_age=60 * 60,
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
                "models_xgb": models_xgb,
                "error": str(e),
                "active_tab": "ranking_voc_x_obps"
            }
        )

    # finally:
    #     db.close()


@router.post("/ranking_new_protein", response_class=HTMLResponse)
def ranking_new_protein(
    request: Request,
    protein_name: str = Form(...),
    sequence: str = Form(...),
    top_k: int = Form(...),
    model_name: str = Form(...)
    # db: Session = Depends(get_db)
):
    try:
        vocs = voc_alls()
        proteins = obp_alls()
        count_vocs = count_total_vocs()
        count_obps = count_total_obps()

        # registry = ModelRegistry()
        registry = request.app.state.model_manager.registry

        models = get_models_by_permission(request, registry)

        models_xgb = get_models_framework_by_permission(request, registry)

        # models = registry.list_all_models()
        # print(models)
        # models_xgb = registry.list_by_framework("xgb")

        # print(models_xgb)

        

        data = get_all_persisted_data(request)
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
                top_k=top_k
            )
            # request.session["ranking_df_voc"] = df_top.to_dict("records")
            # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

            cleanup_expired_rankings()
            ranking_id = save_ranking(
                df=df_top,
                title=f"Ranking proteína nueva {protein_name} best top {top_k}",
                meta={
                    "type": "ranking_voc_x_obps",
                    "model_rank_new_prot": model_name,
                    "new_protein_name": protein_name,
                    "top_k": top_k
                }
            )

        elif model_name.startswith("lgbm"):
            model_bundle = request.app.state.model_manager.get_model('xgb_v0')
            # predictor = KiPredictor(model_name='xgb_v0')
            predictor = KiPredictor(model_bundle)

            df_top = predictor.rank_new_protein(
                protein_name=protein_name,
                protein_sequence=sequence,
                vocs=vocs,
                top_k=top_k
            )
            # request.session["ranking_df_voc"] = df_top.to_dict("records")
            # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

            cleanup_expired_rankings()
            ranking_id = save_ranking(
                df=df_top,
                title=f"Ranking proteína nueva {protein_name} best top {top_k}",
                meta={
                    "type": "ranking_voc_x_obps",
                    "model_rank_new_prot": model_name,
                    "new_protein_name": protein_name,
                    "top_k": top_k
                }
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
                "models_xgb": models_xgb,
                "new_protein_name": protein_name,
                "sequence": sequence,
                "top_k": top_k,
                "ranking_new_obp": df_top.to_dict("records"),
                "model_rank_new_prot": model_name,
                # "ranking_protein_id": protein.id,
                # "ranking_obp_top_k": top_k,
                # "ranking_obp_model_name": model_name,
                "result": data["last_prediction"],
                "ranking_obp": data["ranking_obp"],
                "ranking_obp_id": data["ranking_obp_id"],
                "ranking_protein_id": data["ranking_protein_id"],
                "ranking_protein_name": data["ranking_protein_name"],
                "model_rank_prot": data["model_rank_prot"],
                "ranking_voc": data["ranking_voc"],
                "ranking_voc_id": data["rank_voc_id"],
                "rank_voc_id": data["ranking_protein_id"],
                "rank_voc_name": data["rank_voc_name"],
                "model_rank_voc": data["model_rank_voc"],
                # "ranking_new_obp": data["ranking_new_obp"],
                # "ranking_new_obp_id": data["ranking_new_obp_id"],
                "ranking_new_voc": data["ranking_new_voc"],
                "ranking_new_voc_id": data["ranking_new_voc_id"],
                "new_voc_name": data["new_voc_name"],
                "model_rank_new_voc": data["model_rank_new_voc"],
                "ranking_new_obp_id": ranking_id,
                "active_tab": "ranking_new_protein"
            }
        )

        response.set_cookie(
            key="last_ranking_new_obp_id",
            value=ranking_id,
            # max_age=7 * 24 * 60 * 60,
            max_age=60 * 60,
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
                "models_xgb": models_xgb,
                "error": str(e),
                "active_tab": "ranking_new_protein"
            }
        )
    
    
@router.post("/ranking_new_voc", response_class=HTMLResponse)
def ranking_new_voc(
    request: Request,
    voc_name: str = Form(...),
    smile: str = Form(...),
    top_k: int = Form(...),
    model_name: str = Form(...)
    # db: Session = Depends(get_db)
):
    try:
        vocs = voc_alls()
        proteins = obp_alls()
        count_vocs = count_total_vocs()
        count_obps = count_total_obps()

        # registry = ModelRegistry()
        registry = request.app.state.model_manager.registry

        models = get_models_by_permission(request, registry)

        models_xgb = get_models_framework_by_permission(request, registry)

        # models = registry.list_all_models()
        # print(models)
        # models_xgb = registry.list_by_framework("xgb")
        # print(models_xgb)

        

        data = get_all_persisted_data(request)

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
                top_k=top_k
            )
            # request.session["ranking_df_voc"] = df_top.to_dict("records")
            # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

            cleanup_expired_rankings()
            ranking_id = save_ranking(
                df=df_top,
                title=f"Ranking VOC nuevo {voc_name} best top {top_k}",
                meta={
                    "type": "ranking_voc_x_obps",
                    "model_rank_new_voc": model_name,
                    "new_voc_name": voc_name,
                    "top_k": top_k
                }
            )

        elif model_name.startswith("lgbm"):
            model_bundle = request.app.state.model_manager.get_model('xgb_v0')
            # predictor = KiPredictor(model_name='xgb_v0')
            predictor = KiPredictor(model_bundle)

            df_top = predictor.rank_new_voc(
                voc_name=voc_name,
                voc_smile=smile,
                proteins=proteins,
                top_k=top_k
            )
            # request.session["ranking_df_voc"] = df_top.to_dict("records")
            # request.session["ranking_title_voc"] = f"Ranking VOC nuevo: {voc_name}"

            cleanup_expired_rankings()
            ranking_id = save_ranking(
                df=df_top,
                title=f"Ranking VOC nuevo {voc_name} best top {top_k}",
                meta={
                    "type": "ranking_voc_x_obps",
                    "model_rank_new_voc": model_name,
                    "new_voc_name": voc_name,
                    "top_k": top_k
                }
            )

        else:
            raise ValueError(f"Unsupported model: {model_name}")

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
                "models_xgb": models_xgb,
                "new_voc_name": voc_name,
                "smiles": smile,
                "top_k": top_k,
                "ranking_new_voc": df_top.to_dict("records"),
                "model_rank_new_voc": model_name,
                # "ranking_protein_id": protein.id,
                # "ranking_obp_top_k": top_k,
                # "ranking_obp_model_name": model_name,
                "result": data["last_prediction"],
                "ranking_obp": data["ranking_obp"],
                "ranking_obp_id": data["ranking_obp_id"],
                "ranking_protein_id": data["ranking_protein_id"],
                "ranking_protein_name": data["ranking_protein_name"],
                "model_rank_prot": data["model_rank_prot"],
                "ranking_voc": data["ranking_voc"],
                "ranking_voc_id": data["rank_voc_id"],
                "rank_voc_id": data["ranking_protein_id"],
                "rank_voc_name": data["rank_voc_name"],
                "model_rank_voc": data["model_rank_voc"],
                "ranking_new_obp": data["ranking_new_obp"],
                "ranking_new_obp_id": data["ranking_new_obp_id"],
                "new_protein_name": data["new_protein_name"],
                "model_rank_new_prot": data["model_rank_new_prot"],
                # "ranking_new_voc": data["ranking_new_voc"],
                # "ranking_new_voc_id": data["ranking_new_voc_id"],
                "ranking_new_voc_id": ranking_id,
                "active_tab": "ranking_new_voc"
            }
        )

        response.set_cookie(
            key="last_ranking_new_voc_id",
            value=ranking_id,
            # max_age=7 * 24 * 60 * 60,
            max_age=60 * 60,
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
                "models_xgb": models_xgb,
                "error": str(e),
                "active_tab": "ranking_new_voc"
            }
        )
    




@router.get("/export")
def export_results_in_excel(ranking_id: str):
    cached = get_ranking(ranking_id)
    if not cached:
        return {"error": "There is no ranking to export. Please run the prediction again."}
 
    df     = cached["df"]
    title  = cached["title"]
    output = io.BytesIO()
 
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Ranking", index=False)
    output.seek(0)
 
    filename = f"{title.replace(' ', '_')}.xlsx"
 
    # ── NO llamar delete_ranking aquí ──────────────────────────
    # El cache se mantiene hasta que:
    #   a) Expira el TTL (1 semana)
    #   b) El usuario hace una nueva predicción (sobrescribe el ranking_id)
    #   c) Se llama a /export/clear manualmente
    # ────────────────────────────────────────────────────────────
 
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
 
 
# ══════════════════════════════════════════════════════════════════
#  2. ENDPOINT OPCIONAL — limpiar manualmente desde el frontend
#     Útil si quieres un botón "Limpiar resultados"
# ══════════════════════════════════════════════════════════════════
 
@router.delete("/export/{ranking_id}")
def clear_ranking(ranking_id: str):
    """Elimina un ranking del cache manualmente."""
    delete_ranking(ranking_id)
    return {"ok": True}


