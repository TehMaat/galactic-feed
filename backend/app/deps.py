"""Oggetti condivisi dalle API: contesto dell'app, database e utente collegato."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from dataclasses import dataclass, field
from typing import Any, Iterator

from fastapi import Depends, HTTPException, Request

from . import instance
from .config import Settings
from .db import Database, now
from .hooks import Hooks
from .security import SESSION_COOKIE, SESSION_TOUCH_SECONDS, Passwords, RateLimiter, new_setup_code, token_hash
from .i18n import tk

log = logging.getLogger("galactic_feed")

# Quanti codici di primo avvio sbagliati, in tutto, prima di generarne uno nuovo.
SETUP_MAX_FAILURES = 20


class AppContext:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.db = Database(settings.db_path)
        self.passwords = Passwords(settings)
        # Impostazioni dell'istanza scelte dall'amministratore (instance.py).
        self.instance = instance.Instance(settings, self.db)
        # Tentativi sbagliati in 15 minuti. La coppia indirizzo-utente ha il limite più stretto: così
        # chi sbaglia da un indirizzo non blocca il vero proprietario dell'account da un altro.
        self.login_limiter = RateLimiter(max_failures=10, window_seconds=15 * 60)  # coppia e primo avvio
        self.login_ip_limiter = RateLimiter(max_failures=30, window_seconds=15 * 60)  # tutti i nomi da un indirizzo
        self.login_user_limiter = RateLimiter(max_failures=50, window_seconds=15 * 60)  # un nome da molti indirizzi
        self.hooks = Hooks()
        # Creati all'avvio del server (vedi main.lifespan).
        self.http = None
        self.fetcher = None
        self.extractor = None
        self.icons = None  # icone dei siti (feeds/icons.py)
        self.scheduler = None
        self.relevance = None  # filtro AI (ai/relevance.py)
        self.suggestions = None  # consigli di fonti con l'AI (ai/suggestions.py)
        self.stories = None  # pezzi del giornale scritti dall'AI (ai/stories.py)
        self.notifier = None  # notifiche push (push/notifier.py)
        self.secret = b""  # chiave per firmare gli indirizzi delle immagini (data/secret.key)
        self._setup_code: str | None = None
        self._setup_failures = 0
        self._lock = threading.Lock()

    # ---- Codice di primo avvio ----
    def load_secret(self) -> None:
        """Chiave casuale creata al primo avvio e conservata nel volume dei dati."""
        import os
        import secrets as _secrets

        path = self.settings.data_dir / "secret.key"
        if not path.exists():
            path.write_bytes(_secrets.token_bytes(32))
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
        self.secret = path.read_bytes()

    def refresh_setup_code(self, needed: bool) -> None:
        with self._lock:
            self._setup_failures = 0
            self._setup_code = new_setup_code() if needed else None
            code = self._setup_code
        if code:
            log.warning(
                "\n\n  ── Galactic Feed · primo avvio ──\n"
                "  Apri %s e crea l'amministratore.\n"
                "  Codice di primo avvio: %s\n",
                self.settings.public_url,
                code,
            )

    @property
    def setup_code(self) -> str | None:
        return self._setup_code

    def check_setup_code(self, code: str) -> bool:
        # Il codice si scrive senza spazi né trattini, maiuscolo (come è nel log).
        typed = "".join(code.split()).replace("-", "").upper()
        with self._lock:
            ok = self._setup_code is not None and typed == self._setup_code
            if not ok:
                self._setup_failures += 1
                regenerate = self._setup_failures >= SETUP_MAX_FAILURES
            else:
                regenerate = False
        if regenerate:
            log.warning("Troppi codici di primo avvio sbagliati: ne genero uno nuovo.")
            self.refresh_setup_code(True)
        return ok

    def clear_setup_code(self) -> None:
        with self._lock:
            self._setup_code = None


def get_ctx(request: Request) -> AppContext:
    return request.app.state.ctx


def get_db(ctx: AppContext = Depends(get_ctx)) -> Iterator[sqlite3.Connection]:
    conn = ctx.db.connect()
    try:
        yield conn
    finally:
        conn.close()


@dataclass
class User:
    id: int
    username: str
    display_name: str
    is_admin: bool
    prefs: dict[str, Any] = field(default_factory=dict)
    session_id: int | None = None
    created_at: int | None = None
    remember: bool = True  # la sessione in uso è «ricordata»
    avatar_v: int = 0  # 0 = nessuna foto (#76)
    avatar_color: int = 0
    font: dict[str, Any] | None = None  # font caricato (#98): nome, versione, se è variabile


def user_from_row(row: sqlite3.Row, session_id: int | None = None, remember: bool = True) -> User:
    try:
        prefs = json.loads(row["prefs"] or "{}")
    except (TypeError, ValueError):
        prefs = {}
    return User(
        id=row["id"],
        username=row["username"],
        display_name=row["display_name"] or row["username"],
        is_admin=bool(row["is_admin"]),
        prefs=prefs if isinstance(prefs, dict) else {},
        session_id=session_id,
        created_at=row["created_at"],
        remember=remember,
        avatar_v=row["avatar_v"] if "avatar_v" in row.keys() and row["avatar"] is not None else 0,
        avatar_color=row["avatar_color"] if "avatar_color" in row.keys() else 0,
        font={"name": row["font_name"], "v": row["font_v"], "variable": bool(row["font_variable"])}
        if "font_type" in row.keys() and row["font_type"]
        else None,
    )


def load_session_user(request: Request, conn: sqlite3.Connection, ctx: AppContext) -> User | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    ts = now()
    row = conn.execute(
        "SELECT s.id AS sid, s.last_seen_at AS s_seen, s.remember AS s_remember, u.* FROM sessions s"
        " JOIN users u ON u.id = s.user_id"
        " WHERE s.token_hash = ? AND s.expires_at > ? AND u.disabled = 0",
        (token_hash(token), ts),
    ).fetchone()
    if row is None:
        return None
    remember = bool(row["s_remember"])
    lifetime = instance.session_seconds(ctx, remember, conn)
    if ts - row["s_seen"] > min(SESSION_TOUCH_SECONDS, lifetime // 4):
        # Ogni utilizzo sposta in avanti la scadenza: la durata conta dall'ultima volta che si usa l'app.
        with conn:
            conn.execute(
                "UPDATE sessions SET last_seen_at = ?, expires_at = ? WHERE id = ?",
                (ts, ts + lifetime, row["sid"]),
            )
            conn.execute("UPDATE users SET last_seen_at = ? WHERE id = ?", (ts, row["id"]))
    return user_from_row(row, session_id=row["sid"], remember=remember)


def current_user(
    request: Request,
    conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> User:
    user = load_session_user(request, conn, ctx)
    if user is None:
        raise HTTPException(status_code=401, detail=tk("Accesso richiesto: entra con il tuo account."))
    return user


def require_admin(user: User = Depends(current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail=tk("Solo l'amministratore può farlo."))
    return user
