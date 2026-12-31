"""AI: configurazione (amministratore), prova del collegamento, stato e riassunti."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..ai import config, summary
from ..ai.providers import AIError, can_search, complete_json
from ..deps import AppContext, User, current_user, get_ctx, get_db, require_admin
from ..reading import query
from .common import prefs_with_defaults
from ..i18n import current_lang, t, tk, tr

router = APIRouter(prefix="/api", tags=["ai"])


def status_payload(conn: sqlite3.Connection, ctx: AppContext) -> dict:
    cfg = config.load(conn, ctx.secret)
    return {
        "enabled": cfg.enabled,
        "kind": cfg.kind if cfg.enabled else None,
        "label": cfg.label if cfg.enabled else "",
        # Consigli di fonti (#47): se si possono chiedere e se il modello cerca davvero sul web.
        "sources": cfg.enabled and ctx.instance.get("ai_sources", conn),
        "web_search": can_search(cfg),
    }


@router.get("/ai/status")
def ai_status(_: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    return status_payload(conn, ctx)


def admin_payload(conn: sqlite3.Connection, secret: bytes) -> dict:
    cfg = config.load(conn, secret)
    last_error = config.get_setting(conn, config.PREFIX + "last_error") or None
    return {
        "provider": cfg.provider,
        "base_url": cfg.base_url,
        "model": cfg.model,
        "has_key": bool(cfg.api_key),
        "daily_limit": cfg.daily_limit,
        "enabled": cfg.enabled,
        "usage_today": config.usage_today(conn),
        "last_error": tr(last_error),
        "providers": {
            k: {"kind": v["kind"], "label": v["label"], "base_url": v["base_url"], "model": v["model"], "needs_key": v["needs_key"]}
            for k, v in config.PROVIDERS.items()
        },
    }


@router.get("/admin/ai")
def get_ai_config(_: User = Depends(require_admin), conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    return admin_payload(conn, ctx.secret)


class AIConfigBody(BaseModel):
    provider: str = ""
    base_url: str = ""
    model: str = Field(default="", max_length=120)
    # None: la chiave resta quella salvata. "": si cancella.
    api_key: str | None = Field(default=None, max_length=400)
    daily_limit: int = Field(default=config.DEFAULT_DAILY_LIMIT, ge=1, le=100000)

    @field_validator("provider")
    @classmethod
    def _provider(cls, v: str) -> str:
        if v and v not in config.PROVIDERS:
            raise ValueError(tk("Fornitore AI sconosciuto."))
        return v

    @field_validator("base_url")
    @classmethod
    def _url(cls, v: str) -> str:
        v = (v or "").strip()
        if v and not v.startswith(("http://", "https://")):
            raise ValueError(tk("L'indirizzo deve iniziare con http:// o https://."))
        return v.rstrip("/")


@router.put("/admin/ai")
def put_ai_config(
    body: AIConfigBody,
    _: User = Depends(require_admin),
    conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    current = config.load(conn, ctx.secret)
    defaults = config.PROVIDERS.get(body.provider, {})
    cfg = config.AIConfig(
        provider=body.provider,
        base_url=body.base_url or defaults.get("base_url", ""),
        model=body.model.strip() or defaults.get("model", ""),
        api_key=current.api_key if body.api_key is None else body.api_key.strip(),
        daily_limit=body.daily_limit,
    )
    if body.provider == "ollama" and body.api_key is None:
        cfg.api_key = ""
    config.save(conn, cfg, ctx.secret)
    config.set_error(conn, None)
    if ctx.relevance:
        ctx.relevance.paused_until = 0
    if ctx.scheduler:
        ctx.scheduler.wake()
    return admin_payload(conn, ctx.secret)


@router.post("/admin/ai/test")
async def test_ai(_: User = Depends(require_admin), ctx: AppContext = Depends(get_ctx)):
    with ctx.db.session() as conn:
        cfg = config.load(conn, ctx.secret)
    if not cfg.enabled:
        raise HTTPException(status_code=422, detail=tk("Completa la configurazione: fornitore, modello e chiave se serve."))
    schema = {
        "type": "object",
        "properties": {"risposta": {"type": "string"}},
        "required": ["risposta"],
        "additionalProperties": False,
    }
    try:
        result = await complete_json(cfg, "Rispondi solo con il JSON richiesto.", 'Scrivi «ok» nel campo "risposta".', schema, max_tokens=2000)
    except AIError as exc:
        with ctx.db.session() as conn:
            config.set_error(conn, exc.message)
        raise HTTPException(status_code=502, detail=exc.message)
    with ctx.db.session() as conn:
        config.record_usage(conn, result.usage.input_tokens, result.usage.output_tokens)
        config.set_error(conn, None)
    return {"ok": True, "model": result.model, "message": t("Il modello {model} risponde.", model=result.model)}


@router.post("/articles/{article_id}/summary")
async def article_summary(article_id: int, user: User = Depends(current_user), ctx: AppContext = Depends(get_ctx)):
    with ctx.db.session() as conn:
        if not query.is_visible(conn, user.id, article_id):
            raise HTTPException(status_code=404, detail=tk("Articolo non trovato."))
        # Nella lingua in cui si legge (#146): quella della richiesta.
        points = summary.cached(conn, article_id, current_lang())
        if points:
            return {"points": points}
        if not prefs_with_defaults(user.prefs)["summaries"]:
            raise HTTPException(status_code=422, detail=tk("I riassunti automatici sono spenti negli Interessi."))
        row = conn.execute("SELECT video_id, word_count FROM articles WHERE id = ?", (article_id,)).fetchone()
        if not summary.eligible(row):
            raise HTTPException(status_code=422, detail=tk("L'articolo è troppo breve per un riassunto."))
    try:
        return {"points": await summary.summarize(ctx, article_id, current_lang())}
    except AIError as exc:
        raise HTTPException(status_code=503, detail=exc.message)
