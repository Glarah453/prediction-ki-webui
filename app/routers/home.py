
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
# from app.core.templates import templates, render
from app.core.templates import templates
from app.ml.py3Dmol.view import view_docking_obp_voc

router = APIRouter()
# templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    view_gif = view_docking_obp_voc()
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "view_gif": view_gif,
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
