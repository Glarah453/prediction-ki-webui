
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
# from app.routers import home, dataset, models, train, predict, new_protein
from app.core.config import config
from app.ml.registry.model_manager import ModelManager
from app.routers import home, search, dataset, models, train, predict, tasks
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

app = FastAPI(
    title="Ki Prediction Platform",
    debug=config.DEBUG,
    # version=config.api_version
)

@app.on_event("startup")
def startup_event():
    print("🚀 Inicializando ModelManager...")
    app.state.model_manager = ModelManager()
    print("✅ ModelManager listo")


app.add_middleware(
    SessionMiddleware,
    secret_key="super-secret-key-ranking-ki"
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(home.router)
app.include_router(search.router, prefix="/search")
app.include_router(dataset.router, prefix="/dataset")
app.include_router(models.router, prefix="/models")
app.include_router(train.router, prefix="/train")
app.include_router(predict.router, prefix="/predict")
app.include_router(tasks.router, prefix="/tasks")
# app.include_router(new_protein.router, prefix="/new-protein")
