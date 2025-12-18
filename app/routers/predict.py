
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def predict_page(request: Request):
    return templates.TemplateResponse(
        "predict.html",
        {"request": request}
    )

@router.post("/obp_all_covs")
def predict_obp_all_covs(obp_name: str = Form(...)):
    return {"prediction": "Ki values for all COVs"}

@router.post("/cov_all_obps")
def predict_cov_all_obps(cov_name: str = Form(...)):
    return {"prediction": "Ki values for all OBPs"}
