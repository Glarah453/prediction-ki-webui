
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def new_protein_page(request: Request):
    return templates.TemplateResponse(
        "new_protein.html",
        {"request": request}
    )

@router.post("/predict_all_vocs")
def predict_new_protein_all_vocs(
    protein_name: str = Form(...),
    model_type: str = Form(...)
):
    """
    Aquí luego:
    - cargas features de la proteína nueva
    - cargas VOCs existentes
    - usas XGB o LGBM
    """
    return {
        "protein": protein_name,
        "model": model_type,
        "status": "Predicción realizada para proteína nueva",
        "note": "Modo transferencia de conocimiento"
    }
