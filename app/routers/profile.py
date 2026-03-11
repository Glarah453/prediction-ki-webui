from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates


from app.core.dependencies import require_role
from app.db.crud import (
    get_user_info_by_id,
)

# router = APIRouter()
router = APIRouter(dependencies=[Depends(require_role("user", "trainer", "admin"))])


@router.get("/", response_class=HTMLResponse)
def profile_page(request: Request):

    user = request.session.get("user")

    user_id = user["id"]

    result = get_user_info_by_id(user_id)
    
    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "data_user": result,
        }
    )
