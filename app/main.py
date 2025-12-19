
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routers import home, dataset, models, train, predict, new_protein
from app.core.config import config

app = FastAPI(
    title="Ki Prediction Platform",
    debug=config.DEBUG,
    # version=config.api_version
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(home.router)
app.include_router(dataset.router, prefix="/dataset")
app.include_router(models.router, prefix="/models")
app.include_router(train.router, prefix="/train")
app.include_router(predict.router, prefix="/predict")
app.include_router(new_protein.router, prefix="/new-protein")
