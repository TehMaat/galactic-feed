"""Notifiche immediate nell'app Android con Firebase (#101), con i server di Google finti."""

from __future__ import annotations

import asyncio
import json

import httpx
import jwt
import pytest
import respx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.push import fcm

from conftest import invite_user, new_client

PROJECT = "galactic-prova"
SEND = fcm.SEND_URL.format(project=PROJECT)
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PEM = KEY.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()


def services(package=fcm.PACKAGE, project=PROJECT) -> str:
    return json.dumps({
        "project_info": {"project_number": "123456789012", "project_id": project},
        "client": [{
            "client_info": {"mobilesdk_app_id": "1:123456789012:android:abc", "android_client_info": {"package_name": package}},
            "api_key": [{"current_key": "chiave-pubblica-finta"}],
        }],
    })


def account(project=PROJECT, **extra) -> str:
    return json.dumps({
        "type": "service_account", "project_id": project, "client_email": f"invio@{project}.example.org",
        "private_key": PEM, "token_uri": "https://ladro.example/token", **extra,
    })


@pytest.fixture
def google():
    with respx.mock(assert_all_called=False) as mock:
        mock.post(fcm.TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "acc", "expires_in": 3600}))
        yield mock


def _refused(status, code):
    return httpx.Response(status, json={"error": {"status": "X", "details": [{"errorCode": code}]}})


def test_configuration(admin, app, google):
    cfg = admin.get("/api/admin/fcm").json()
    assert cfg["enabled"] is False and cfg["project"] is None and cfg["package"] == "io.github.tehmaat.galacticfeed"
    put = lambda **body: admin.put("/api/admin/fcm", json=body)  # noqa: E731
    assert put(enabled=True).status_code == 422
    assert "non c'è l'app" in put(app=services("org.example.altra")).json()["detail"]
    for bad in ("ciao", "[]", "{}", account()):
        assert put(app=bad).status_code == 422
    for bad in ("ciao", services(), account(private_key="rotta"), account(project="../altro")):
        assert put(key=bad).status_code == 422
    assert put(app=services()).json()["project"] == PROJECT
    assert "progetti diversi" in put(key=account("altro-progetto")).json()["detail"]
    r = put(key=account())
    assert r.json()["account"] == f"invio@{PROJECT}.example.org" and "PRIVATE" not in r.text
    assert put(enabled=True).json()["ready"] is True
    with app.state.ctx.db.session() as conn:
        assert "PRIVATE" not in str([tuple(x) for x in conn.execute("SELECT * FROM app_settings")])

    # Prova: niente parte davvero, e gli errori si leggono.
    sent = google.post(SEND).mock(return_value=httpx.Response(200, json={"name": "x"}))
    assert admin.post("/api/admin/fcm/test").json() == {"ok": True}
    assert json.loads(sent.calls.last.request.content)["validate_only"] is True
    assertion = httpx.QueryParams(google.calls[0].request.content.decode())["assertion"]
    claims = jwt.decode(assertion, KEY.public_key(), algorithms=["RS256"], audience=fcm.TOKEN_URL)
    assert claims["scope"] == fcm.SCOPE
    google.post(SEND).mock(return_value=_refused(403, "PERMISSION_DENIED"))
    assert "PERMISSION_DENIED" in admin.post("/api/admin/fcm/test").json()["detail"]
    google.post(fcm.TOKEN_URL).mock(return_value=httpx.Response(400, json={"error": "invalid_grant"}))
    assert "invalid_grant" in admin.post("/api/admin/fcm/test").json()["detail"]

    # Tolto un file si spegne.
    assert put(key="").json()["enabled"] is False
    assert invite_user(admin, app, "teo").get("/api/admin/fcm").status_code == 403


def test_wakes_the_phone_without_content(admin, app, google):
    notifier = app.state.ctx.notifier
    me = admin.get("/api/auth/state").json()["user"]["id"]
    made = admin.post("/api/push/app").json()

    def check(**body):
        return new_client(app).post("/api/push/app/check", json=body, headers={"Authorization": f"Bearer {made['token']}"}).json()

    sent = google.post(SEND).mock(return_value=httpx.Response(200, json={"name": "x"}))
    notify = lambda: asyncio.run(notifier.send_to_user(me, {"title": "Segreto", "body": "Titolo", "tag": "x"}))  # noqa: E731

    # Spento: niente dati di Firebase al telefono e niente segnali.
    assert check()["fcm"] is None
    notify()
    assert not sent.called

    admin.put("/api/admin/fcm", json={"app": services(), "key": account(), "enabled": True})
    data = check()
    assert data["fcm"] == {"project_id": PROJECT, "sender_id": "123456789012", "app_id": "1:123456789012:android:abc", "api_key": "chiave-pubblica-finta"}
    notify()
    assert not sent.called  # il telefono non ha ancora dato il suo indirizzo
    check(fcm="indirizzo-1")
    assert admin.get("/api/admin/fcm").json()["phones_ready"] == 1
    assert notify()[0] == 1
    message = json.loads(sent.calls.last.request.content)["message"]
    assert message["token"] == "indirizzo-1" and message["data"] == {"check": "1"} and message["android"]["priority"] == "HIGH"
    assert b"Segreto" not in sent.calls.last.request.content and b"Titolo" not in sent.calls.last.request.content
    assert check()["notifications"][0]["title"] == "Segreto"

    # Google non risponde: la notifica resta in coda per il controllo ogni 15 minuti.
    google.post(SEND).mock(side_effect=httpx.ConnectError("giù"))
    assert notify()[0] == 1
    google.post(SEND).mock(return_value=_refused(404, "UNREGISTERED"))
    notify()
    assert admin.get("/api/admin/fcm").json()["phones_ready"] == 0
    assert check()["notifications"]

    # Un altro progetto: gli indirizzi vecchi non valgono più.
    check(fcm="indirizzo-2")
    admin.put("/api/admin/fcm", json={"app": services(project="altro-progetto"), "key": account("altro-progetto")})
    assert admin.get("/api/admin/fcm").json()["phones_ready"] == 0
    admin.put("/api/admin/fcm", json={"enabled": False})
    assert check()["fcm"] is None
