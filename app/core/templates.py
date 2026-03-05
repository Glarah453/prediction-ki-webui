# app/core/templates.py
# from fastapi.templating import Jinja2Templates
# from jinja2 import pass_context
#
# templates = Jinja2Templates(directory="app/templates")
#
# @pass_context
# def get_user(context, request=None):
#     # Usa el request pasado o lo saca del contexto
#     req = request or context.get("request")
#     if not req:
#         return None
#     return req.session.get("user", None)
#
# templates.env.globals["get_user"] = get_user


# app/core/templates.py
from fastapi.templating import Jinja2Templates
from fastapi import Request

class AppTemplates(Jinja2Templates):
    def TemplateResponse(self, name, context, *args, **kwargs):
        request = context.get("request")
        if request and "user" not in context:
            # Verificar que el request tenga scope de session
            if hasattr(request, 'scope') and 'session' in request.scope:
                context["user"] = request.scope['session'].get("user", None)
            else:
                context["user"] = None
        return super().TemplateResponse(name, context, *args, **kwargs)

templates = AppTemplates(directory="app/templates")
