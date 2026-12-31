"""Consigli di fonti con l'AI (#47): ricerca web dei fornitori, verifica, cache, tetto e rete locale."""

from __future__ import annotations

import json
import time
from email.utils import formatdate

import anthropic
import httpx
import httpx2
import pytest

from app.ai import providers, suggestions
from app.feeds import net
from app.feeds.net import FetchError
from conftest import invite_user

WORDS = ["PlayStation", "Nintendo", "videogioco"]


def rss(title: str, titles: list[str], days_ago: float = 1) -> bytes:
    items = "".join(
        f"<item><title>{t}</title><link>https://x.example/{i}</link><guid>{title}{i}</guid>"
        f"<pubDate>{formatdate(time.time() - (days_ago + i) * 86400)}</pubDate><description>Testo.</description></item>"
        for i, t in enumerate(titles)
    )
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>{title}</title><link>https://x.example/</link>{items}</channel></rss>'.encode()


GAMES = ["La nuova PlayStation arriva in autunno", "Nintendo mostra il videogioco dell'anno", "Tre idee per il fine settimana"]
SITES = {
    "giochi.example": rss("Giochi Oggi", GAMES),
    "mio.example": rss("Lo Seguo Già", GAMES),
    "cucina.example": rss("In Cucina", ["La carbonara perfetta", "Il pane in casa", "Cinque torte"]),
    "fermo.example": rss("Fermo da Mesi", GAMES, days_ago=90),
    "casa.example": rss("Router di Casa", GAMES),  # il nome porta a un indirizzo privato
}


def proposals(*hosts: str) -> dict:
    return {
        "parole": WORDS,
        "fonti": [{"url": f"https://{h}/feed", "nome": h, "perche": f"Perché {h}.", "tipo": "sito"} for h in hosts],
    }


ALL = proposals("cucina.example", "fermo.example", "inventato.example", "casa.example", "mio.example", "giochi.example")


@pytest.fixture
def web(monkeypatch):
    """I siti proposti, senza rete. Restituisce l'elenco delle richieste arrivate davvero ai siti."""
    seen = []
    addresses = {h: f"8.8.4.{i}" for i, h in enumerate(SITES, 1)}

    async def resolve(host: str) -> list[str]:
        if host == "casa.example" or host.startswith("192.168."):
            raise FetchError("rete locale")
        if host not in addresses:
            raise FetchError("non esiste")
        return [addresses[host]]

    def handler(request: httpx.Request) -> httpx.Response:
        host = request.headers["host"]
        seen.append((host, request.url.host))
        return httpx.Response(200, content=SITES[host], headers={"content-type": "application/rss+xml"})

    monkeypatch.setattr(net, "resolve_public", resolve)
    monkeypatch.setattr(suggestions, "transport", httpx.MockTransport(handler))
    return seen


@pytest.fixture
def openai(monkeypatch):
    """Un servizio compatibile con OpenAI: risponde a /responses (con la ricerca) e a /chat/completions."""
    state = {"answer": ALL, "searches": 3, "status": 200, "calls": []}

    def handler(request: httpx.Request) -> httpx.Response:
        state["calls"].append((request.url.path, json.loads(request.content)))
        text = json.dumps(state["answer"])
        if state["status"] != 200:
            return httpx.Response(state["status"], json={"error": {"message": "no"}})
        if request.url.path.endswith("/responses"):
            return httpx.Response(200, json={
                "model": "finto", "status": "completed",
                "output": [{"type": "web_search_call"}] * state["searches"]
                + [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
                "usage": {"input_tokens": 900, "output_tokens": 80},
            })
        return httpx.Response(200, json={"model": "finto", "choices": [{"message": {"content": text}, "finish_reason": "stop"}]})

    monkeypatch.setattr(providers, "openai_transport", httpx.MockTransport(handler))
    return state


def configure(admin, provider="openai", limit=500, on=True):
    r = admin.put("/api/admin/ai", json={"provider": provider, "model": "finto", "api_key": "sk-test", "daily_limit": limit})
    assert r.status_code == 200, r.text
    assert admin.patch("/api/admin/settings", json={"ai_sources": on}).status_code == 200


def ask(client, **body) -> dict:
    r = client.post("/api/suggestions", json=body or {"text": "videogiochi"})
    assert r.status_code == 202, r.text
    job = r.json()
    deadline = time.time() + 10
    while job["status"] in ("searching", "checking") and time.time() < deadline:
        time.sleep(0.02)
        job = client.get(f"/api/suggestions/{job['id']}").json()
    return job


def follow(app, client, host: str) -> None:
    user_id = client.get("/api/me").json()["user"]["id"]
    with app.state.ctx.db.session() as conn, conn:
        feed = conn.execute(
            "INSERT INTO feeds (url, kind, title, site_url, next_fetch_at, created_at) VALUES (?, 'rss', 'x', ?, 0, 0)",
            (f"https://{host}/altro.xml", f"https://{host}/"),
        ).lastrowid
        conn.execute("INSERT INTO subscriptions (user_id, feed_id, title, interval_min, created_at) VALUES (?, ?, '', 30, 0)", (user_id, feed))


def test_off_by_default_and_needs_ai(admin, app):
    assert admin.post("/api/suggestions", json={"text": "spazio"}).status_code == 422  # AI non configurata
    configure(admin, on=False)
    status = admin.get("/api/ai/status").json()
    assert status["sources"] is False and status["web_search"] is True
    assert admin.post("/api/suggestions", json={"text": "spazio"}).status_code == 403
    configure(admin)
    assert admin.get("/api/interests").json()["ai"]["sources"] is True
    assert admin.post("/api/suggestions", json={"text": " "}).status_code == 422
    assert admin.post("/api/suggestions", json={"group_id": 999}).status_code == 404


def test_only_verified_sources_come_out(admin, app, web, openai):
    configure(admin)
    follow(app, admin, "mio.example")
    job = ask(admin)
    assert job["status"] == "done", job
    [s] = job["suggestions"]  # fuori: fuori tema, fermo, inventato, rete locale, già seguito
    assert (s["title"], s["url"], s["domain"]) == ("Giochi Oggi", "https://giochi.example/feed", "giochi.example")
    assert s["reason"] == "Perché giochi.example." and s["kind"] == "rss" and s["last_published"]
    assert (job["checked"], job["total"]) == (6, 6)
    # La rete locale è vietata anche se le fonti di casa sono permesse (nei test lo sono).
    assert app.state.ctx.instance.get("block_private_networks") is False
    assert not any(host == "casa.example" for host, _ in web)
    # Al sito si arriva con l'indirizzo controllato, non con il nome.
    assert all(address.startswith("8.8.4.") for _, address in web)

    path, body = openai["calls"][0]
    assert path.endswith("/responses") and body["max_tool_calls"] == 5
    assert body["tools"] == [{"type": "web_search", "user_location": {"type": "approximate", "country": "IT"}}]
    assert "mio.example" not in json.dumps(body)  # le fonti seguite non si mandano al fornitore


def test_cache_limit_and_usage(admin, app, web, openai):
    configure(admin)
    bruno = invite_user(admin, app, "bruno")
    assert len(ask(admin)["suggestions"]) == 2
    assert admin.get("/api/admin/ai").json()["usage_today"]["requests"] == 4  # una richiesta e tre ricerche
    # Stessa domanda, anche da un altro: niente richieste nuove.
    assert len(ask(bruno, text="  Videogiochi ")["suggestions"]) == 2
    assert len(openai["calls"]) == 1
    # Le ricerche non superano quello che resta del tetto.
    configure(admin, limit=7)
    ask(admin, text="calcio")
    assert openai["calls"][1][1]["max_tool_calls"] == 2
    job = ask(admin, text="cinema")
    assert job["status"] == "error" and "numero massimo" in job["error"]
    assert len(openai["calls"]) == 2


def test_dismiss_is_personal(admin, app, web, openai):
    configure(admin)
    bruno = invite_user(admin, app, "bruno")
    urls = [s["url"] for s in ask(admin)["suggestions"]]
    assert admin.post("/api/suggestions/dismiss", json={"url": urls[0]}).status_code == 200
    assert [s["url"] for s in ask(admin)["suggestions"]] == urls[1:]
    assert [s["url"] for s in ask(bruno)["suggestions"]] == urls


def test_jobs_are_private(admin, app, web, openai):
    configure(admin)
    bruno = invite_user(admin, app, "bruno")
    job = ask(admin)
    assert bruno.get(f"/api/suggestions/{job['id']}").status_code == 404


def test_category_words_language_and_tag(admin, app, web, openai):
    configure(admin)
    presets = admin.get("/api/interests").json()["presets"]
    games = next(p for p in presets if p["name"] == "Videogiochi")
    openai["answer"] = {**proposals("giochi.example"), "parole": []}  # bastano le parole del gruppo
    admin.patch("/api/me", json={"prefs": {"ai_sources_english": True}})
    assert len(ask(admin, preset_id=games["id"])["suggestions"]) == 1
    body = openai["calls"][0][1]
    assert "Argomento: Videogiochi" in body["input"] and "PlayStation" in body["input"]
    assert "in italiano oppure in inglese" in body["instructions"]


def test_followed_with_the_topic_as_tag(admin, app):
    ctx = app.state.ctx

    async def ok(feed_id):
        return type("Outcome", (), {"ok": True, "error": None, "new": 0})()

    ctx.fetcher.fetch_feed = ok
    ctx.icons = None  # niente rete nei test
    r = admin.post("/api/sources", json={"url": "https://giochi.example/feed", "tag": "Videogiochi"})
    assert r.status_code == 201, r.text
    assert [(t["name"], t["origin"]) for t in r.json()["source"]["tags"]] == [("Videogiochi", "user")]


def test_ollama_answers_without_web_search(admin, app, web, openai):
    configure(admin, provider="ollama")
    assert admin.get("/api/ai/status").json()["web_search"] is False
    assert len(ask(admin)["suggestions"]) == 2
    path, body = openai["calls"][0]
    assert path.endswith("/chat/completions") and "Cerca sul web" not in body["messages"][0]["content"]
    assert admin.get("/api/admin/ai").json()["usage_today"]["requests"] == 1


def test_service_without_web_search_says_so(admin, app, web, openai):
    configure(admin)
    openai["status"] = 404
    job = ask(admin)
    assert job["status"] == "error" and "ricerca web" in job["error"]
    assert "ricerca web" in admin.get("/api/admin/ai").json()["last_error"]


def test_claude_searches_and_resumes(admin, app, web, monkeypatch):
    calls = []
    text = "Ecco. " + json.dumps(proposals("giochi.example"))
    search = [
        {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {"query": "videogiochi"}},
        {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1", "content": [
            {"type": "web_search_result", "url": "https://giochi.example/", "title": "Giochi", "encrypted_content": "x", "page_age": None}]},
    ]

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(json.loads(request.content))
        first = len(calls) == 1
        # La seconda risposta è spezzata in più pezzi, come fanno le citazioni.
        content = [{"type": "text", "text": "Cerco {"}, *search] if first else [{"type": "text", "text": text[:60]}, {"type": "text", "text": text[60:]}]
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-haiku-5-5", "content": content,
            "stop_reason": "pause_turn" if first else "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 100, "output_tokens": 10, "server_tool_use": {"web_search_requests": 1 if first else 0, "web_fetch_requests": 0}},
        })

    monkeypatch.setattr(providers, "anthropic_http_client", anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler)))
    admin.put("/api/admin/ai", json={"provider": "anthropic", "model": "claude-haiku-5-5", "api_key": "sk-test"})
    admin.patch("/api/admin/settings", json={"ai_sources": True, "ai_sources_searches": 3})
    job = ask(admin)
    assert [s["title"] for s in job["suggestions"]] == ["Giochi Oggi"], job
    assert calls[0]["tools"] == [
        {"type": "web_search_20250305", "name": "web_search", "max_uses": 3, "user_location": {"type": "approximate", "country": "IT"}}
    ]
    assert "format" not in calls[0]["output_config"]  # non va insieme alle citazioni
    # La ripresa rimanda la risposta in pausa com'era.
    assert [m["role"] for m in calls[1]["messages"]] == ["user", "assistant"]
    assert calls[1]["messages"][1]["content"][1]["id"] == "srvtoolu_1"
    usage = admin.get("/api/admin/ai").json()["usage_today"]
    assert usage == {"requests": 2, "input_tokens": 200, "output_tokens": 20}
