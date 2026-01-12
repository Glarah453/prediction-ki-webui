
# from fastapi import APIRouter, Request, Form
# from fastapi.responses import HTMLResponse
# from fastapi.templating import Jinja2Templates
#
# router = APIRouter()
# templates = Jinja2Templates(directory="app/templates")
#
# @router.get("/", response_class=HTMLResponse)
# def predict_page(request: Request):
#     return templates.TemplateResponse(
#         "predict.html",
#         {"request": request}
#     )
#
# @router.post("/obp_all_covs")
# def predict_obp_all_covs(obp_name: str = Form(...)):
#     return {"prediction": "Ki values for all COVs"}
#
# @router.post("/cov_all_obps")
# def predict_cov_all_obps(cov_name: str = Form(...)):
#     return {"prediction": "Ki values for all OBPs"}



from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.database import SessionLocal
from app.db.models import VOC, Protein
from app.ml.prediction.predictor import KiPredictor
from app.ml.registry.model_registry import ModelRegistry

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")



@router.get("/", response_class=HTMLResponse)
def predict_page(request: Request):
    db: Session = SessionLocal()
    try:
        vocs = db.query(VOC).order_by(VOC.name).all()
        proteins = db.query(Protein).order_by(Protein.name).all()

        registry = ModelRegistry()
        models = registry.list_models()

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "models": models,
                "result": None,
                "error": None
            }
        )
    finally:
        db.close()


@router.post("/", response_class=HTMLResponse)
def predict_submit(
    request: Request,
    voc_id: int = Form(...),
    protein_id: int = Form(...),
    model_name: str = Form(...)
):
    db: Session = SessionLocal()
    try:
        vocs = db.query(VOC).order_by(VOC.name).all()
        proteins = db.query(Protein).order_by(Protein.name).all()

        registry = ModelRegistry()
        models = registry.list_models()

        result = None
        error = None

        try:
            # SOLO XGBOOST habilitado
            if model_name != "xgb_v0":
                raise ValueError("Modelo aún no habilitado (solo XGBoost)")

            # predictor = KiPredictor(db)
            # result = predictor.predict(voc_id, protein_id)

            predictor = KiPredictor(db)
            prediction = predictor.predict(voc_id, protein_id)

            # 🔹 obtener nombres
            # voc = db.query(VOC).get(voc_id)
            # protein = db.query(Protein).get(protein_id)
            voc = db.query(VOC).filter(VOC.id == voc_id).first()
            protein = db.query(Protein).filter(Protein.id == protein_id).first()

            result = {
                "voc_name": voc.name if voc else f"VOC id={voc_id}",
                "protein_name": protein.name if protein else f"Protein id={protein_id}",
                "affinity_log": prediction["affinity_log"],
                "ki_nM": prediction["ki_nM"]
            }
                    
            print("RESULT SENT TO TEMPLATE:", result)

        except Exception as e:
            error = str(e)

        return templates.TemplateResponse(
            "predict.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "models": models,
                "result": result,
                "error": error
            }
        )
    finally:
        db.close()
