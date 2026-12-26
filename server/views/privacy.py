import os

import aiohttp_jinja2
from aiohttp import web
from typing_defs import ViewContext

from site_text import site_doc
from views import get_user_context


@aiohttp_jinja2.template("legal.html")
async def privacy(request: web.Request) -> ViewContext:
    _user, context = await get_user_context(request)

    item = site_doc("privacy", context)
    item_path = os.path.abspath(os.path.join("templates", item))
    if not os.path.exists(item_path):
        raise web.HTTPNotFound()

    context["view_css"] = "faq.css"
    context["legal_doc"] = item
    return context
