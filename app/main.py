
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
# from app.routers import home, dataset, models, train, predict, new_protein
from app.core.config import config
from app.ml.registry.model_manager import ModelManager
from app.routers import auth, home, search, dashboard, dataset, data, models, train, predict, profile, tasks
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore")

app = FastAPI(
    title="Ki Prediction Platform",
    debug=config.DEBUG,
    # version=config.api_version
)

app.add_middleware(
    SessionMiddleware,
    secret_key=config.SECRET_KEY,
    max_age=604800,        # 7 días en segundos (7 * 24 * 60 * 60)
    https_only=False,      # True en producción con HTTPS
    same_site="lax"        # protección CSRF básica
)


@app.on_event("startup")
def startup_event():
    print("🚀 Inicializando ModelManager...")
    app.state.model_manager = ModelManager()
    print("✅ ModelManager listo")




app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(home.router)
app.include_router(auth.router, prefix="/auth")
app.include_router(search.router, prefix="/search")
app.include_router(dataset.router, prefix="/dataset")
app.include_router(dashboard.router, prefix="/dashboard")
app.include_router(data.router, prefix="/data")
app.include_router(models.router, prefix="/models")
app.include_router(train.router, prefix="/train")
app.include_router(predict.router, prefix="/predict")
app.include_router(profile.router, prefix="/profile")
app.include_router(tasks.router, prefix="/tasks")
# app.include_router(new_protein.router, prefix="/new-protein")
