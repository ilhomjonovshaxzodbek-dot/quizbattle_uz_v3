from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api import router
from .api_admin import router as admin_router
from .api_app import router as app_router
from .config import get_settings
from .core.errors import ApiError

MAX_BODY_BYTES = 16 * 1024


def create_app() -> FastAPI:
    settings = get_settings()
    # Документацию API отдаём только в dev.
    docs = None if settings.app_env == "prod" else "/docs"
    app = FastAPI(title="Quiz Battle UZ API", version="0.1.0", docs_url=docs,
                  redoc_url=None, openapi_url=None if docs is None else "/openapi.json")

    if settings.cors_origins:  # при одном origin (nginx) CORS не нужен
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                           allow_methods=["GET", "POST", "PATCH", "DELETE"],
                           allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
            return JSONResponse({"error": {"code": "payload_too_large", "message": "Слишком большой запрос"}},
                                status_code=413)
        return await call_next(request)

    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError):
        return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        return JSONResponse({"error": {"code": "validation_error", "message": "Некорректные данные запроса"}},
                            status_code=422)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        return JSONResponse({"error": {"code": "http_error", "message": str(exc.detail)}},
                            status_code=exc.status_code)

    app.include_router(router)
    app.include_router(app_router)
    app.include_router(admin_router)
    return app


app = create_app()
