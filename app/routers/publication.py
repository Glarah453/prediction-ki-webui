from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates


from app.core.dependencies import require_role
from app.db.crud import (
    get_user_info_by_id,
)

# router = APIRouter()
router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def publication_page(request: Request):

    # user = request.session.get("user")
    #
    # user_id = user["id"]
    #
    # result = get_user_info_by_id(user_id)
    
    return templates.TemplateResponse(
        "publication.html",
        {
            "request": request,
            # "data_user": result,
        }
    )
