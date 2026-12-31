"""Notifiche immediate nell'app Android con Firebase Cloud Messaging (issue #101).

Senza, il telefono controlla da solo ogni 15 minuti (#99). Con FCM il server gli manda un segnale
vuoto e lui fa subito lo stesso controllo: Google vede che il telefono è stato svegliato e quando,
mai cosa dice la notifica. Il controllo ogni 15 minuti resta, per i segnali che si perdono.

Il progetto Firebase è di chi gestisce il server: l'amministratore carica nel pannello i due file
di Firebase (google-services.json e la chiave dell'account di servizio). L'APK non ne contiene
nessuno: riceve dal server i dati pubblici del progetto, così lo stesso APK va bene per tutti.
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import time
from dataclasses import dataclass, field

import httpx
import jwt

from .. import secretbox
from ..db import get_setting, set_setting
from ..i18n import tk

log = logging.getLogger("galactic_feed.fcm")

PACKAGE = "io.github.tehmaat.galacticfeed"
# Sempre questi due: gli indirizzi scritti nel file della chiave non si usano.
TOKEN_URL = "https://oauth2.googleapis.com/token"
SEND_URL = "https://fcm.googleapis.com/v1/projects/{project}/messages:send"
SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
TTL = "3600s"  # un segnale più vecchio non serve: nel frattempo il telefono ha già controllato
PROJECT = re.compile(r"[a-z0-9][a-z0-9:.-]{2,80}")
MAX_FILE = 20_000


class FCMError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


@dataclass
class FCMConfig:
    enabled: bool = False
    app: dict = field(default_factory=dict)  # i dati pubblici del progetto, per il telefono
    key: dict = field(default_factory=dict)  # la chiave dell'account di servizio

    @property
    def ready(self) -> bool:
        return self.enabled and bool(self.app) and bool(self.key)


def _json(raw: str) -> dict:
    try:
        data = json.loads(raw or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def load(conn: sqlite3.Connection, secret: bytes) -> FCMConfig:
    return FCMConfig(
        enabled=get_setting(conn, "fcm.enabled", "0") == "1",
        app=_json(get_setting(conn, "fcm.app", "")),
        key=_json(secretbox.decrypt(secret, get_setting(conn, "fcm.key", "") or "")),
    )


def save(conn: sqlite3.Connection, cfg: FCMConfig, secret: bytes) -> None:
    with conn:
        set_setting(conn, "fcm.enabled", "1" if cfg.enabled else "0")
        set_setting(conn, "fcm.app", json.dumps(cfg.app) if cfg.app else "")
        set_setting(conn, "fcm.key", secretbox.encrypt(secret, json.dumps(cfg.key)) if cfg.key else "")


def parse_app(text: str) -> dict:
    """I dati per il telefono da google-services.json: solo quelli che servono, tutti pubblici."""
    data = _json(text)
    try:
        info = data["project_info"]
        client = next(
            c for c in data["client"] if c["client_info"]["android_client_info"]["package_name"] == PACKAGE
        )
        out = {
            "project_id": str(info["project_id"]),
            "sender_id": str(info["project_number"]),
            "app_id": str(client["client_info"]["mobilesdk_app_id"]),
            "api_key": str(client["api_key"][0]["current_key"]),
        }
    except StopIteration:
        raise FCMError(tk("In questo google-services.json non c'è l'app «{package}»: aggiungila al progetto Firebase e scarica di nuovo il file.", package=PACKAGE))
    except (KeyError, IndexError, TypeError):
        raise FCMError(tk("Questo file non è un google-services.json valido."))
    if not all(out.values()) or not PROJECT.fullmatch(out["project_id"]):
        raise FCMError(tk("Questo file non è un google-services.json valido."))
    return out


def parse_key(text: str) -> dict:
    """La chiave dell'account di servizio, dopo aver provato a firmare."""
    data = _json(text)
    if data.get("type") != "service_account":
        raise FCMError(tk("Questo file non è la chiave di un account di servizio."))
    key = {k: str(data.get(k) or "") for k in ("project_id", "client_email", "private_key")}
    try:
        if not PROJECT.fullmatch(key["project_id"]) or not key["client_email"]:
            raise ValueError
        _assertion(key)
    except Exception:
        raise FCMError(tk("Questo file non è la chiave di un account di servizio."))
    return key


def _assertion(key: dict) -> str:
    ts = int(time.time())
    claims = {"iss": key["client_email"], "scope": SCOPE, "aud": TOKEN_URL, "iat": ts, "exp": ts + 3600}
    return jwt.encode(claims, key["private_key"], algorithm="RS256")


class Fcm:
    """Manda i segnali. Un errore non blocca niente: il telefono controlla comunque da solo."""

    def __init__(self, ctx, client: httpx.AsyncClient):
        self.ctx = ctx
        self.client = client
        self._access: tuple[str, str, float] | None = None  # account, token, scadenza

    def config(self) -> FCMConfig:
        with self.ctx.db.session() as conn:
            return load(conn, self.ctx.secret)

    def forget(self) -> None:
        self._access = None

    async def _token(self, key: dict) -> str:
        account = key["client_email"]
        if self._access and self._access[0] == account and self._access[2] > time.time() + 60:
            return self._access[1]
        try:
            res = await self.client.post(
                TOKEN_URL, data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": _assertion(key)}
            )
        except httpx.HTTPError:
            raise FCMError(tk("I server di Google non rispondono: controlla che il server possa raggiungere Internet."))
        data = _json(res.text)
        if res.status_code != 200 or not data.get("access_token"):
            raise FCMError(tk("Google ha rifiutato la chiave dell'account di servizio ({reason}).", reason=data.get("error") or res.status_code))
        self._access = (account, data["access_token"], time.time() + int(data.get("expires_in") or 3600))
        return self._access[1]

    async def _send(self, cfg: FCMConfig, message: dict, validate_only: bool = False) -> httpx.Response:
        token = await self._token(cfg.key)
        try:
            res = await self.client.post(
                SEND_URL.format(project=cfg.app["project_id"]),
                headers={"Authorization": f"Bearer {token}"},
                json={"message": message, "validate_only": validate_only},
            )
        except httpx.HTTPError:
            raise FCMError(tk("I server di Google non rispondono: controlla che il server possa raggiungere Internet."))
        if res.status_code == 401:
            self.forget()
        return res

    async def test(self, cfg: FCMConfig) -> None:
        """Prova chiave e progetto senza mandare niente a nessuno."""
        self.forget()
        res = await self._send(cfg, {"topic": "prova", "data": {"check": "1"}}, validate_only=True)
        if res.status_code != 200:
            raise FCMError(tk("Firebase ha risposto con un errore ({reason}).", reason=_reason(res)))

    async def wake(self, user_id: int) -> int:
        """Sveglia i telefoni dell'utente. Restituisce quanti segnali sono partiti."""
        cfg = self.config()
        if not cfg.ready:
            return 0
        with self.ctx.db.session() as conn:
            phones = conn.execute("SELECT id, fcm_token FROM app_devices WHERE user_id = ? AND fcm_token != ''", (user_id,)).fetchall()
        sent = 0
        for phone in phones:
            message = {
                "token": phone["fcm_token"],
                "data": {"check": "1"},
                "android": {"priority": "HIGH", "ttl": TTL, "collapse_key": "check"},
            }
            try:
                res = await self._send(cfg, message)
            except FCMError as exc:
                log.warning("Segnale a Firebase non riuscito: %s", exc.message)
                break
            if res.status_code == 200:
                sent += 1
                continue
            reason = _reason(res)
            if reason in ("UNREGISTERED", "SENDER_ID_MISMATCH"):
                # App tolta o progetto cambiato: il telefono manderà un indirizzo nuovo al prossimo controllo.
                with self.ctx.db.session() as conn, conn:
                    conn.execute("UPDATE app_devices SET fcm_token = '' WHERE id = ? AND fcm_token = ?", (phone["id"], phone["fcm_token"]))
            else:
                log.warning("Firebase non ha accettato il segnale: %s", reason)
        return sent


def _reason(res: httpx.Response) -> str:
    error = _json(res.text).get("error")
    if isinstance(error, dict):
        for detail in error.get("details") or []:
            if isinstance(detail, dict) and detail.get("errorCode"):
                return str(detail["errorCode"])
        return str(error.get("status") or res.status_code)
    return str(res.status_code)
