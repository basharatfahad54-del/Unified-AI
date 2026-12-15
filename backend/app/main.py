from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.core.logging import setup_logging


def create_app() -> FastAPI:
    setup_logging()
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Unified AI Humanizer Backend. "
            "Combines rule-based text humanization, AI-tell analysis, and optional LLM/local-model rewriting."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    for required_origin in (
        "https://frontend-1tyd.vercel.app",
        "https://frontend-1tyd-git-main-fahad-ca9f.vercel.app",
    ):
        if required_origin not in origins:
            origins.append(required_origin)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_origin_regex=settings.cors_allow_origin_regex or None,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)

    @app.get("/", tags=["system"])
    async def root():
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "status": "running",
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()
