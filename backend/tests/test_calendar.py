"""Calendario dalla data in alto (#129): giorni con notizie salvate, salvate e uscite di un giorno."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.api.articles import set_saved
from helpers import entry, feed, user_id

ROME = ZoneInfo("Europe/Rome")


def _ts(day: str, hour: int) -> int:
    d = datetime.fromisoformat(day).replace(hour=hour, tzinfo=ROME)
    return int(d.timestamp())


def _save(app, client, article_id, ts):
    with app.state.ctx.db.session() as conn, conn:
        set_saved(conn, user_id(client), article_id, True, ts)


def test_calendar_marks_days_with_saved_news(admin, app):
    ids = feed(app, admin, "https://orbita.example/feed.xml", [entry("Luna"), entry("Marte"), entry("Giove")], title="Orbita")
    _save(app, admin, ids[0], _ts("2026-11-03", 9))
    _save(app, admin, ids[1], _ts("2026-11-03", 23))  # ancora il 3 a Roma, già il 3 alle 22 UTC
    _save(app, admin, ids[2], _ts("2026-11-20", 0))  # mezzanotte e qualcosa a Roma: 19 novembre in UTC
    r = admin.get("/api/articles/calendar", params={"month": "2026-11"})
    assert r.status_code == 200, r.text
    assert r.json()["saved"] == {"2026-11-03": 2, "2026-11-20": 1}
    assert admin.get("/api/articles/calendar", params={"month": "2026-10"}).json()["saved"] == {}


def test_calendar_rejects_bad_month(admin):
    assert admin.get("/api/articles/calendar", params={"month": "2026-13"}).status_code == 422
    assert admin.get("/api/articles/calendar", params={"month": "novembre"}).status_code == 422


def test_day_lists_saved_that_day_and_news_of_that_day(admin, app):
    today = datetime.now(ROME).date()
    ids = feed(app, admin, "https://orbita.example/feed.xml", [entry("Di oggi", hours_ago=0.2), entry("Di tre giorni fa", hours_ago=72)], title="Orbita")
    # Quella di tre giorni fa si salva oggi: compare fra le salvate di oggi, non fra le uscite di oggi.
    _save(app, admin, ids[1], int(datetime.now(ROME).timestamp()) - 60)
    day = today.isoformat()
    saved = admin.get("/api/articles", params={"view": "salvati", "day": day}).json()["items"]
    out = admin.get("/api/articles", params={"view": "tutti", "day": day}).json()["items"]
    assert [a["title"] for a in saved] == ["Di tre giorni fa"]
    assert "Di oggi" in [a["title"] for a in out] and "Di tre giorni fa" not in [a["title"] for a in out]
    yesterday = (today - timedelta(days=1)).isoformat()
    assert admin.get("/api/articles", params={"view": "salvati", "day": yesterday}).json()["items"] == []


def test_day_must_be_a_date(admin):
    assert admin.get("/api/articles", params={"day": "ieri"}).status_code == 422


def test_calendar_by_year_and_years(admin, app):
    ids = feed(app, admin, "https://orbita.example/feed.xml", [entry("Luna"), entry("Marte"), entry("Giove")], title="Orbita")
    _save(app, admin, ids[0], _ts("2025-03-10", 10))
    _save(app, admin, ids[1], _ts("2026-11-03", 9))
    _save(app, admin, ids[2], _ts("2026-01-01", 0))  # mezzanotte e qualcosa a Roma: ancora 2025 in UTC
    assert admin.get("/api/articles/calendar", params={"year": "2026"}).json()["saved"] == {"2026-01": 1, "2026-11": 1}
    assert admin.get("/api/articles/calendar", params={"year": "2025"}).json()["saved"] == {"2025-03": 1}
    assert admin.get("/api/articles/calendar/years").json()["saved"] == {"2025": 1, "2026": 2}
    assert admin.get("/api/articles/calendar").status_code == 422
    assert admin.get("/api/articles/calendar", params={"year": "duemila"}).status_code == 422
