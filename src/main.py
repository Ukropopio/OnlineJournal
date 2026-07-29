from typing_extensions import Annotated

from fastapi import FastAPI, Request, HTTPException, Depends, status
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from sqlalchemy.orm import Session
from sqlalchemy import select
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.database import get_db, Base, engine
from src.article.schemas import ArticleCreate, ArticleResponse
from src.auth.router import router as user_router
from src.article.router import router as article_router



Base.metadata.create_all(bind=engine)

app = FastAPI()

app.mount("/static", StaticFiles(directory = "../static"), name="static")

#app.mount("/media", StaticFiles(directory="../media"), name = "media")

templates = Jinja2Templates(directory = "../templates")

@app.get("/", include_in_schema = True, name = "home")
def home(request: Request):
    return templates.TemplateResponse(request,"home.html")

@app.exception_handler(StarletteHTTPException)
async def general_http_exception_handler(
    request: Request,
    exception: StarletteHTTPException,
):
    if request.url.path.startswith("/api"):
        return await http_exception_handler(request, exception)

    message = (
        exception.detail
        or "An error occurred. Please check your request and try again."
    )

    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exception: RequestValidationError,
):
    if request.url.path.startswith("/api"):
        return await request_validation_exception_handler(request, exception)

    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request. Please check your input and try again.",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


app.include_router(article_router)
app.include_router(user_router)