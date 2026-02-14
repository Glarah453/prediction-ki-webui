from fastapi import APIRouter, Request, Depends, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, StreamingResponse

from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import pandas as pd
import io

from app.db.database import get_db
from app.db.database import SessionLocal
from app.core.task_cache import create_task, get_task, update_task, fail_task
# from app.db.models import VOC, Protein
from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
from app.ml.prediction.predictor import KiPredictor
from app.ml.registry.model_registry import ModelRegistry
from app.ml.evaluation.compare_models import compare_models, run_compare_models_task
# from app.core.ranking_cache import save_ranking, get_ranking, delete_ranking

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def models_page(request: Request):
    
    registry = ModelRegistry()
    models = registry.list_all_models()

    return templates.TemplateResponse(
        "models.html",
        {
            "request": request,
            "models": models,
            "active_tab": "comp_xgb_lgbm"
        }
    )



# @router.post("/compare", response_class=HTMLResponse)
# def compare_models_view(
#     request: Request,
#     model_1: str = Form(...),
#     model_2: str = Form(...)
# ):
#     registry = ModelRegistry()
#     models = registry.list_models()
#
#     try:
#
#         results, configs = compare_models(model_1, model_2)
#
#         # print(results)
#
#         return templates.TemplateResponse(
#             "models.html",
#             {
#                 "request": request,
#                 "results": results,
#                 "configs": configs,
#                 "model_1": model_1,
#                 "model_2": model_2,
#                 "models": models,
#                 "active_tab": "comp_xgb_lgbm"
#             }
#         )
#
#     except Exception as e:
#         import traceback
#         traceback.print_exc()
#         return templates.TemplateResponse(
#             "models.html",
#             {
#                 "request": request,
#                 "models": models,
#                 "error": str(e),
#                 "active_tab": "comp_xgb_lgbm"
#             }
#         )



@router.post("/compare", response_class=HTMLResponse)
def compare_models_view(
    request: Request,
    background_tasks: BackgroundTasks,
    model_1: str = Form(...),
    model_2: str = Form(...)
):
    registry = ModelRegistry()
    models = registry.list_all_models()

    # ✅ SIEMPRE primero
    task_id = create_task()

    # ✅ luego background
    background_tasks.add_task(
        compare_models,
        model_1,
        model_2,
        task_id
    )

    # return templates.TemplateResponse(
    #     "models.html",
    #     {
    #         "request": request,
    #         "models": models,
    #         "task_id": task_id,
    #         "active_tab": "comp_xgb_lgbm",
    #         "loading": True
    #     }
    # )

    return templates.TemplateResponse(
        "models.html",
        {
            "request": request,
            "models": models,
            "model_1": model_1,
            "model_2": model_2,
            "task_id": task_id,
            "active_tab": "comp_xgb_lgbm",
            "loading": True
        }
    )


@router.get("/compare/result/{task_id}", response_class=HTMLResponse)
def compare_models_result(request: Request, task_id: str):
    registry = ModelRegistry()
    models = registry.list_all_models()

    task = get_task(task_id)

    if not task or task["status"] != "done":
        return templates.TemplateResponse(
            "models.html",
            {
                "request": request,
                "models": models,
                "error": "Resultado no disponible",
                "active_tab": "comp_xgb_lgbm"
            }
        )

    data = task["result"]

    return templates.TemplateResponse(
        "models.html",
        {
            "request": request,
            "models": models,
            "results": data["results"],
            "configs": data["configs"],
            "model_1": data["model_1"],
            "model_2": data["model_2"],
            "active_tab": "comp_xgb_lgbm"
        }
    )
