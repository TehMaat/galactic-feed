"""Consigli di fonti con l'AI (#47): si avvia una ricerca, si chiede a che punto è, si scarta un consiglio."""

from __future__ import annotations

import json
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..ai import config, suggestions
from ..ai.providers import AIError, can_search
from ..db import iso
from ..deps import AppContext, User, current_user, get_ctx, get_db
from ..i18n import current_lang, tk, tr
from ..reading import presets
from .common import prefs_with_defaults
from .images import proxied_icon

router = APIRouter(prefix="/api/suggestions", tags=["ai"])


class SuggestionBody(BaseModel):
    """Una categoria (un gruppo dell'utente o uno pronto) oppure un argomento scritto."""

    group_id: int | None = None
    preset_id: int | None = None
    text: str = Field(default="", max_length=200)

    @field_validator("text")
    @classmethod
    def _text(cls, v: str) -> str:
        return " ".join((v or "").split())


def _topic(body: SuggestionBody, user: User, conn: sqlite3.Connection) -> suggestions.Topic:
    lang = current_lang()
    english = prefs_with_defaults(user.prefs)["ai_sources_english"]
    if body.group_id is not None:
        row = conn.execute("SELECT id, name FROM word_groups WHERE id = ? AND user_id = ?", (body.group_id, user.id)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=tk("Gruppo non trovato."))
        words = conn.execute("SELECT word FROM word_group_words WHERE group_id = ? ORDER BY id", (row["id"],)).fetchall()
        return suggestions.Topic(row["name"], tuple(w["word"] for w in words), lang, english)
    if body.preset_id is not None:
        row = conn.execute("SELECT * FROM preset_groups WHERE id = ? AND hidden = 0", (body.preset_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=tk("Gruppo non trovato."))
        return suggestions.Topic(presets.display_name(row), tuple(json.loads(row["words"])), lang, english)
    if len(body.text) < 2:
        raise HTTPException(status_code=422, detail=tk("Scegli una categoria o scrivi un argomento."))
    return suggestions.Topic(body.text, (), lang, english)


def _payload(job: suggestions.Job, conn: sqlite3.Connection, ctx: AppContext) -> dict:
    items = suggestions.for_user(conn, job.user_id, job.results) if job.status == "done" else []
    return {
        "id": job.id,
        "status": job.status,
        "checked": job.checked,
        "total": job.total,
        "error": tr(job.error) or None,
        "suggestions": [
            {
                **item,
                "last_published": iso(item["last_published"]),
                "icon": None if item["kind"] == "youtube" else proxied_icon(ctx.secret, f"https://{item['domain']}/favicon.ico"),
            }
            for item in items
        ],
    }


@router.post("", status_code=202)
async def ask(
    body: SuggestionBody, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    """Avvia la ricerca; i risultati si leggono da GET /api/suggestions/{id}."""
    cfg = config.load(conn, ctx.secret)
    if not cfg.enabled:
        raise HTTPException(status_code=422, detail=tk("L'AI non è configurata."))
    if not ctx.instance.get("ai_sources", conn):
        raise HTTPException(status_code=403, detail=tk("L'amministratore non ha acceso i consigli di fonti."))
    try:
        job = ctx.suggestions.start(user.id, _topic(body, user, conn))
    except AIError as exc:
        raise HTTPException(status_code=409, detail=exc.message)
    return {**_payload(job, conn, ctx), "web_search": can_search(cfg)}


@router.get("/{job_id}")
def progress(
    job_id: str, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    job = ctx.suggestions.get(user.id, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=tk("La ricerca si è interrotta: riprova."))
    return _payload(job, conn, ctx)


class DismissBody(BaseModel):
    url: str = Field(min_length=1, max_length=2000)


@router.post("/dismiss")
def dismiss(body: DismissBody, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    """«Non mi interessa»: quel feed non si propone più a questo utente."""
    suggestions.dismiss(conn, user.id, body.url)
    return {"ok": True}
