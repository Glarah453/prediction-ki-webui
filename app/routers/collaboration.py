from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates


from app.core.mail import send_verification_email, send_reset_email
from app.db.crud import (
    get_user_info_by_id,
)
router = APIRouter()



@router.get("/", response_class=HTMLResponse)
def auth_page(request: Request, next: str = "/"):

    user = request.session.get("user")

    user_id = user["id"]

    result = get_user_info_by_id(user_id)
    return templates.TemplateResponse("collaboration.html", {
        "request": request,
        "data_user": result,
        "next": next
    })


router.post("/send-collaboration")
async def handle_collaboration(
    request: Request,
    target_professor: str = Form(...),
    email: str = Form(...),
    subject: str = Form(...),
    content: str = Form(...)
):
    user = request.session.get("user")
    sender_email = user.get("email") if user else "Usuario no identificado"
    
    # Aquí puedes añadir lógica para validar los correos de los profes
    await send_collaboration_email(target_professor, sender_email, email, subject, content)
    
    # Redirigir con un mensaje de éxito (puedes usar flash messages si los tienes configurados)
    return RedirectResponse(url="/collaboration?success=true", status_code=303)
