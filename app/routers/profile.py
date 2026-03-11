from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates


from app.core.dependencies import require_role


# router = APIRouter()
router = APIRouter(dependencies=[Depends(require_role("user", "trainer", "admin"))])


@router.get("/", response_class=HTMLResponse)
def profile_page(request: Request):
    return templates.TemplateResponse(
        "profile.html",
        {"request": request}
    )
