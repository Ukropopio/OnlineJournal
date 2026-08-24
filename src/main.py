from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.config import settings
from src.auth.router import router as auth_router
from src.article import service as article_service
from src.user import service as user_service
from src.database import Base, engine, DbSession
from src.user.router import router as user_router
from src.article.router import router as article_router, ArticleNotFoundException, UserNotFoundException


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

    await engine.dispose()


app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory = "../static"), name="static")

#app.mount("/media", StaticFiles(directory="../media"), name = "media")

templates = Jinja2Templates(directory = "../templates")


@app.get("/", include_in_schema = True, name = "home")
@app.get("/articles", include_in_schema = True, name = "articles")
async def home(request: Request, db_session:DbSession):
    articles = await article_service.get_articles(
        skip=0,
        limit=settings.articles_per_page,
        db_session=db_session
    )
    return templates.TemplateResponse(
        request,
        "home.html",
        {
            "articles": articles,
            "title": "Home",
            "limit": settings.articles_per_page,
            "has_more":articles.has_more
        },
    )


@app.get("/articles/{article_id}", include_in_schema=False, name="article_page")
async def article_page(
    request: Request,
    article_id: int,
    db_session: DbSession,
):
    article = await article_service.get_article(article_id=article_id, db_session=db_session)
    if not article:
        raise ArticleNotFoundException

    title = article.title[:50]
    return templates.TemplateResponse(
        request,
        "article.html",
        {"article": article, "title": title}
    )



@app.get("/login", include_in_schema=False)
async def login_page(request: Request):
    return templates.TemplateResponse(
        request,
        "login.html",
        {"title": "Login"},
    )


@app.get("/register", include_in_schema=False)
async def register_page(request: Request):
    return templates.TemplateResponse(
        request,
        "register.html",
        {"title": "Register"},
    )


@app.get("/account", include_in_schema=False)
async def account_page(request: Request):
    return templates.TemplateResponse(
        request,
        "account.html",
        {"title": "Account"},
    )


@app.get("/forgot-password", include_in_schema=False)
async def forgot_password_page(request: Request):
    return templates.TemplateResponse(
        request,
        "forgot_password.html",
        {"title": "Forgot Password"},
    )


@app.get("/users/{user_id}/articles", include_in_schema=False, name="user_articles")
async def user_articles_page(
    request: Request,
    user_id: int,
    db_session: DbSession,
):
    user = await user_service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    articles = await user_service.get_user_articles(user_id=user_id, db_session=db_session)
    return templates.TemplateResponse(
        request,
        "user_articles.html",
        {"articles": articles,"user": user, "title": f"{user.username}'s articles"},
    )


@app.exception_handler(StarletteHTTPException)
async def general_http_exc_handler(request: Request, exception: StarletteHTTPException):

    if request.url.path.startswith("/api"):
        await http_exception_handler(request=request,exc=exception)

    msg = (
        exception.detail
        if exception.detail
        else "An error occurred. Check your request and try again"
    )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": msg,
        },
        status_code=exception.status_code
    )


@app.exception_handler(RequestValidationError)
async def validation_exc_handler(request: Request, exception:RequestValidationError):

    if request.url.path.startswith("/api"):
        await request_validation_exception_handler(request=request,exc=exception)


    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT
    )


app.include_router(article_router, prefix="/api/articles",tags=["articles"])
app.include_router(user_router, prefix="/api/users",tags=["users"])
app.include_router(auth_router, prefix="/api/auth",tags=["authorization"])