from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def train_page(request: Request):
    return templates.TemplateResponse(
        "train.html",
        {"request": request}
    )

@router.post("/run")
def train_model(model_type: str = Form(...)):
    # aquí llamas a XGB o LGBM
    return {"status": "Training started", "model": model_type}

