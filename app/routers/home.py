
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
# from app.core.templates import templates, render
from app.core.templates import templates
from app.ml.py3Dmol.view import view_docking_obp_voc
from app.db.crud import (
    count_total_vocs,
    count_total_obps,
    count_data_home
)
from app.ml.registry.model_registry import ModelRegistry

router = APIRouter()
# templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    count_vocs = count_total_vocs()
    count_obps = count_total_obps()
    count_data_h = count_data_home()
    # view_gif = view_docking_obp_voc()

    registry = ModelRegistry()
    cant_models = registry.count_server_models()
    cant_models, count_models = registry.get_models_summary()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            # "view_gif": view_gif,
            "count_vocs": count_vocs,
            "count_obps": count_obps,
            "count_data_h": count_data_h,
            "cant_models": cant_models,
            "xgb_models": count_models['xgb'],
            "lgbm_models": count_models['lgbm'],
        }
    )


# @router.get("/")
# def home(request: Request):
#     return render(request, "index.html")

# app/routers/home.py  (o donde tengas rutas generales)
@router.get("/403")
def forbidden(request: Request):
    return templates.TemplateResponse("403.html", {
        "request": request,
        "user": request.session.get("user")
    })
