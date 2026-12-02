import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ai.mock_provider import MockProvider
from app.ai.ollama_service import OllamaProvider
from app.ai.orchestrator import AIOrchestrator
from app.ai.qwen_service import QwenProvider
from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.database import create_client, init_indexes
from app.core.logging import setup_logging
from app.repositories import PlatformSettings
from app.services import auth_service, generation_service, usage_service

log = logging.getLogger("reqai")


def create_app(settings: Settings | None = None, db=None, provider=None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging()
    if settings.is_production and settings.jwt_secret in ("change-me", "", "replace-with-a-long-random-string"):
        raise RuntimeError("Refusing to start in production with the default JWT_SECRET")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        client = None
        if db is None:
            client = create_client(settings)
            app.state.db = client[settings.mongodb_db]
            try:
                await client.admin.command("ping")
                log.info("Connected to MongoDB at %s", settings.mongodb_uri)
            except Exception as exc:  # noqa: BLE001
                log.error("MongoDB is not reachable (%s). Start MongoDB, then restart the API.", exc)
            await init_indexes(app.state.db)
        await auth_service.seed_admin(app.state.db, settings)
        await generation_service.mark_orphans_failed(app.state.db)
        saved = await PlatformSettings(app.state.db).get_all()
        app.state.orchestrator.overrides = {k: saved[k] for k in ("ai_max_new_tokens_json", "ai_temperature_json", "ai_max_new_tokens_chat", "ai_temperature_chat") if k in saved}
        warm = None
        if settings.ai_preload and app.state.orchestrator.provider.name != "mock":
            async def preload():
                try:
                    await app.state.orchestrator.startup()
                except Exception as exc:  # noqa: BLE001 - API stays up; AI endpoints report the problem
                    log.error("AI provider preload failed: %s", exc)

            warm = asyncio.create_task(preload())
        yield
        if warm:
            warm.cancel()
        if client is not None:
            await client.close()

    app = FastAPI(title=f"{settings.app_name} API", version="1.0.0", lifespan=lifespan, docs_url=None if settings.is_production else "/docs", redoc_url=None)
    app.state.settings = settings
    app.state.rate_limit_enabled = True
    if db is not None:
        app.state.db = db
    if provider is not None:
        prov = provider
    elif settings.ai_provider == "mock":
        prov = MockProvider()
    elif settings.ai_provider == "qwen":
        prov = QwenProvider(settings)
    elif settings.ai_provider == "ollama":
        prov = OllamaProvider(settings)
    else:
        raise RuntimeError(f"Unsupported AI_PROVIDER '{settings.ai_provider}'. Choose ollama, qwen, or mock.")
    app.state.orchestrator = AIOrchestrator(prov, settings)

    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=False, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        return resp

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        msgs = [f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg']}" for e in exc.errors()[:5]]
        return JSONResponse(status_code=422, content={"detail": "; ".join(msgs) or "Invalid request"})

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        try:
            await usage_service.log_error(app.state.db, f"{request.method} {request.url.path}", f"{type(exc).__name__}: {exc}")
        except Exception:  # noqa: BLE001
            pass
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    @app.get("/health", tags=["health"])
    async def health():
        h = app.state.orchestrator.health()
        return {"status": "ok", "ai": {"provider": h.get("provider"), "loaded": h.get("loaded")}}

    app.include_router(api_router, prefix=settings.api_prefix)
    return app


app = create_app()  # `uvicorn app.main:app`
