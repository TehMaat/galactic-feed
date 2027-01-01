"""Articoli: Flusso con filtri e ricerca, lettura, letti e salvati, azioni fatte offline."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..ai import config as ai_config
from ..ai import summary
from ..db import iso, now
from ..deps import AppContext, User, current_user, get_ctx, get_db
from ..feeds.sanitize import drop_lead_image
from ..reading import query
from ..reading.edition import user_timezone
from ..reading.query import VIEWS, ArticleFilter
from .common import prefs_with_defaults
from .images import proxied, proxy_images_in_html, source_icon
from ..i18n import current_lang, tk

router = APIRouter(prefix="/api/articles", tags=["articoli"])

PAGE_SIZE = 30
WORDS_PER_MINUTE = 220
NOT_FOUND = tk("Articolo non trovato.")


def make_filter(
    user: User,
    view: str = "tutti",
    folder: str | None = None,
    source: int | None = None,
    q: str = "",
    show_muted: bool = False,
    tag: int | None = None,
    country: str | None = None,
    show_partial: bool = False,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    unread: bool = False,
) -> ArticleFilter:
    if view not in VIEWS:
        raise HTTPException(status_code=422, detail=tk("Filtro sconosciuto."))
    if country is not None and not (len(country) == 2 and country.isalpha()):
        raise HTTPException(status_code=422, detail=tk("Nazione non valida."))
    f = ArticleFilter(view=view, source=source, tag=tag, country=country.upper() if country else None, q=q or "", show_muted=show_muted)
    if folder == "none":
        f.no_folder = True
    elif folder:
        if not folder.isdigit():
            raise HTTPException(status_code=422, detail=tk("Cartella non valida."))
        f.folder = int(folder)
    prefs = prefs_with_defaults(user.prefs)
    f.dedupe = bool(prefs["dedupe"])
    f.hide_partial = bool(prefs["hide_partial"])
    f.show_partial = show_partial
    try:
        f.include = query.check_filter_keys(include)
        f.exclude = query.check_filter_keys(exclude)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))
    # «Nascondi le notizie lette» (#95) vale per il Notiziario: Salvati e Cerca mostrano anche le lette.
    f.unread = unread or (bool(prefs["hide_read"]) and view != "salvati" and not f.q.strip())
    return f


DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def user_zone(user: User, ctx: AppContext) -> ZoneInfo:
    """Il fuso dell'utente (o dell'istanza), come per le Edizioni: i giorni del calendario sono i suoi."""
    try:
        return ZoneInfo(user_timezone(ctx, prefs_with_defaults(user.prefs)) or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def day_range(day: str, zone: ZoneInfo) -> tuple[int, int]:
    """Inizio e fine (esclusa) di un giorno AAAA-MM-GG nel fuso dato, in secondi."""
    if not DAY_RE.match(day):
        raise HTTPException(status_code=422, detail=tk("Giorno non valido: usa AAAA-MM-GG."))
    try:
        d = date.fromisoformat(day)
    except ValueError:
        raise HTTPException(status_code=422, detail=tk("Giorno non valido: usa AAAA-MM-GG."))
    start = datetime(d.year, d.month, d.day, tzinfo=zone)
    end = datetime.combine(d + timedelta(days=1), datetime.min.time(), tzinfo=zone)
    return int(start.timestamp()), int(end.timestamp())


def _keys(raw: str) -> list[str]:
    return [k for k in (raw or "").split(",") if k.strip()]


def filter_params(
    view: str = Query("tutti", description="tutti · perte · nonletti · video · salvati"),
    folder: str | None = Query(None, description="id della cartella, oppure «none» per le fonti senza cartella"),
    source: int | None = Query(None, description="id della fonte"),
    q: str = Query("", max_length=200, description="ricerca full-text"),
    show_muted: bool = Query(False, description="mostra anche gli articoli nascosti dalle parole silenziate"),
    tag: int | None = Query(None, description="id del tag delle fonti"),
    country: str | None = Query(None, description="nazione delle fonti, per esempio IT"),
    show_partial: bool = Query(False, description="mostra anche gli articoli senza testo completo nascosti dalla preferenza"),
    inc: str = Query("", max_length=2000, description="filtri inclusi, separati da virgole: t:3,g:5,f:none,s:12,c:IT,v"),
    exc: str = Query("", max_length=2000, description="filtri esclusi, stesso formato di inc"),
    unread: bool = Query(False, description="solo gli articoli da leggere"),
    day: str | None = Query(None, description="un giorno AAAA-MM-GG (#129): salvati quel giorno, oppure usciti quel giorno"),
    user: User = Depends(current_user),
    ctx: AppContext = Depends(get_ctx),
) -> ArticleFilter:
    f = make_filter(user, view, folder, source, q, show_muted, tag, country, show_partial, _keys(inc), _keys(exc), unread)
    if day:
        f.day_start, f.day_end = day_range(day, user_zone(user, ctx))
        # Il giorno si guarda tutto: anche le notizie già lette.
        f.unread = unread
    return f


def _cursor(raw: str | None) -> tuple[int, int] | None:
    if not raw:
        return None
    try:
        a, b = raw.split(":")
        return int(a), int(b)
    except ValueError:
        raise HTTPException(status_code=422, detail=tk("Cursore non valido."))


def item_payload(row: sqlite3.Row, secret: bytes, others: list[sqlite3.Row] | None = None) -> dict:
    source_title = row["sub_title"] or row["feed_title"] or ""
    minutes = None if row["video_id"] else max(1, math.ceil((row["word_count"] or 0) / WORDS_PER_MINUTE))
    return {
        "id": row["id"],
        "title": row["title"],
        "excerpt": row["excerpt"],
        "url": row["url"],
        "author": row["author"],
        "image": proxied(secret, row["image_url"]),
        "published_at": iso(row["published_at"]),
        "source": {
            "id": row["sub_id"],
            "title": source_title,
            "kind": row["kind"],
            "folder_id": row["folder_id"],
            "icon": source_icon(secret, row["icon_mode"], row["icon_custom"], row["icon_url"]),
        },
        "video": bool(row["video_id"]),
        "video_id": row["video_id"],
        "reading_minutes": minutes,
        "read": row["read_at"] is not None,
        "saved": row["saved_at"] is not None,
        "saved_at": iso(row["saved_at"]),
        # Il gruppo di parole («Motori») che ha fatto corrispondere l'articolo, se c'è.
        "match": {"keyword": row["keyword"], "level": row["level"], "group": row["group_name"]} if row["level"] else None,
        "muted": bool(row["muted"]),
        # Le altre fonti della stessa notizia: per le icone nella card e per scegliere quale leggere (#71).
        "also_on": [
            {
                "article_id": o["id"],
                "source_id": o["sub_id"],
                "title": o["title"],
                "url": o["url"],
                "published_at": iso(o["published_at"]),
                "folder_id": o["folder_id"],
                "icon": source_icon(secret, o["icon_mode"], o["icon_custom"], o["icon_url"]),
            }
            for o in others or []
        ],
    }


@router.get("")
def list_articles(
    f: ArticleFilter = Depends(filter_params),
    cursor: str | None = None,
    limit: int = Query(PAGE_SIZE, ge=1, le=100),
    user: User = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    rows, next_cursor = query.list_page(conn, user.id, f, _cursor(cursor), limit)
    ids = [r["id"] for r in rows]
    details = query.article_rows(conn, user.id, ids)
    clusters = {r["cluster_id"]: r["id"] for r in rows if r["dup"] > 1}
    others = query.also_on(conn, user.id, clusters)
    items = [item_payload(details[r["id"]], ctx.secret, others.get(r["cluster_id"])) for r in rows if r["id"] in details]
    hidden = 0 if (f.show_muted or f.view == "salvati" or cursor) else query.count(conn, user.id, f, muted=True)
    return {
        "items": items,
        "next_cursor": f"{next_cursor[0]}:{next_cursor[1]}" if next_cursor else None,
        "hidden": hidden,
        # Notizie nascoste perché il sito ne dà solo l'estratto (preferenza «hide_partial»).
        "hidden_partial": 0 if cursor else query.partial_hidden(conn, user.id, f),
        "server_time": iso(now()),
    }


def _saved_in(conn: sqlite3.Connection, user_id: int, start: int | None = None, end: int | None = None) -> list[int]:
    sql = "SELECT saved_at FROM user_articles WHERE user_id = ? AND saved_at IS NOT NULL"
    params: list = [user_id]
    if start is not None:
        sql += " AND saved_at >= ? AND saved_at < ?"
        params += [start, end]
    return [r["saved_at"] for r in conn.execute(sql, params)]


@router.get("/calendar/years")
def calendar_years(user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    """Gli anni in cui l'utente ha salvato notizie (#132), con quante per anno, nel suo fuso orario."""
    zone = user_zone(user, ctx)
    years: dict[str, int] = {}
    for ts in _saved_in(conn, user.id):
        y = str(datetime.fromtimestamp(ts, zone).year)
        years[y] = years.get(y, 0) + 1
    return {"saved": years, "today": datetime.now(zone).date().isoformat()}


@router.get("/calendar")
def calendar(
    month: str | None = Query(None, description="il mese, AAAA-MM: salvati per giorno"),
    year: str | None = Query(None, description="l'anno, AAAA: salvati per mese (#132)"),
    user: User = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    """I giorni del mese (o i mesi dell'anno) in cui l'utente ha salvato notizie (#129), nel suo fuso orario."""
    zone = user_zone(user, ctx)
    if month is None:
        if not year or not re.match(r"^\d{4}$", year):
            raise HTTPException(status_code=422, detail=tk("Indica il mese (AAAA-MM) o l'anno (AAAA)."))
        y = int(year)
        start = int(datetime(y, 1, 1, tzinfo=zone).timestamp())
        end = int(datetime(y + 1, 1, 1, tzinfo=zone).timestamp())
        months: dict[str, int] = {}
        for ts in _saved_in(conn, user.id, start, end):
            m = datetime.fromtimestamp(ts, zone).strftime("%Y-%m")
            months[m] = months.get(m, 0) + 1
        return {"year": year, "saved": months, "today": datetime.now(zone).date().isoformat()}
    if not MONTH_RE.match(month):
        raise HTTPException(status_code=422, detail=tk("Mese non valido: usa AAAA-MM."))
    yy, mon = int(month[:4]), int(month[5:])
    if not 1 <= mon <= 12:
        raise HTTPException(status_code=422, detail=tk("Mese non valido: usa AAAA-MM."))
    start = int(datetime(yy, mon, 1, tzinfo=zone).timestamp())
    end = int(datetime(yy + (mon == 12), mon % 12 + 1, 1, tzinfo=zone).timestamp())
    days: dict[str, int] = {}
    for ts in _saved_in(conn, user.id, start, end):
        d = datetime.fromtimestamp(ts, zone).date().isoformat()
        days[d] = days.get(d, 0) + 1
    return {"month": month, "saved": days, "today": datetime.now(zone).date().isoformat()}


@router.get("/counts")
def article_counts(
    f: ArticleFilter = Depends(filter_params), user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)
):
    return query.counts(conn, user.id, f)


class TallyFilter(BaseModel):
    view: str = "tutti"
    unread: bool = False
    inc: list[str] = Field(default_factory=list, max_length=60)
    exc: list[str] = Field(default_factory=list, max_length=60)


class TallyBody(BaseModel):
    q: str = Field("", max_length=200)
    filters: list[TallyFilter] = Field(default_factory=list, max_length=40)


@router.post("/tally")
def article_tally(body: TallyBody, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    """Per ogni filtro (il Notiziario e i preset, #66 #68): quante notizie e quante da leggere."""
    results = []
    for item in body.filters:
        f = make_filter(user, item.view, q=body.q, include=item.inc, exclude=item.exc, unread=item.unread)
        results.append(query.tally(conn, user.id, f))
    return {"results": results}


def _visible_or_404(conn: sqlite3.Connection, user_id: int, article_id: int) -> None:
    if not query.is_visible(conn, user_id, article_id):
        raise HTTPException(status_code=404, detail=NOT_FOUND)


@router.get("/{article_id}")
def article(
    article_id: int, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    _visible_or_404(conn, user.id, article_id)
    row = query.article_rows(conn, user.id, [article_id], full=True)[article_id]
    others = query.also_on(conn, user.id, {row["cluster_id"]: row["id"]}).get(row["cluster_id"])
    payload = item_payload(row, ctx.secret, others)
    full = row["full_status"] == "ok" and row["full_html"]
    content = row["full_html"] if full else row["content_html"]
    if row["image_url"] and not row["video_id"]:
        # Il lettore mostra già l'immagine principale in testa: non si ripete all'inizio del testo.
        content = drop_lead_image(content)
    payload["content_html"] = proxy_images_in_html(ctx.secret, content)
    payload["full_text"] = bool(full) or row["full_status"] == "none"
    payload["full_text_status"] = row["full_status"]
    payload["categories"] = json.loads(row["categories"] or "[]")
    payload["site_url"] = row["site_url"]
    # Riassunto automatico: già pronto, oppure da chiedere con POST /api/articles/{id}/summary.
    points = summary.cached(conn, article_id, current_lang())
    payload["summary"] = points
    payload["summary_available"] = bool(points) or (
        prefs_with_defaults(user.prefs)["summaries"] and summary.eligible(row) and ai_config.load(conn, ctx.secret).enabled
    )
    return {"article": payload}


# ---------- Letti e salvati ----------


def log_reading(conn: sqlite3.Connection, user_id: int, article_id: int, ts: int | None = None) -> None:
    """Articolo aperto (per le statistiche, #78): conta la prima volta, una sola."""
    conn.execute(
        "INSERT OR IGNORE INTO reading_log (user_id, article_id, feed_id, read_at)"
        " SELECT ?, id, feed_id, ? FROM articles WHERE id = ?",
        (user_id, ts or now(), article_id),
    )


def set_read(conn: sqlite3.Connection, user_id: int, article_id: int, read: bool, ts: int | None = None) -> None:
    """Letto/non letto vale per tutta la notizia: anche i suoi doppioni da altre fonti."""
    ts = ts or now()
    cluster = "SELECT id FROM articles WHERE cluster_id = (SELECT cluster_id FROM articles WHERE id = ?) OR id = ?"
    if read:
        conn.execute(
            "INSERT INTO user_articles (user_id, article_id, read_at)"
            f" SELECT ?, id, ? FROM ({cluster}) WHERE true"
            " ON CONFLICT (user_id, article_id) DO UPDATE SET read_at = COALESCE(user_articles.read_at, excluded.read_at)",
            (user_id, ts, article_id, article_id),
        )
    else:
        conn.execute(
            f"UPDATE user_articles SET read_at = NULL WHERE user_id = ? AND article_id IN ({cluster})",
            (user_id, article_id, article_id),
        )
        conn.execute("DELETE FROM user_articles WHERE user_id = ? AND read_at IS NULL AND saved_at IS NULL", (user_id,))


def set_saved(conn: sqlite3.Connection, user_id: int, article_id: int, saved: bool, ts: int | None = None) -> None:
    ts = ts or now()
    if saved:
        conn.execute(
            "INSERT INTO user_articles (user_id, article_id, saved_at) VALUES (?, ?, ?)"
            " ON CONFLICT (user_id, article_id) DO UPDATE SET saved_at = COALESCE(user_articles.saved_at, excluded.saved_at)",
            (user_id, article_id, ts),
        )
    else:
        conn.execute("UPDATE user_articles SET saved_at = NULL WHERE user_id = ? AND article_id = ?", (user_id, article_id))
        conn.execute(
            "DELETE FROM user_articles WHERE user_id = ? AND article_id = ? AND read_at IS NULL AND saved_at IS NULL",
            (user_id, article_id),
        )


def _state(conn: sqlite3.Connection, user_id: int, article_id: int) -> dict:
    row = conn.execute(
        "SELECT read_at, saved_at FROM user_articles WHERE user_id = ? AND article_id = ?", (user_id, article_id)
    ).fetchone()
    return {
        "id": article_id,
        "read": bool(row and row["read_at"]),
        "saved": bool(row and row["saved_at"]),
    }


def _toggle(kind: str, value: bool):
    def endpoint(article_id: int, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
        _visible_or_404(conn, user.id, article_id)
        with conn:
            (set_read if kind == "read" else set_saved)(conn, user.id, article_id, value)
            if kind == "read" and value:
                log_reading(conn, user.id, article_id)
        return _state(conn, user.id, article_id)

    return endpoint


router.put("/{article_id}/read", summary="Segna come letto")(_toggle("read", True))
router.delete("/{article_id}/read", summary="Segna come non letto")(_toggle("read", False))
router.put("/{article_id}/saved", summary="Salva")(_toggle("saved", True))
router.delete("/{article_id}/saved", summary="Togli dai salvati")(_toggle("saved", False))


class MarkRead(BaseModel):
    view: str = "tutti"
    folder: str | None = None
    source: int | None = None
    tag: int | None = None
    country: str | None = None
    q: str = ""
    inc: list[str] = Field(default_factory=list, max_length=60)
    exc: list[str] = Field(default_factory=list, max_length=60)
    # Solo gli articoli arrivati fino a questo momento (quello in cui l'elenco è stato caricato).
    before: str | None = None


@router.post("/mark-read")
def mark_read(body: MarkRead, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    """«Segna tutti come letti» sugli articoli del filtro in uso."""
    f = make_filter(user, body.view, body.folder, body.source, body.q, tag=body.tag, country=body.country, include=body.inc, exclude=body.exc)
    f.dedupe = False
    if body.before:
        from datetime import datetime

        try:
            f.before = int(datetime.fromisoformat(body.before.replace("Z", "+00:00")).timestamp())
        except ValueError:
            raise HTTPException(status_code=422, detail=tk("Data non valida."))
    f.view = "nonletti" if f.view == "tutti" else f.view
    cte, params = query.visible_cte(user.id, f)
    ts = now()
    with conn:
        conn.execute("CREATE TEMP TABLE IF NOT EXISTS to_mark (id INTEGER PRIMARY KEY)")
        conn.execute("DELETE FROM to_mark")
        conn.execute(f"WITH {cte} INSERT INTO to_mark (id) SELECT id FROM vis WHERE read_at IS NULL", params)
        marked = conn.execute("SELECT COUNT(*) FROM to_mark").fetchone()[0]
        # Anche i doppioni delle notizie segnate, come per il singolo articolo.
        conn.execute(
            "INSERT INTO user_articles (user_id, article_id, read_at)"
            " SELECT ?, a.id, ? FROM articles a"
            " WHERE a.id IN (SELECT id FROM to_mark)"
            " OR a.cluster_id IN (SELECT cluster_id FROM articles WHERE id IN (SELECT id FROM to_mark))"
            " ON CONFLICT (user_id, article_id) DO UPDATE SET read_at = COALESCE(user_articles.read_at, excluded.read_at)",
            (user.id, ts),
        )
        conn.execute("DELETE FROM to_mark")
    return {"marked": marked}


class SyncAction(BaseModel):
    id: int
    read: bool | None = None
    saved: bool | None = None


class SyncBody(BaseModel):
    actions: list[SyncAction] = Field(default_factory=list, max_length=500)


@router.post("/sync")
def sync(body: SyncBody, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    """Le azioni fatte senza rete (letto, salvato), applicate in ordine quando torna la connessione."""
    applied = skipped = 0
    with conn:
        for action in body.actions:
            if not query.is_visible(conn, user.id, action.id):
                # Articolo cancellato nel frattempo, o di una fonte che l'utente non segue più.
                skipped += 1
                continue
            if action.read is not None:
                set_read(conn, user.id, action.id, action.read)
                if action.read:
                    log_reading(conn, user.id, action.id)
            if action.saved is not None:
                set_saved(conn, user.id, action.id, action.saved)
            applied += 1
    return {"applied": applied, "skipped": skipped}
