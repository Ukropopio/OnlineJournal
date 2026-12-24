import asyncio
import pathlib
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.article import service as article_service
from src.article.router import ArticleNotFoundException, UserNotFoundException
from src.article.router import router as article_router
from src.auth.router import router as auth_router
from src.config import settings
from src.database import DbSession, engine
from src.schedule.router import router as schedule_router
from src.user import service as user_service
from src.user.router import router as user_router


@asynccontextmanager
async def lifespan(_app: FastAPI):

    yield

    await engine.dispose()


path = pathlib.Path(__file__).resolve().parent.parent

app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory=str(path / "static")), name="static")


templates = Jinja2Templates(directory=str(path / "templates"))


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)

    response.headers["X-Frame-Options"] = "SAMEORIGIN"

    response.headers["X-Content-Type-Options"] = "nosniff"

    if "Referrer-Policy" not in response.headers:
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    if request.url.hostname not in ("localhost", "127.0.0.1"):
        response.headers["Strict-Transport-Security"] = (
            "max-age=63072000; includeSubDomains"
        )

    return response


@app.get("/health", status_code=status.HTTP_200_OK)
def health():
    return {"status": "healthy"}


@app.get("/", include_in_schema=False, name="home")
@app.get("/articles", include_in_schema=False, name="articles")
async def home(request: Request, db_session: DbSession):
    page = await article_service.get_articles(
        skip=0, limit=settings.articles_per_page, db_session=db_session
    )
    return templates.TemplateResponse(
        request,
        "home.html",
        {
            "articles": page.articles,
            "title": "Home",
            "limit": settings.articles_per_page,
            "has_more": page.has_more,
        },
    )


@app.get("/articles/{article_id}", include_in_schema=False, name="article_page")
async def article_page(
    request: Request,
    article_id: int,
    db_session: DbSession,
):
    article = await article_service.get_article(
        article_id=article_id, db_session=db_session, count_view=True
    )
    if not article:
        raise ArticleNotFoundException

    title = article.title[:50]
    return templates.TemplateResponse(
        request, "article.html", {"article": article, "title": title}
    )


@app.get("/schedule", include_in_schema=False, name="schedule_page")
async def schedule_page(request: Request):
    return templates.TemplateResponse(
        request,
        "schedule.html",
        {"title": "Schedule"},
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


@app.get("/reset-password", include_in_schema=False)
async def reset_password_page(request: Request):
    response = templates.TemplateResponse(
        request,
        "reset_password.html",
        {"title": "Reset Password"},
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/users/{user_id}/articles", include_in_schema=False, name="user_articles")
async def user_articles_page(
    request: Request,
    user_id: int,
    db_session: DbSession,
):
    user = await user_service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    page = await user_service.get_user_articles(
        skip=0, limit=settings.articles_per_page, user_id=user_id, db_session=db_session
    )
    return templates.TemplateResponse(
        request,
        "user_articles.html",
        {
            "articles": page.articles,
            "user": user,
            "title": f"{user.username}'s Posts",
            "limit": settings.articles_per_page,
            "has_more": page.has_more,
        },
    )


@app.exception_handler(StarletteHTTPException)
async def general_http_exc_handler(request: Request, exception: StarletteHTTPException):

    if request.url.path.startswith("/api"):
        return await http_exception_handler(request=request, exc=exception)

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
        status_code=exception.status_code,
    )


@app.exception_handler(RequestValidationError)
async def validation_exc_handler(request: Request, exception: RequestValidationError):

    if request.url.path.startswith("/api"):
        return await request_validation_exception_handler(
            request=request, exc=exception
        )

    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


app.include_router(article_router, prefix="/api/articles", tags=["articles"])
app.include_router(user_router, prefix="/api/users", tags=["users"])
app.include_router(auth_router, prefix="/api/auth", tags=["authorization"])
app.include_router(schedule_router, prefix="/api/schedule", tags=["schedule"])

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
