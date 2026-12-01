"""Testate da aggiungere cercate per nome (#93): regola dei feed privati, catalogo, ricerca in Cerca."""

import json

import pytest

from app.db import now
from app.feeds import catalog
from app.feeds.private import is_private_feed, is_private_url
from conftest import invite_user
from helpers import entry, feed


@pytest.mark.parametrize(
    "url",
    [
        "https://notizie.example.org/rss?token=changeme",
        "https://notizie.example.org/feed?api_key=changeme",
        "https://notizie.example.org/feed?access-token=changeme",
        "https://utente:segreta@notizie.example.org/feed",
        "https://notizie.example.org/private/feed.xml",
        "https://notizie.example.org/feed?k=a1b2c3d4e5f6g7h8i9j0k1l2m3",
    ],
)
def test_private_urls(url):
    assert is_private_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://notizie.example.org/feed",
        "https://notizie.example.org/rss?category=sport",
        "https://notizie.example.org/feed?keyword=luna",
        "https://www.youtube.com/feeds/videos.xml?channel_id=UCabcdefghijklmnopqrstuv",
    ],
)
def test_public_urls(url):
    assert not is_private_url(url)


def test_feed_asking_for_login_is_private():
    assert is_private_feed("https://notizie.example.org/feed", 401)
    assert is_private_feed("https://notizie.example.org/feed", 403)
    assert not is_private_feed("https://notizie.example.org/feed", 200)


def test_fold_and_score():
    assert catalog.fold("Città dell'Orbita") == "citta dell orbita"
    assert catalog.score("gazzetta", "Gazzetta di Esempiopoli") > catalog.score("esempio", "Gazzetta di Esempiopoli")
    assert catalog.score("esempiopoli", "Gazzetta di Esempiopoli") > 0
    assert catalog.score("orbita", "Gazzetta di Esempiopoli", "orbita.example") > 0
    assert catalog.score("zzz", "Gazzetta di Esempiopoli") == 0


@pytest.fixture
def fake_catalog(tmp_path, monkeypatch):
    """Un catalogo con testate inventate al posto di quello vero."""
    path = tmp_path / "catalog.json"
    outlets = [
        {"name": "Gazzetta di Esempiopoli", "site": "https://gazzetta.example.org", "country": "IT", "lang": "it", "topic": "notizie",
         "feed": "https://gazzetta.example.org/rss.xml", "icon": "", "checked": "2026-12-01"},
        {"name": "Corriere dell'Orbita", "site": "https://orbita.example", "country": "IT", "lang": "it", "topic": "scienza",
         "feed": "", "icon": "", "checked": ""},
        {"name": "Gazzetta Guasta", "site": "https://guasta.example.org", "country": "IT", "lang": "it", "topic": "notizie",
         "feed": "", "icon": "", "checked": "2026-12-01", "broken": True, "error": "Nessun feed."},
        {"name": "Gazzetta Privata", "site": "https://privata.example.org", "country": "IT", "lang": "it", "topic": "notizie",
         "feed": "https://privata.example.org/rss?token=changeme", "icon": "", "checked": "2026-12-01"},
    ]
    path.write_text(json.dumps({"about": "", "outlets": outlets}), encoding="utf-8")
    monkeypatch.setattr(catalog, "CATALOG_FILE", path)
    return path


def test_catalog_skips_broken(fake_catalog):
    names = [o.name for _, o in catalog.search("gazzetta")]
    assert "Gazzetta Guasta" not in names
    assert names[0] == "Gazzetta di Esempiopoli"


def test_real_catalog_is_well_formed():
    data = json.loads(catalog.CATALOG_FILE.read_text(encoding="utf-8"))
    outlets = data["outlets"]
    assert len(outlets) >= 1000
    domains = [catalog.site_domain(o["site"]) for o in outlets]
    assert len(set(domains)) == len(domains), "una testata per sito"
    for o in outlets:
        assert o["name"] and o["site"].startswith("https://") and len(o["country"]) == 2 and o["lang"] and o["topic"]


def test_search_needs_two_letters(admin, fake_catalog):
    assert admin.get("/api/sources/search", params={"q": "g"}).json() == {"outlets": []}


def test_search_instance_and_catalog(admin, app, fake_catalog):
    bruno = invite_user(admin, app, "bruno")
    # Anna segue due feed: uno pubblico e uno privato (con una chiave nell'indirizzo).
    feed(app, admin, "https://gazzetta-luna.example.org/feed", [entry("Notizia")], title="Gazzetta della Luna")
    feed(app, admin, "https://gazzetta-segreta.example.org/feed?token=changeme", [entry("Altra")], title="Gazzetta Segreta")
    with app.state.ctx.db.session() as conn, conn:
        conn.execute("UPDATE feeds SET title = ?, site_url = ? WHERE url = ?", ("Gazzetta della Luna", "https://gazzetta-luna.example.org", "https://gazzetta-luna.example.org/feed"))
        conn.execute("UPDATE feeds SET title = ? WHERE url LIKE ?", ("Gazzetta Segreta", "%segreta%"))

    found = bruno.get("/api/sources/search", params={"q": "gazzetta"}).json()["outlets"]
    names = [o["name"] for o in found]
    # La testata dell'istanza prima, poi il catalogo; niente privati, niente guasti; chi la segue non si dice.
    assert names[0] == "Gazzetta della Luna"
    assert found[0]["feed"] == "https://gazzetta-luna.example.org/feed"
    # Da dove arriva una testata (server o catalogo) non si dice.
    assert all("origin" not in o for o in found)
    assert "Gazzetta di Esempiopoli" in names
    assert "Gazzetta Segreta" not in names and "Gazzetta Privata" not in names and "Gazzetta Guasta" not in names
    assert all("users" not in o and "followers" not in o for o in found)
    catalog_item = next(o for o in found if o["name"] == "Gazzetta di Esempiopoli")
    assert catalog_item["feed"] == "https://gazzetta.example.org/rss.xml"
    assert catalog_item["icon"].startswith("/api/")

    # Chi la segue già non la vede fra quelle da aggiungere.
    mine = admin.get("/api/sources/search", params={"q": "gazzetta"}).json()["outlets"]
    assert "Gazzetta della Luna" not in [o["name"] for o in mine]


def test_search_catalog_without_feed(admin, fake_catalog):
    found = admin.get("/api/sources/search", params={"q": "orbita"}).json()["outlets"]
    assert found[0]["name"] == "Corriere dell'Orbita" and found[0]["feed"] is None
    assert found[0]["site"] == "https://orbita.example"


def test_catalog_hides_site_already_followed(admin, app, fake_catalog):
    feed(app, admin, "https://gazzetta.example.org/altro.xml", [entry("Notizia")], title="Gazzetta")
    with app.state.ctx.db.session() as conn, conn:
        conn.execute("UPDATE feeds SET site_url = ? WHERE url = ?", ("https://gazzetta.example.org", "https://gazzetta.example.org/altro.xml"))
    names = [o["name"] for o in admin.get("/api/sources/search", params={"q": "esempiopoli"}).json()["outlets"]]
    assert "Gazzetta di Esempiopoli" not in names


def test_added_outlet_gets_catalog_icon_at_once(admin, app, fake_catalog, monkeypatch):
    """Aggiunta dal catalogo, la fonte ha subito l'icona del catalogo, senza aspettare lo scheduler."""
    import httpx
    import respx

    from samples import RSS_EXCERPT

    data = json.loads(fake_catalog.read_text())
    data["outlets"][0]["icon"] = "https://gazzetta.example.org/icona.png"
    fake_catalog.write_text(json.dumps(data))
    with respx.mock(assert_all_called=False) as web:
        web.get("https://gazzetta.example.org/rss.xml").mock(
            return_value=httpx.Response(200, text=RSS_EXCERPT, headers={"content-type": "application/rss+xml"})
        )
        r = admin.post("/api/sources", json={"url": "https://gazzetta.example.org/rss.xml", "title": "Gazzetta di Esempiopoli"})
    assert r.status_code == 201, r.text
    assert r.json()["source"]["icon"]


def test_icon_proxy_keeps_icons_on_the_server(admin, app):
    import httpx
    import respx

    from app.api.images import proxied_icon

    png = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000")
    url = proxied_icon(app.state.ctx.secret, "https://icone.example.org/favicon.png")
    with respx.mock(assert_all_called=False) as web:
        route = web.get("https://icone.example.org/favicon.png").mock(return_value=httpx.Response(200, content=png, headers={"content-type": "image/png"}))
        assert admin.get(url).status_code == 200
        assert admin.get(url).status_code == 200
    assert route.call_count == 1
