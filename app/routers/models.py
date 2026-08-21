from fastapi import APIRouter, Request, Depends, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, StreamingResponse

from fastapi.templating import Jinja2Templates
from app.core.templates import templates
from sqlalchemy.orm import Session
import pandas as pd
import io

from app.db.database import get_db
from app.db.database import SessionLocal
from app.core.dependencies import require_role
from app.core.task_cache import create_task, get_task, update_task, fail_task
# from app.db.models import VOC, Protein
from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
from app.ml.prediction.predictor import KiPredictor
from app.ml.registry.model_registry import ModelRegistry
from app.ml.evaluation.compare_models import compare_models, run_compare_models_task
# from app.core.ranking_cache import save_ranking, get_ranking, delete_ranking

# router = APIRouter()
router = APIRouter(dependencies=[Depends(require_role("admin"))])
# templates = Jinja2Templates(directory="app/templates")


# ══════════════════════════════════════════════════════════════════
#  HELPER — verifica sesión admin
# ══════════════════════════════════════════════════════════════════
 
def _admin_or_403(request: Request):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return None
    return user
 


@router.get("/", response_class=HTMLResponse)
def models_page(request: Request, tab: str = "comparation_models"):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    
    registry = ModelRegistry()
    models = registry.list_all_models()
    # print(models)

    return templates.TemplateResponse(
        "models.html",
        {
            "request": request,
            "models": models,
            "active_tab": "comparation_models"
        }
    )


@router.post("/compare", response_class=HTMLResponse)
def compare_models_view(
    request: Request,
    background_tasks: BackgroundTasks,
    model_1: str = Form(...),
    model_2: str = Form(...)
):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)

    # registry = ModelRegistry()
    registry = request.app.state.model_manager.registry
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
            "active_tab": "comparation_models",
            "loading": True
        }
    )


@router.get("/compare/result/{task_id}", response_class=HTMLResponse)
def compare_models_result(request: Request, task_id: str):
    # registry = ModelRegistry()
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)

    registry = request.app.state.model_manager.registry

    models = registry.list_all_models()

    task = get_task(task_id)

    if not task or task["status"] != "done":
        return templates.TemplateResponse(
            "models.html",
            {
                "request": request,
                "models": models,
                "error": "Resultado no disponible",
                "active_tab": "comparation_models"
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
            "active_tab": "comparation_models"
        }
    )


@router.get("/change_blocked/{task_id}", response_class=HTMLResponse)
def change_blocked_models(request: Request, task_id: str):
    # registry = ModelRegistry()
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    try:
        registry = request.app.state.model_manager.registry

        models = registry.list_all_models()

        task = get_task(task_id)

        if not task or task["status"] != "done":
            return templates.TemplateResponse(
                "models.html",
                {
                    "request": request,
                    "models": models,
                    "error": "Resultado no disponible",
                    "active_tab": "comparation_models"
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
                "active_tab": "tabla_models"
            }
        )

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


@router.get("/change_blocked/{model_name}/edit", response_class=HTMLResponse)
def edit_model_page(request: Request, model_name: str):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    
    registry = request.app.state.model_manager.registry

    model_info = registry.get_all_info_model(model_name)
    print(model_info)

    # result = get_user_info_by_id(user_id)
    return templates.TemplateResponse("models/edit_models.html", {
        "request": request, "data_model": model_info, "model_name": model_name,
    })
 
 
@router.post("/change_blocked/{model_name}/edit")
def edit_update_blcok_model(request: Request, model_name: str, set_blocked: str = Form(...)):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    try:
        registry = request.app.state.model_manager.registry



        # update_role_user(user_id, user_update_role)
        return RedirectResponse(url="/models?tab=tabla_models", status_code=200)
    except Exception as e:
        return templates.TemplateResponse("models/edit_models.html", {
            "request": request, "error": str(e),
            "user_update_role": user_update_role, "user_id": user_id,
    })
