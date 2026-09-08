from fastapi import APIRouter, Request, Depends, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse, JSONResponse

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

def _is_protected_model(model_name: str, request: Request) -> bool:
    """Retorna True si el model_name corresponde a uno de los modelos de la lista excluida (no editable)."""
    registry = request.app.state.model_manager.registry
    lista_excluidos = registry.obtener_excluidos()
    if model_name not in lista_excluidos:
        return False
    return True

 


@router.get("/", response_class=HTMLResponse)
def models_page(request: Request, tab: str = "comparation_models"):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    
    # registry = ModelRegistry()
    registry = request.app.state.model_manager.registry
    models = registry.list_all_models()
    lista_excluidos = registry.obtener_excluidos()

    # print(models)

    return templates.TemplateResponse(
        "models.html",
        {
            "request": request,
            "models": models,
            "lista_excluidos": lista_excluidos,
            "active_tab": tab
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
    lista_excluidos = registry.obtener_excluidos()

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
            "lista_excluidos": lista_excluidos,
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
    lista_excluidos = registry.obtener_excluidos()

    task = get_task(task_id)

    if not task or task["status"] != "done":
        return templates.TemplateResponse(
            "models.html",
            {
                "request": request,
                "models": models,
                "lista_excluidos": lista_excluidos,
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
            "lista_excluidos": lista_excluidos,
            "results": data["results"],
            "configs": data["configs"],
            "model_1": data["model_1"],
            "model_2": data["model_2"],
            "active_tab": "comparation_models"
        }
    )



@router.get("/change_blocked/{model_name}/edit", response_class=HTMLResponse)
def edit_model_page(request: Request, model_name: str):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    
    registry = request.app.state.model_manager.registry

    models = registry.list_all_models()
    model_info = registry.get_all_info_model(model_name)
    lista_excluidos = registry.obtener_excluidos()
    # print(model_info)

    # result = get_user_info_by_id(user_id)
    return templates.TemplateResponse("models/edit_models.html", {
        "request": request,
        "models": models,
        "lista_excluidos": lista_excluidos,
        "data_model": model_info,
        "model_name": model_name,
    })
 
 
@router.post("/change_blocked/{model_name}/edit")
def edit_update_blcok_model(
    request: Request, 
    model_name: str, 
    new_name: str = Form(...),
    set_blocked: bool = Form(...),
    excluded: str = Form(...),  # "true" / "false"
):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    # print(set_blocked)
    # registry = request.app.state.model_manager.registry
    registry = request.app.state.model_manager.registry

    lista_excluidos = registry.obtener_excluidos()

    excluded_bool = excluded.lower() == "true"
    # model_manager = request.app.state.model_manager
    
    is_currently_excluded = model_name in lista_excluidos
    new_name = new_name.strip().lower()
    model_name_norm = model_name.strip().lower()
    
    try:
        # update_role_user(user_id, user_update_role)
        if excluded_bool and not is_currently_excluded:
            request.app.state.model_manager.registry.agregar_excluido(model_name)   # reemplaza por tu función real de registryModel
        elif not excluded_bool and is_currently_excluded:
            request.app.state.model_manager.registry.eliminar_excluido(model_name)

        request.app.state.model_manager.registry.set_blocked(model_name, set_blocked)
        # request.app.state.model_manager.registry.rename_model(model_name, new_name)
        if new_name != model_name_norm:
            request.app.state.model_manager.registry.rename_model(model_name, new_name)
        request.app.state.model_manager.reload()
        return RedirectResponse(url="/models?tab=tabla_models", status_code=303)
    except Exception as e:
        models = request.app.state.model_manager.registry.list_all_models()
        model_info = request.app.state.model_manager.registry.get_all_info_model(model_name)
        return templates.TemplateResponse("models/edit_models.html", {
            "request": request,
            "error": str(e),
            "models": models,
            "data_model": model_info, 
            "model_name": model_name,
    })

@router.post("/change/{model_name}/delete")
def delete_model(request: Request, model_name: str):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    if _is_protected_model(model_name, request):
        return RedirectResponse(url="/403", status_code=303)

    # registry = request.app.state.model_manager.registry

    try:
        # user_cascade_delete(user_id)
        # registry.eliminar_excluido(model_name)
        # app.state.model_manager.registry.delete_model(model_name)

        request.app.state.model_manager.registry.delete_model(model_name, delete_files=True)
        request.app.state.model_manager.reload()

        # response = RedirectResponse(url="/models?tab=tabla_models", status_code=303)
        # response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        # return response
        return RedirectResponse(url="/models?tab=tabla_models", status_code=303)
    except Exception as e:
        return templates.TemplateResponse("models.html", {
            "request": request, "error": str(e), "active_tab": "tabla_models",
        })

