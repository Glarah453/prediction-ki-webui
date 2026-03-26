from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates


from app.core.mail import send_collaboration_email
from app.db.crud import (
    get_user_info_by_id,
)
from typing import Optional



router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def collaboration_page(request: Request, success: bool = False, next: str = "/"):

    user = request.session.get("user")

    if user:
        # user_email = user["email"]
        user_id = user["id"]

        result = get_user_info_by_id(user_id)
        return templates.TemplateResponse("collaboration.html", {
            "request": request,
            "data_user": result,
            "success": success,
            "next": next
        })
    
    return templates.TemplateResponse("collaboration.html", {
        "request": request,
        "data_user": None,
        "success": success,
        "next": next
    })


@router.post("/send-collaboration")
async def handle_collaboration(
    request: Request,
    target_professor: str = Form(...),
    email: str = Form(...),
    subject: str = Form(...),
    content: str = Form(...)
):
    # user = request.session.get("user")

    # if user:

    # sender_email = user.get("email") if user else email
    sender_email = email
    
    # Aquí puedes añadir lógica para validar los correos de los profes
    # await send_collaboration_email(target_professor, sender_email, email, subject, content)
    await send_collaboration_email(target_professor, sender_email, subject, content)
    
    # Redirigir con un mensaje de éxito (puedes usar flash messages si los tienes configurados)
    return RedirectResponse(url="/collaboration?success=true", status_code=303)
