"""Notifiche push: chiave pubblica, iscrizione dei dispositivi, prova."""

from __future__ import annotations

import secrets
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from ..db import now
from ..deps import AppContext, User, current_user, get_ctx, get_db
from ..push.webpush import allowed_endpoint, unb64u
from ..security import token_hash
from .common import user_agent
from ..i18n import t, tk

router = APIRouter(prefix="/api/push", tags=["notifiche"])

MAX_DEVICES = 20


@router.get("/key")
def public_key(_: User = Depends(current_user), ctx: AppContext = Depends(get_ctx)):
    return {"public_key": ctx.notifier.vapid.public_key}


class Keys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class NewSubscription(BaseModel):
    endpoint: str = Field(max_length=1000)
    keys: Keys


class EndpointBody(BaseModel):
    endpoint: str = Field(max_length=1000)


class TestBody(BaseModel):
    endpoint: str | None = Field(default=None, max_length=1000)
    device: int | None = None  # un telefono con l'app Android


class CheckBody(BaseModel):
    after: int = Field(default=0, ge=0)
    fcm: str | None = Field(default=None, max_length=1000)  # l'indirizzo del telefono in Firebase (#101)


def _devices(conn: sqlite3.Connection, user_id: int) -> int:
    return conn.execute(
        "SELECT (SELECT COUNT(*) FROM push_subscriptions WHERE user_id = ?) + (SELECT COUNT(*) FROM app_devices WHERE user_id = ?)",
        (user_id, user_id),
    ).fetchone()[0]


@router.get("/subscriptions")
def subscriptions(user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    return {"devices": _devices(conn, user.id)}


@router.post("/subscriptions", status_code=201)
def subscribe(body: NewSubscription, request: Request, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    if not allowed_endpoint(body.endpoint):
        raise HTTPException(status_code=422, detail=tk("Il servizio di notifiche di questo browser non è supportato."))
    try:
        ok = len(unb64u(body.keys.p256dh)) == 65 and len(unb64u(body.keys.auth)) == 16
    except ValueError:
        ok = False
    if not ok:
        raise HTTPException(status_code=422, detail=tk("Chiavi di iscrizione non valide."))
    with conn:
        # Lo stesso dispositivo può passare a un altro account: l'iscrizione segue chi è entrato.
        conn.execute(
            "INSERT INTO push_subscriptions (user_id, endpoint, p256dh, auth, user_agent, created_at) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT (endpoint) DO UPDATE SET user_id = excluded.user_id, p256dh = excluded.p256dh,"
            " auth = excluded.auth, user_agent = excluded.user_agent, failures = 0",
            (user.id, body.endpoint, body.keys.p256dh, body.keys.auth, user_agent(request)[:300], now()),
        )
        conn.execute(
            "DELETE FROM push_subscriptions WHERE user_id = ? AND id NOT IN"
            " (SELECT id FROM push_subscriptions WHERE user_id = ? ORDER BY created_at DESC LIMIT ?)",
            (user.id, user.id, MAX_DEVICES),
        )
    return {"devices": _devices(conn, user.id)}


@router.delete("/subscriptions")
def unsubscribe(body: EndpointBody, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    with conn:
        conn.execute("DELETE FROM push_subscriptions WHERE user_id = ? AND endpoint = ?", (user.id, body.endpoint))
    return {"devices": _devices(conn, user.id)}


@router.post("/test")
async def test(
    body: TestBody | None = None, user: User = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx),
):
    data = {"title": "Galactic Feed", "body": t("Le notifiche funzionano su questo dispositivo."), "url": "/"}
    if body and body.device is not None:
        # L'app Android la ritira subito dopo, con lo stesso controllo che fa da sola ogni 15 minuti.
        with conn:
            sent = ctx.notifier.enqueue(conn, user.id, data, device=body.device)
        if not sent:
            raise HTTPException(status_code=404, detail=tk("Questo dispositivo non risulta iscritto: spegni e riaccendi le notifiche."))
        return {"sent": sent}
    # Con l'endpoint la prova va solo al dispositivo da cui la si chiede: così un errore di
    # questo dispositivo non resta nascosto dal successo di un altro.
    # Senza tag: ogni prova è una notifica nuova, anche se la precedente è ancora nel centro notifiche.
    endpoint = body.endpoint if body else None
    sent, errors = await ctx.notifier.send_to_user(
        user.id,
        data,
        endpoint=endpoint,
    )
    if not sent:
        if errors:
            raise HTTPException(status_code=502, detail=errors[0])
        detail = tk("Questo dispositivo non risulta iscritto: spegni e riaccendi le notifiche.") if endpoint else tk("Nessun dispositivo iscritto alle notifiche.")
        raise HTTPException(status_code=404, detail=detail)
    return {"sent": sent}


# ---------- App Android (#99) ----------
# L'app non usa il Web Push: ogni 15 minuti chiede da sola le sue notifiche, con un token che vale solo per questo.


@router.post("/app", status_code=201)
def add_app(request: Request, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    """Registra questo telefono. Il token si vede solo adesso: l'app lo tiene per i controlli in background."""
    token, ts = secrets.token_urlsafe(32), now()
    with conn:
        cur = conn.execute(
            "INSERT INTO app_devices (user_id, token_hash, user_agent, created_at, last_seen_at) VALUES (?, ?, ?, ?, ?)",
            (user.id, token_hash(token), user_agent(request)[:300], ts, ts),
        )
        conn.execute(
            "DELETE FROM app_devices WHERE user_id = ? AND id NOT IN"
            " (SELECT id FROM app_devices WHERE user_id = ? ORDER BY last_seen_at DESC, id DESC LIMIT ?)",
            (user.id, user.id, MAX_DEVICES),
        )
    return {"id": cur.lastrowid, "token": token}


@router.get("/app/{device_id}")
def get_app(device_id: int, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    """Il server conosce ancora questo telefono? (L'app lo chiede aprendo le Impostazioni.)"""
    row = conn.execute("SELECT 1 FROM app_devices WHERE id = ? AND user_id = ?", (device_id, user.id)).fetchone()
    return {"known": row is not None}


@router.delete("/app/{device_id}")
def remove_app(device_id: int, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    with conn:
        conn.execute("DELETE FROM app_devices WHERE id = ? AND user_id = ?", (device_id, user.id))
    return {"devices": _devices(conn, user.id)}


@router.post("/app/check")
def check_app(
    body: CheckBody, request: Request, response: Response,
    conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx),
):
    """Le notifiche nuove per il telefono, riconosciuto dal suo token e non dalla sessione."""
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    row = None
    if scheme.lower() == "bearer" and token:
        row = conn.execute(
            "SELECT d.id, d.user_id FROM app_devices d JOIN users u ON u.id = d.user_id WHERE d.token_hash = ? AND u.disabled = 0",
            (token_hash(token),),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail=tk("Questo dispositivo non risulta iscritto: spegni e riaccendi le notifiche."))
    response.headers["Cache-Control"] = "no-store"
    return ctx.notifier.collect(conn, row["id"], row["user_id"], body.after, body.fcm)
