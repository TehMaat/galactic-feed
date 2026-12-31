"""Crea l'applicazione: API sotto /api, PWA su tutti gli altri indirizzi."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import ValidationError

from .api import account, admin, ai, articles, auth, editions, folders, fonts, groups, images, interests, invites, oidc, opml, push, sources, stats, suggestions, tags
from .config import VERSION, Settings
from .deps import AppContext
from .feeds.extract import Extractor
from .feeds.fetcher import Fetcher
from .feeds.icons import IconFinder
from .feeds.net import make_client
from .ai import config as ai_config
from .ai.relevance import RelevanceWorker
from .ai.stories import StoryWriter
from .ai.suggestions import Suggestions
from .feeds.scheduler import Scheduler
from .push.notifier import Notifier
from .reading import presets
from .security import same_origin_request
from .i18n import reset_lang, set_lang, t, tk, tr

log = logging.getLogger("galactic_feed")

# File della PWA che il browser deve sempre ricontrollare (gli altri hanno un nome con hash).
NO_CACHE_FILES = {"index.html", "sw.js", "manifest.webmanifest", "registerSW.js"}


def _validation_message(errors: list[dict]) -> str:
    """Trasforma gli errori di validazione in una frase in italiano."""
    for err in errors:
        if err.get("type") == "value_error":
            msg = str(err.get("msg", ""))
            return msg.removeprefix("Value error, ")
    for err in errors:
        field = ".".join(str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path"))
        if field:
            return tk("Il campo «{field}» manca o non è valido.", field=field)
    return tk("I dati inviati non sono validi.")


# Politica dei contenuti: la PWA carica solo risorse del proprio server. Lo stile inline serve a
# Svelte (le sue regole di stile sono attributi style); gli script sono solo file dello stesso server.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:;"
    " font-src 'self' data:; connect-src 'self'; manifest-src 'self'; worker-src 'self'; object-src 'none';"
    " base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)


def _request_origin(request: Request) -> str:
    # Solo l'header Host, che il browser non può falsificare da un'altra pagina. Il controllo
    # confronta anche con PUBLIC_URL, quindi non serve leggere X-Forwarded-Host.
    host = request.headers.get("host", "")
    return f"{request.url.scheme}://{host}"


class DataDirError(RuntimeError):
    pass


def check_data_dir(path: Path) -> None:
    """La cartella dei dati deve esistere ed essere scrivibile: altrimenti un messaggio chiaro."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        writable = os.access(path, os.W_OK | os.X_OK)
    except OSError:
        writable = False
    if writable:
        return
    uid = os.getuid() if hasattr(os, "getuid") else "?"
    gid = os.getgid() if hasattr(os, "getgid") else "?"
    message = (
        f"La cartella dei dati {path} non è scrivibile dall'utente del server (uid {uid}). "
        f"Se nel container hai montato una cartella del computer, rendila sua con: "
        f"sudo chown -R {uid}:{gid} <cartella>. Oppure usa un volume Docker, come in docker-compose.yml."
    )
    log.error(message)
    raise DataDirError(message)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    ctx = AppContext(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        check_data_dir(settings.data_dir)
        ctx.db.init()
        ctx.load_secret()
        with ctx.db.session() as conn:
            no_users = conn.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None
            # Gruppi di parole pronti forniti con l'app (solo quelli che mancano).
            presets.seed(conn)
            # La chiave dell'AI salvata in chiaro dalle versioni precedenti viene cifrata.
            if ai_config.encrypt_stored_key(conn, ctx.secret):
                log.info("Chiave dell'AI cifrata con secret.key")
        ctx.refresh_setup_code(no_users)
        ctx.http = make_client(settings, lambda: bool(ctx.instance.get("block_private_networks")))
        ctx.fetcher = Fetcher(ctx)
        ctx.extractor = Extractor(ctx)
        ctx.icons = IconFinder(ctx)
        ctx.relevance = RelevanceWorker(ctx)
        ctx.suggestions = Suggestions(ctx)
        ctx.stories = StoryWriter(ctx)
        ctx.notifier = Notifier(ctx)
        ctx.notifier.start()
        ctx.hooks.edition_ready.append(ctx.notifier.edition_ready)
        ctx.scheduler = Scheduler(ctx)
        if settings.scheduler_enabled:
            ctx.stories.start()
            ctx.scheduler.start()
        log.info("Galactic Feed %s pronto su %s (dati in %s)", VERSION, settings.public_url, settings.data_dir)
        try:
            yield
        finally:
            await ctx.scheduler.stop()
            await ctx.stories.stop()
            await ctx.suggestions.close()
            await ctx.http.aclose()
            await ctx.notifier.close()

    app = FastAPI(
        title="Galactic Feed",
        version=VERSION,
        lifespan=lifespan,
        docs_url="/api/docs" if settings.api_docs else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if settings.api_docs else None,
    )
    app.state.ctx = ctx

    @app.exception_handler(RequestValidationError)
    async def _request_invalid(_: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"detail": tr(_validation_message(exc.errors()))})

    @app.exception_handler(ValidationError)
    async def _model_invalid(_: Request, exc: ValidationError):
        return JSONResponse(status_code=422, content={"detail": tr(_validation_message(exc.errors()))})

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException):
        # I messaggi si scrivono in italiano (tk) e si traducono qui, nella lingua di chi chiede (#116).
        if isinstance(exc.detail, str):
            exc = StarletteHTTPException(exc.status_code, detail=tr(exc.detail), headers=exc.headers)
        return await http_exception_handler(request, exc)

    @app.middleware("http")
    async def _protect(request: Request, call_next):
        if request.url.path.startswith("/api/") and not same_origin_request(
            request.method, request.headers, settings, _request_origin(request)
        ):
            return JSONResponse(
                status_code=403,
                content={"detail": t("Richiesta rifiutata: arriva da un sito diverso da Galactic Feed.")},
            )
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-Frame-Options", "DENY")
        # La documentazione delle API carica i propri script da un altro sito: esclusa dalla politica.
        if not request.url.path.startswith("/api/docs"):
            response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.middleware("http")
    async def _language(request: Request, call_next):
        # La lingua dei testi del server: quella dell'app (X-Lang), oppure il cookie gf_lang per
        # le pagine aperte senza l'app, come il ritorno dal provider OIDC. Il log resta in italiano.
        token = set_lang(request.headers.get("x-lang") or request.cookies.get("gf_lang"))
        try:
            return await call_next(request)
        finally:
            reset_lang(token)

    @app.get("/api/health", tags=["sistema"])
    def health():
        with ctx.db.session() as conn:
            conn.execute("SELECT 1").fetchone()
        return {"status": "ok", "version": VERSION}

    for module in (auth, oidc, invites, account, fonts, stats, admin, folders, sources, opml, ai, articles, editions, interests, groups, tags, images, push, suggestions):
        app.include_router(module.router)
    app.include_router(account.avatars)

    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    def api_not_found(rest: str):
        return JSONResponse(status_code=404, content={"detail": t("Indirizzo dell'API inesistente.")})

    _mount_frontend(app, settings.frontend_dir)
    return app


def _mount_frontend(app: FastAPI, dist: Path) -> None:
    """Serve la PWA compilata. Gli indirizzi che non sono file portano all'app (index.html)."""
    dist = dist.resolve()

    def file_response(path: Path) -> FileResponse:
        rel = path.relative_to(dist).as_posix()
        if rel in NO_CACHE_FILES or rel.startswith("icons/"):
            cache = "no-cache"
        elif rel.startswith("assets/"):
            cache = "public, max-age=31536000, immutable"
        else:
            cache = "public, max-age=3600"
        headers = {"Cache-Control": cache}
        if rel == "sw.js":
            headers["Service-Worker-Allowed"] = "/"
        media = "application/manifest+json" if rel.endswith(".webmanifest") else None
        return FileResponse(path, headers=headers, media_type=media)

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def frontend(path: str):
        index = dist / "index.html"
        if not index.is_file():
            return HTMLResponse(
                "<!doctype html><meta charset=utf-8><title>Galactic Feed</title>"
                "<p>Il server funziona, ma l'interfaccia non è stata compilata. "
                "Le API sono su <a href=/api/docs>/api/docs</a>.</p>",
                status_code=503,
            )
        if path:
            candidate = (dist / path).resolve()
            if candidate.is_relative_to(dist) and candidate.is_file():
                return file_response(candidate)
        return file_response(index)
