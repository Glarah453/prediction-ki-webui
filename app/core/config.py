# from pydantic_settings import BaseSettings
# from pydantic import Field
# from typing import List
#
# class Settings(BaseSettings):
#     # Variables de entorno con valores por defecto
#     database_url: str = Field(..., env="DATABASE_URL")
#     # secret_key: str = Field(..., env="SECRET_KEY")
#     # debug: bool = Field(False, env="DEBUG")
#     # api_version: str = Field("v1", env="API_VERSION")
#     # allowed_hosts: List[str] = Field(["localhost"], env="ALLOWED_HOSTS")
#     port: int = Field(8000, env="PORT")
#
#     class Config:
#         env_file = ".env"
#         env_file_encoding = "utf-8"
#         case_sensitive = False
#
# # Instancia global de configuración
# settings = Settings()

import os
from dotenv import load_dotenv

# Cargar variables del archivo .env
load_dotenv()

class Config:
    DATABASE_URL = os.getenv("DATABASE_URL")
    SECRET_KEY = os.getenv("SECRET_KEY", "default_secret")
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    PORT = int(os.getenv("PORT", "8000"))
    ENABLE_TRAINING = os.getenv("ENABLE_TRAINING", "False").lower() == "true"

    # Mail
    MAIL_USERNAME    = os.getenv("MAIL_USERNAME")
    PASSWORD_HASH    = os.getenv("PASSWORD_HASH")
    BREVO_API_KEY    = os.getenv("BREVO_API_KEY")

    MAIL_PASSWORD    = os.getenv("MAIL_PASSWORD")
    MAIL_FROM        = os.getenv("MAIL_FROM")
    MAIL_SERVER      = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT        = int(os.getenv("MAIL_PORT", "587"))

    @staticmethod
    def validate():
        required_vars = [
            "DATABASE_URL", 
            "SECRET_KEY",
            "MAIL_USERNAME",
            "MAIL_USERNAME",
            "MAIL_PASSWORD",
            "MAIL_FROM"
        ]
        missing = [var for var in required_vars if not os.getenv(var)]
        if missing:
            raise ValueError(f"Faltan variables de entorno: {missing}")

# Validar al importar
# Config.validate()

config = Config()
