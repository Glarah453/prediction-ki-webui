
# from fastapi import FastAPI
# from fastapi.staticfiles import StaticFiles
# from starlette.middleware.sessions import SessionMiddleware
# # from app.routers import home, dataset, models, train, predict, new_protein
# from app.core.config import config
# from app.ml.registry.model_manager import ModelManager
# from app.routers import (
#     auth, home, search, dashboard, contribute, collaboration,
#     data, models, news, train, predict, publication, tasks
# )
# import warnings
# warnings.filterwarnings("ignore", category=DeprecationWarning)
# warnings.filterwarnings("ignore")
#
# app = FastAPI(
#     title="Molpai",
#     debug=config.DEBUG,
#     # version=config.api_version
# )
#
# app.add_middleware(
#     SessionMiddleware,
#     secret_key=config.SECRET_KEY,
#     max_age=604800,        # 7 días en segundos (7 * 24 * 60 * 60)
#     https_only=False,      # True en producción con HTTPS
#     same_site="lax"        # protección CSRF básica
# )
#
#
# # @app.on_event("startup")
# # def startup_event():
# #     print("🚀 Inicializando ModelManager...")
# #     app.state.model_manager = ModelManager()
# #     print("✅ ModelManager listo")
#
#
# @app.on_event("startup")
# async def startup_event():
#     try:
#         from app.core.config import Config
#         Config.validate()
#         print("✅ Variables de entorno OK")
#         print("🚀 Inicializando ModelManager...")
#         app.state.model_manager = ModelManager()
#         print("✅ ModelManager listo")
#     except Exception as e:
#         print(f"❌ Error en startup: {e}")
#         import traceback
#         traceback.print_exc() 
#
#
#
# app.mount("/static", StaticFiles(directory="app/static"), name="static")
#
# app.include_router(home.router)
# app.include_router(auth.router, prefix="/auth")
# app.include_router(search.router, prefix="/search")
# app.include_router(contribute.router, prefix="/contribute")
# app.include_router(dashboard.router, prefix="/dashboard")
# app.include_router(data.router, prefix="/data")
# app.include_router(models.router, prefix="/models")
# app.include_router(collaboration.router, prefix="/collaboration")
# app.include_router(news.router, prefix="/news")
# app.include_router(train.router, prefix="/train")
# app.include_router(predict.router, prefix="/predict")
# app.include_router(publication.router, prefix="/publication")
# app.include_router(tasks.router, prefix="/tasks")
# # app.include_router(new_protein.router, prefix="/new-protein")



from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
import warnings
warnings.filterwarnings("ignore")

app = FastAPI(title="Molpai")

app.add_middleware(
    SessionMiddleware,
    secret_key="temporal-secret-key",
    max_age=604800,
    https_only=False,
    same_site="lax"
)

@app.get("/")
def root():
    return {"status": "ok"}
