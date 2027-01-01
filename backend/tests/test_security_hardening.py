"""Protezioni di sicurezza: rete interna, schemi dei link, limiti dei tentativi, primo avvio, intestazioni."""

from __future__ import annotations

import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from app import instance
from app.config import Settings
from app.feeds import net
from app.feeds.discovery import discover
from app.feeds.net import FetchError, make_client
from app.feeds.parser import parse_feed
from app.main import create_app
from app.security import new_setup_code
from app.api.images import sign
from conftest import PASSWORD


# ---- Rete interna -----------------------------------------------------------------------------

def test_blocking_private_networks_is_on_by_default():
    assert instance.OPTIONS["block_private_networks"].default is True


def _resolver(monkeypatch, table: dict[str, list[str]]):
    """Sostituisce la risoluzione dei nomi con una tabella; applica lo stesso controllo della rete locale."""

    async def checked(host: str):
        if host not in table:
            raise FetchError("non esiste")
        addresses = table[host]
        if not addresses or any(net._is_private(a) for a in addresses):
            raise FetchError("rete locale")
        return addresses

    monkeypatch.setattr(net, "resolve_public", checked)


def _recording_transport(seen: list):
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.host, request.headers.get("host"), request.extensions.get("sni_hostname")))
        return httpx.Response(200, content=b"ok")

    return httpx.MockTransport(handler)


def test_request_connects_to_the_checked_public_address(monkeypatch):
    _resolver(monkeypatch, {"feed.example.org": ["8.8.8.8"]})
    seen: list = []
    client = make_client(Settings(), block_private=lambda: True, transport=_recording_transport(seen))

    async def go():
        async with client:
            return await client.get("https://feed.example.org/rss.xml")

    assert asyncio.run(go()).status_code == 200
    # Si collega all'IP già controllato, ma l'host e il nome TLS restano quelli del sito.
    assert seen == [("8.8.8.8", "feed.example.org", "feed.example.org")]


def test_a_name_that_resolves_to_a_private_address_is_refused(monkeypatch):
    _resolver(monkeypatch, {"rebind.example.org": ["10.0.0.5"]})
    seen: list = []
    client = make_client(Settings(), block_private=lambda: True, transport=_recording_transport(seen))

    async def go():
        async with client:
            await client.get("http://rebind.example.org/")

    with pytest.raises(FetchError):
        asyncio.run(go())
    assert seen == []


def test_literal_private_address_is_refused(monkeypatch):
    seen: list = []
    client = make_client(Settings(), block_private=lambda: True, transport=_recording_transport(seen))

    async def go():
        async with client:
            await client.get("http://169.254.169.254/latest/meta-data/")

    with pytest.raises(FetchError):
        asyncio.run(go())
    assert seen == []


def test_private_redirect_target_is_refused(monkeypatch):
    _resolver(monkeypatch, {"feed.example.org": ["8.8.8.8"]})

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "8.8.8.8":
            return httpx.Response(302, headers={"location": "http://192.168.1.1/admin"})
        return httpx.Response(200)

    client = make_client(Settings(), block_private=lambda: True, transport=httpx.MockTransport(handler))

    async def go():
        async with client:
            await client.get("https://feed.example.org/")

    with pytest.raises(FetchError):
        asyncio.run(go())


def test_the_site_name_survives_the_check(monkeypatch):
    """Link relativi, redirect e indirizzo finale usano il nome del sito, non l'IP controllato."""
    _resolver(monkeypatch, {"sito.example.org": ["8.8.8.8"]})
    seen: list = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.host, request.headers["host"], request.extensions.get("sni_hostname")))
        if request.url.path == "/":
            return httpx.Response(200, headers={"content-type": "text/html"}, text='<link rel="alternate" type="application/rss+xml" href="/feed.xml">')
        if request.url.path == "/vecchio":
            return httpx.Response(301, headers={"location": "/feed.xml"})
        return httpx.Response(200, headers={"content-type": "application/rss+xml"}, content=FEED)

    client = make_client(Settings(), block_private=lambda: True, transport=httpx.MockTransport(handler))

    async def go():
        async with client:
            found = await discover(client, "https://sito.example.org/")
            return found, await net.fetch(client, "https://sito.example.org/vecchio")

    found, got = asyncio.run(go())
    assert [c.url for c in found] == ["https://sito.example.org/feed.xml"]
    assert got.url == got.permanent_redirect == "https://sito.example.org/feed.xml"
    # Il collegamento resta sempre sull'indirizzo controllato.
    assert set(seen) == {("8.8.8.8", "sito.example.org", "sito.example.org")}


def test_no_check_when_blocking_is_off(monkeypatch):
    seen: list = []
    client = make_client(Settings(), block_private=lambda: False, transport=_recording_transport(seen))

    async def go():
        async with client:
            await client.get("http://127.0.0.1:9/")

    asyncio.run(go())
    assert seen == [("127.0.0.1", "127.0.0.1:9", None)]


# ---- Schemi dei link --------------------------------------------------------------------------

FEED = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title><link>javascript:x()</link>
<item><title>Evil</title><link>javascript:alert(document.domain)</link><description>ciao</description></item>
<item><title>Data</title><link>data:text/html,&lt;script&gt;1&lt;/script&gt;</link><description>x</description></item>
<item><title>Senza link</title><description>testo</description></item>
<item><title>Buono</title><link>https://example.org/a</link><description>ok</description></item>
</channel></rss>"""


def test_feed_links_must_be_web_addresses():
    parsed = parse_feed(FEED, "https://example.org/feed.xml")
    assert parsed.site_url == ""
    assert [e.url for e in parsed.entries] == ["", "", "", "https://example.org/a"]


# ---- Primo avvio ------------------------------------------------------------------------------

def test_setup_code_is_long_and_unambiguous():
    codes = {new_setup_code() for _ in range(200)}
    assert len(codes) == 200
    for code in codes:
        assert len(code) == 10 and not set(code) & set("01IOL")


def test_setup_code_accepts_spaces_dashes_and_lowercase(app):
    ctx = app.state.ctx
    with TestClient(app, base_url="https://feed.example.org") as c:
        code = ctx.setup_code
        typed = f"{code[:5].lower()}-{code[5:]}"
        assert ctx.check_setup_code(typed) is True
        assert ctx.check_setup_code("ZZZZZZZZZZ") is False
        assert c.get("/api/auth/state").json()["setup_needed"] is True


# ---- Limiti dei tentativi ---------------------------------------------------------------------

def _from(app, ip: str) -> TestClient:
    """Un client di prova che arriva da un indirizzo scelto (il TestClient normale ha sempre lo stesso)."""
    return TestClient(app, base_url="https://feed.example.org", client=(ip, 50000))


def _login(client, username: str, password: str = "sbagliata"):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def test_wrong_passwords_from_one_address_do_not_lock_the_account_for_others(admin, app):
    # Un attaccante sbaglia molte volte da un indirizzo: il proprietario, da un altro, entra lo stesso.
    attacker = _from(app, "198.51.100.66")
    for _ in range(12):
        _login(attacker, "anna")
    owner = _from(app, "203.0.113.9")
    assert _login(owner, "anna", password=PASSWORD).status_code == 200


def test_the_same_pair_is_blocked_after_too_many_failures(app, admin):
    client = _from(app, "198.51.100.77")
    for _ in range(10):
        assert _login(client, "anna").status_code == 401
    assert _login(client, "anna").status_code == 429


def test_forwarded_for_is_only_trusted_from_the_configured_proxy():
    # Un client esterno non può scegliere il proprio indirizzo mandando X-Forwarded-For.
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

    seen: dict = {}

    async def inner(scope, receive, send):
        seen["client"] = scope["client"]

    scope = {
        "type": "http", "client": ("203.0.113.50", 1234), "headers": [(b"x-forwarded-for", b"10.9.9.9")],
        "http_version": "1.1", "method": "GET", "path": "/", "scheme": "http", "query_string": b"", "server": None,
    }

    async def noop_send(message):
        pass

    trusted = ProxyHeadersMiddleware(inner, trusted_hosts=["127.0.0.1"])
    asyncio.run(trusted(dict(scope), None, noop_send))
    assert seen["client"][0] == "203.0.113.50"

    # Il reverse proxy sullo stesso host (127.0.0.1) invece è di fiducia: l'indirizzo è quello reale.
    local = ProxyHeadersMiddleware(inner, trusted_hosts=["127.0.0.1"])
    asyncio.run(local({**scope, "client": ("127.0.0.1", 1234)}, None, noop_send))
    assert seen["client"][0] == "10.9.9.9"


# ---- Intestazioni e API -----------------------------------------------------------------------

def test_pages_carry_a_content_security_policy(client):
    r = client.get("/api/health")
    csp = r.headers["content-security-policy"]
    assert "script-src 'self'" in csp and "object-src 'none'" in csp and "frame-ancestors 'none'" in csp
    assert "unsafe-eval" not in csp


def test_api_docs_are_off_by_default(app):
    with TestClient(app, base_url="https://feed.example.org") as c:
        assert c.get("/api/docs").status_code == 404
        assert c.get("/api/openapi.json").status_code == 404


def test_api_docs_can_be_turned_on(tmp_path):
    settings = Settings(
        public_url="https://feed.example.org", data_dir=tmp_path / "data", frontend_dir=tmp_path / "dist",
        scheduler_enabled=False, api_docs=True, argon2_time_cost=1, argon2_memory_cost=1024, argon2_parallelism=1,
    )
    with TestClient(create_app(settings), base_url="https://feed.example.org") as c:
        assert c.get("/api/openapi.json").status_code == 200


def test_image_signatures_are_not_the_raw_secret_hmac():
    import hashlib
    import hmac

    secret = b"x" * 32
    url = "https://example.org/a.png"
    raw = hmac.new(secret, url.encode(), hashlib.sha256).digest()[:18]
    import base64

    raw_sig = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    assert sign(secret, url) != raw_sig
