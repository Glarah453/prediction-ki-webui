import os
import re
import cloudinary
import cloudinary.uploader
from fastapi import UploadFile, HTTPException
 
cloudinary.config(
    cloud_name = os.environ["CLOUDINARY_CLOUD_NAME"],
    api_key    = os.environ["CLOUDINARY_API_KEY"],
    api_secret = os.environ["CLOUDINARY_API_SECRET"],
    secure     = True,
)
 
ALLOWED_TYPES  = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_SIZE_BYTES = 5 * 1024 * 1024   # 5 MB
 
 
async def upload_news_image(file: UploadFile) -> str:
    """
    Sube imagen a Cloudinary en carpeta 'news/'.
    Retorna la URL pública https lista para guardar en cover_image.
    """
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Tipo no permitido: {file.content_type}. Solo JPG, PNG, WebP o GIF.",
        )
 
    content = await file.read()
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="La imagen supera el límite de 5 MB.")
 
    try:
        result = cloudinary.uploader.upload(
            content,
            folder         = "news",
            resource_type  = "image",
            overwrite      = False,
            transformation = [
                {"width": 1200, "crop": "limit"},
                {"quality": "auto"},
                {"fetch_format": "auto"},
            ],
        )
        return result["secure_url"]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al subir imagen: {str(e)}")
 
 
def delete_news_image(image_url: str) -> None:
    """
    Elimina una imagen de Cloudinary usando su URL.
    Falla silenciosamente para no bloquear el borrado de la noticia.
 
    Extrae el public_id desde la URL:
      https://res.cloudinary.com/cloud/image/upload/v123/news/abc.jpg
      → public_id = "news/abc"
    """
    if not image_url or "cloudinary.com" not in image_url:
        return   # URL externa o vacía → no tocar
 
    try:
        match = re.search(r"/upload/(?:v\d+/)?(.+)\.[a-zA-Z]+$", image_url)
        if match:
            cloudinary.uploader.destroy(match.group(1), resource_type="image")
    except Exception:
        pass   # nunca romper el flujo principal por un error de storage
 
