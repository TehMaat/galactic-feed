"""Edizioni con le notizie più importanti (#91): punteggio, limite per fonte, motivo e scelta dell'ordine."""

from __future__ import annotations

from app.db import now
from app.reading import edition

from helpers import entry, feed

DAY = 86400
STORY = "Il ponte sul fiume Aurora riapre dopo i lavori"


def row(id, sources=1, level=None, sub=None, age_h=1.0, span_h=0.0, ts=100 * DAY):
    last = ts - int(age_h * 3600)
    return {"id": id, "sources": sources, "level": level, "sub_id": sub or id, "folder_id": None,
            "published_at": last - int(span_h * 3600), "first_at": last - int(span_h * 3600), "last_at": last}


def pick(rows, max_items=30, restricted=True, sort="important", days=1):
    ts = 100 * DAY
    return [c[0] for c in edition.select(rows, max_items, restricted, sort, ts - days * DAY, ts)]


def titles(ed):
    return ([ed["hero"]["title"]] if ed["hero"] else []) + [a["title"] for s in ed["sections"] for a in s["items"]]


def test_widely_covered_beats_a_lone_match():
    # 3 fonti > «per te» alta da sola > 2 fonti > media da sola > le altre, anche se più recenti.
    rows = [row(1, age_h=0.1), row(2, level="media"), row(3, sources=2), row(4, level="alta"), row(5, sources=3, age_h=20)]
    assert pick(rows) == [5, 4, 3, 2, 1]
    # Con «Le più recenti» resta l'ordine di prima: per te, poi per data.
    assert pick(rows, sort="recent") == [4, 2, 1, 3, 5]


def test_long_stories_and_freshness():
    # A parità di fonti pesa di più quella ripresa per oltre 12 ore; poi la più recente.
    assert pick([row(1, sources=2, span_h=2), row(2, sources=2, span_h=15)]) == [2, 1]
    assert pick([row(1, age_h=9), row(2, age_h=3)]) == [2, 1]
    # In un'Edizione mensile una notizia su 6 fonti di tre settimane fa vince ancora su quella appena arrivata.
    assert pick([row(1, age_h=0.1), row(2, sources=6, age_h=21 * 24)], days=30) == [2, 1]


def test_limit_per_source_until_there_are_others():
    assert [edition.per_source_limit(n) for n in (5, 10, 30, 100)] == [2, 2, 6, 20]
    same = [row(i, sub=99, age_h=i) for i in range(1, 6)]
    others = [row(i, age_h=20 + i / 10) for i in range(11, 14)]
    # 5 posti: 2 della fonte 99 e le 3 delle altre.
    assert pick(same + others, 5) == [1, 2, 11, 12, 13]
    # Se le altre non bastano, i posti liberi vanno alla stessa fonte: l'Edizione non resta corta.
    assert pick(same + others[:1], 5) == [1, 2, 3, 4, 11]
    assert pick(same, 5) == [1, 2, 3, 4, 5]


def test_without_rules_for_you_and_widely_covered():
    rows = [row(1, age_h=0.1), row(2, level="media"), row(3, sources=3), row(4, sources=2)]
    chosen = edition.select(rows, 30, False, "important", 99 * DAY, 100 * DAY)
    assert [c[:2] for c in chosen] == [(3, "top"), (4, "top"), (2, "match")]
    # Senza niente di importante, le ultime notizie delle fonti come prima.
    assert [c[1] for c in edition.select([row(1), row(2)], 30, False, "important", 99 * DAY, 100 * DAY)] == ["fonti", "fonti"]


def _covered(app, admin):
    """La stessa notizia su tre fonti, più una «per te» isolata e altre più recenti."""
    folder = admin.post("/api/folders", json={"name": "Attualità"}).json()["folder"]["id"]
    for i, name in enumerate(("Alfa", "Beta", "Gamma")):
        feed(app, admin, f"https://{name.lower()}.example/feed", [
            entry(STORY, hours_ago=10 - i), entry(f"Notizia qualunque di {name}", hours_ago=1),
        ], title=name, folder_id=folder)
    admin.post("/api/interests/keywords", json={"keyword": "gamma", "level": "media"})
    return folder


def test_edition_opens_with_the_widely_covered_story(admin, app):
    folder = _covered(app, admin)
    configs = admin.post("/api/edition-configs", json={"name": "Attualità", "rules": {"folders": [str(folder)]}}).json()["configs"]
    assert configs[0]["sort"] == "important"
    ed = admin.post("/api/editions", json={"config_id": configs[0]["id"]}).json()["edition"]
    assert ed["hero"]["title"] == STORY and ed["hero"]["sources_count"] == 3
    first = ed["sections"][0]["items"][0]
    assert first["title"] == "Notizia qualunque di Gamma" and first["match"]["level"] == "media" and first["sources_count"] == 1
    assert len(titles(ed)) == 4  # la notizia ripresa entra una volta sola


def test_story_enters_once_even_without_dedupe(admin, app):
    _covered(app, admin)
    admin.patch("/api/me", json={"prefs": {"dedupe": False}})
    cid = admin.post("/api/edition-configs", json={"name": "Tutto"}).json()["configs"][0]["id"]
    assert titles(admin.post("/api/editions", json={"config_id": cid}).json()["edition"]).count(STORY) == 1


def test_sort_can_be_changed(admin, app):
    folder = _covered(app, admin)
    rules = {"folders": [str(folder)]}
    cid = admin.post("/api/edition-configs", json={"name": "Recenti", "rules": rules, "sort": "recent"}).json()["configs"][0]["id"]
    ed = admin.post("/api/editions", json={"config_id": cid}).json()["edition"]
    assert ed["hero"]["title"] == "Notizia qualunque di Gamma" and titles(ed)[-1] == STORY
    copy = admin.post(f"/api/edition-configs/{cid}/duplicate").json()["configs"][1]
    assert copy["sort"] == "recent"
    assert admin.patch(f"/api/edition-configs/{cid}", json={"sort": "important"}).json()["configs"][0]["sort"] == "important"
    # Un'altra modifica non tocca la scelta.
    assert admin.patch(f"/api/edition-configs/{cid}", json={"max_items": 10}).json()["configs"][0]["sort"] == "important"
    assert admin.patch(f"/api/edition-configs/{cid}", json={"sort": "caso"}).status_code == 422
    for sort in ("important", "recent"):
        r = admin.post("/api/edition-configs/preview", json={"rules": rules, "sort": sort}).json()
        assert (r["available"], r["selected"]) == (4, 4)


def test_coverage_counts_hidden_partial_and_only_own_sources_in_the_period(admin, app):
    _covered(app, admin)
    with app.state.ctx.db.session() as conn, conn:
        ts = now()
        uid = conn.execute("SELECT id FROM users").fetchone()[0]
        rows = {r["title"]: r for r in edition._candidates(conn, uid, ts - DAY, True)}
        assert rows[STORY]["sources"] == 3 and rows[STORY]["last_at"] > rows[STORY]["first_at"]
        # Gli articoli con solo l'estratto sono nascosti, ma la loro fonte conta lo stesso.
        conn.execute("UPDATE articles SET full_status = 'failed' WHERE title = ? AND feed_id = (SELECT id FROM feeds WHERE url LIKE '%alfa%')", (STORY,))
        rows = {r["title"]: r for r in edition._candidates(conn, uid, ts - DAY, True, hide_partial=True)}
        assert rows[STORY]["sources"] == 3
        # Solo il periodo dell'Edizione: nelle ultime 9 ore e mezza la riportano in due.
        rows = {r["title"]: r for r in edition._candidates(conn, uid, ts - int(9.5 * 3600), True)}
        assert rows[STORY]["sources"] == 2
        conn.execute("DELETE FROM subscriptions WHERE user_id = ? AND feed_id = (SELECT id FROM feeds WHERE url LIKE '%beta%')", (uid,))
        rows = {r["title"]: r for r in edition._candidates(conn, uid, ts - DAY, True)}
        assert rows[STORY]["sources"] == 2
