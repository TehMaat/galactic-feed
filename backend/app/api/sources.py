"""Fonti dell'utente: ricerca dei feed, aggiunta, modifica, rimozione e aggiornamento."""

from __future__ import annotations

import asyncio
import sqlite3

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..db import iso, now
from ..deps import AppContext, User, current_user, get_ctx, get_db
from ..feeds import catalog
from ..feeds.discovery import NothingFound, discover
from ..feeds.icons import check_image
from ..feeds.private import is_private_feed
from ..feeds.net import FetchError, normalize_input_url
from ..feeds.sanitize import normalize_feed_url
from ..reading import tagging
from ..reading.matching import recompute_feed_for_user
from ..reading.query import PARTIAL_SQL
from .folders import check_folder
from .images import proxied_icon, source_icon
from .tags import set_source_tags, tags_by_source
from ..i18n import tk, tr

router = APIRouter(prefix="/api/sources", tags=["fonti"])

INTERVALS = [15, 30, 60, 180, 360, 720, 1440]
# Un aggiornamento manuale non riscarica i feed controllati nell'ultimo minuto.
REFRESH_MIN_SECONDS = 60
REFRESH_WAIT_SECONDS = 25


def default_interval(ctx: AppContext) -> int:
    """Intervallo proposto per le fonti nuove: lo sceglie l'amministratore (30 minuti se non l'ha fatto)."""
    return ctx.instance.get("default_interval")


def check_interval(value: int | None, ctx: AppContext | None = None) -> int:
    if value is None:
        return default_interval(ctx) if ctx else 30
    if value not in INTERVALS:
        raise HTTPException(status_code=422, detail=tk("Intervallo non valido: scegli tra 15 minuti e 24 ore."))
    return value


def feed_kind(url: str) -> str:
    return "youtube" if "youtube.com/feeds/videos.xml" in url else "rss"


def ensure_feed(conn: sqlite3.Connection, url: str, title: str = "") -> tuple[int, bool]:
    """Id del feed con questo indirizzo, creandolo se nessuno lo segue ancora."""
    row = conn.execute("SELECT id FROM feeds WHERE url = ?", (url,)).fetchone()
    if row:
        return row["id"], False
    cur = conn.execute(
        "INSERT INTO feeds (url, kind, title, next_fetch_at, created_at) VALUES (?, ?, ?, 0, ?)",
        (url, feed_kind(url), title, now()),
    )
    return cur.lastrowid, True


def recompute_interval(conn: sqlite3.Connection, feed_id: int) -> None:
    """L'intervallo del feed è il più breve tra quelli scelti da chi lo segue."""
    conn.execute(
        "UPDATE feeds SET interval_min = COALESCE((SELECT MIN(interval_min) FROM subscriptions WHERE feed_id = ?), interval_min)"
        " WHERE id = ?",
        (feed_id, feed_id),
    )
    conn.execute(
        "UPDATE feeds SET next_fetch_at = MIN(next_fetch_at, last_fetch_at + interval_min * 60)"
        " WHERE id = ? AND last_fetch_at IS NOT NULL AND error_count = 0",
        (feed_id,),
    )


def subscribe(conn: sqlite3.Connection, user_id: int, feed_id: int, folder_id: int | None, title: str, interval: int) -> int | None:
    cur = conn.execute(
        "INSERT OR IGNORE INTO subscriptions (user_id, feed_id, folder_id, title, interval_min, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, feed_id, folder_id, title, interval, now()),
    )
    if cur.rowcount == 0:
        return None
    recompute_interval(conn, feed_id)
    # Gli articoli già scaricati per altri utenti passano subito per le regole del nuovo iscritto.
    recompute_feed_for_user(conn, user_id, feed_id)
    return cur.lastrowid


def remove_feed_if_orphan(conn: sqlite3.Connection, feed_id: int) -> None:
    """Se nessuno segue più il feed lo si toglie, ma gli articoli salvati da qualcuno restano."""
    if conn.execute("SELECT 1 FROM subscriptions WHERE feed_id = ?", (feed_id,)).fetchone():
        return
    conn.execute(
        "DELETE FROM articles WHERE feed_id = ? AND NOT EXISTS"
        " (SELECT 1 FROM user_articles ua WHERE ua.article_id = articles.id AND ua.saved_at IS NOT NULL)",
        (feed_id,),
    )
    conn.execute("DELETE FROM feeds WHERE id = ? AND NOT EXISTS (SELECT 1 FROM articles WHERE feed_id = ?)", (feed_id, feed_id))


def source_status(row: sqlite3.Row) -> str:
    """ok · warn (problema passeggero) · err (non funziona) · pending (mai controllata)."""
    if row["last_fetch_at"] is None:
        return "pending"
    if row["error_message"]:
        return "err" if row["last_success_at"] is None or row["error_count"] >= 3 else "warn"
    return "ok"


SOURCE_SELECT = (
    "SELECT s.id, s.feed_id, s.folder_id, s.title AS custom_title, s.interval_min, s.created_at,"
    " s.icon_mode, s.icon_custom, f.icon_url, f.icon_checked_at,"
    " f.language, f.country AS country_auto, f.country_admin, s.country AS country_user,"
    " f.url, f.kind, f.title AS feed_title, f.site_url, f.last_fetch_at, f.last_success_at, f.next_fetch_at,"
    " f.error_message, f.error_since, f.error_count, f.last_status,"
    " (SELECT COUNT(*) FROM articles a WHERE a.feed_id = f.id) AS articles,"
    " (SELECT COUNT(*) FROM articles a"
    "   LEFT JOIN user_articles ua ON ua.article_id = a.id AND ua.user_id = s.user_id"
    "   LEFT JOIN user_matches m ON m.article_id = a.id AND m.user_id = s.user_id"
    "   WHERE a.feed_id = f.id AND ua.read_at IS NULL AND COALESCE(m.muted, 0) = 0"
    # Con «Nascondi gli articoli senza testo completo» non si contano quelli con solo l'estratto.
    f"   AND NOT ({PARTIAL_SQL} AND ua.saved_at IS NULL"
    "     AND COALESCE((SELECT json_extract(u.prefs, '$.hide_partial') FROM users u WHERE u.id = s.user_id), 0))"
    "  ) AS unread,"
    # Testo completo cercato sul sito: quante volte è riuscito e quante no.
    " (SELECT COUNT(*) FROM articles a WHERE a.feed_id = f.id AND a.full_status IN ('ok', 'failed')) AS extracted,"
    " (SELECT COUNT(*) FROM articles a WHERE a.feed_id = f.id AND a.full_status = 'failed') AS extract_failed"
    " FROM subscriptions s JOIN feeds f ON f.id = s.feed_id"
)


def source_payload(row: sqlite3.Row, secret: bytes, tags: list[dict] | None = None) -> dict:
    return {
        "id": row["id"],
        "feed_id": row["feed_id"],
        "title": row["custom_title"] or row["feed_title"] or row["url"],
        "custom_title": row["custom_title"],
        "feed_title": row["feed_title"],
        "url": row["url"],
        "site_url": row["site_url"],
        "kind": row["kind"],
        "folder_id": row["folder_id"],
        "interval_min": row["interval_min"],
        "status": source_status(row),
        "error": tr(row["error_message"]),
        "error_since": iso(row["error_since"]),
        "last_status": row["last_status"],
        "last_fetch_at": iso(row["last_fetch_at"]),
        "last_success_at": iso(row["last_success_at"]),
        "next_fetch_at": iso(row["next_fetch_at"]) if row["next_fetch_at"] else None,
        "articles": row["articles"],
        "unread": row["unread"],
        # Il sito di solito non lascia leggere il testo completo: nel feed c'è solo l'estratto.
        "mostly_partial": mostly_partial(row["extracted"], row["extract_failed"]),
        "created_at": iso(row["created_at"]),
        # Icona: quella da mostrare (None = iniziali), la scelta dell'utente e quella trovata in automatico.
        "icon": source_icon(secret, row["icon_mode"], row["icon_custom"], row["icon_url"]),
        "icon_mode": row["icon_mode"],
        "icon_custom": row["icon_custom"] or None,
        "icon_auto": proxied_icon(secret, row["icon_url"]),
        "icon_checked_at": iso(row["icon_checked_at"]),
        # Tag dell'utente su questa fonte; origin «auto» per quelli proposti dall'app.
        "tags": tags or [],
        # Nazione (#20): quella che vale per l'utente e da dove arriva (user, admin, auto).
        **country_info(row),
        "language": row["language"] or None,
    }


# Bastano pochi tentativi per capire come si comporta un sito.
PARTIAL_MIN_TRIES = 3


def mostly_partial(tried: int, failed: int) -> bool:
    return tried >= PARTIAL_MIN_TRIES and failed * 2 > tried


def country_info(row: sqlite3.Row) -> dict:
    if row["country_user"] is not None:
        country, origin = row["country_user"], "user"
    elif row["country_admin"] is not None:
        country, origin = row["country_admin"], "admin"
    else:
        country, origin = row["country_auto"], "auto"
    return {
        "country": country or None,
        "country_origin": origin,
        "country_auto": row["country_auto"] or None,
        "country_admin": row["country_admin"],
    }


def get_source(conn: sqlite3.Connection, user_id: int, source_id: int) -> sqlite3.Row:
    row = conn.execute(SOURCE_SELECT + " WHERE s.id = ? AND s.user_id = ?", (source_id, user_id)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=tk("Fonte non trovata."))
    return row


def list_sources(conn: sqlite3.Connection, user_id: int, secret: bytes) -> list[dict]:
    rows = conn.execute(
        SOURCE_SELECT + " WHERE s.user_id = ? ORDER BY COALESCE(NULLIF(s.title, ''), NULLIF(f.title, ''), f.url) COLLATE NOCASE",
        (user_id,),
    ).fetchall()
    tags = tags_by_source(conn, user_id)
    return [source_payload(r, secret, tags.get(r["id"])) for r in rows]


def one_source(conn: sqlite3.Connection, user_id: int, source_id: int, secret: bytes) -> dict:
    row = get_source(conn, user_id, source_id)
    return source_payload(row, secret, tags_by_source(conn, user_id, [source_id]).get(source_id))


# ---------- Endpoint ----------


class DiscoverBody(BaseModel):
    url: str


@router.post("/discover")
async def discover_feeds(
    body: DiscoverBody, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    """Dall'indirizzo di un sito (o di un canale YouTube) ai feed che si possono seguire."""
    try:
        candidates = await discover(ctx.http, body.url)
    except NothingFound as exc:
        raise HTTPException(status_code=422, detail=exc.message)
    except FetchError as exc:
        raise HTTPException(status_code=502, detail=exc.message)
    followed = {
        r["url"]
        for r in conn.execute(
            "SELECT f.url FROM subscriptions s JOIN feeds f ON f.id = s.feed_id WHERE s.user_id = ?", (user.id,)
        )
    }
    items = []
    for c in candidates:
        d = c.as_dict()
        d["last_published"] = iso(c.last_published)
        d["already_followed"] = c.url in followed
        items.append(d)
    return {"candidates": items}


# Testate da aggiungere cercate per nome (#93): quelle che qualcuno segue già nell'istanza e quelle del
# catalogo incluso nell'app, senza doppioni, senza i feed privati e senza quelle che l'utente segue.
SEARCH_LIMIT = 30  # in Cerca se ne vedono 3, le altre aprendo la sezione (#133)


@router.get("/search")
def search_outlets(
    q: str = "", user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    query = q.strip()
    if len(catalog.fold(query)) < 2:
        return {"outlets": []}
    mine = conn.execute(
        "SELECT f.url, f.site_url FROM subscriptions s JOIN feeds f ON f.id = s.feed_id WHERE s.user_id = ?", (user.id,)
    ).fetchall()
    my_urls = {r["url"] for r in mine}
    my_domains = {catalog.site_domain(r["site_url"] or r["url"]) for r in mine} - {""}

    found: list[tuple[int, dict]] = []
    seen_urls: set[str] = set()
    seen_domains: set[str] = set()  # siti del catalogo già proposti

    # Prima le testate dell'istanza: si aggiungono subito, il feed c'è già. Chi le segue non si dice.
    rows = conn.execute(
        "SELECT f.url, f.kind, f.title, f.site_url, f.icon_url, f.last_status FROM feeds f"
        " WHERE EXISTS (SELECT 1 FROM subscriptions s WHERE s.feed_id = f.id)"
    ).fetchall()
    for r in rows:
        if r["url"] in my_urls or is_private_feed(r["url"], r["last_status"]):
            continue
        domain = catalog.site_domain(r["site_url"] or r["url"])
        points = catalog.score(query, r["title"] or domain, domain)
        if not points:
            continue
        found.append((points + 5, {
            "name": r["title"] or domain,
            "site": r["site_url"] or "",
            "domain": domain,
            "feed": r["url"],
            "kind": r["kind"],
            "icon": proxied_icon(ctx.secret, r["icon_url"]) if r["icon_url"] else None,
            "origin": "instance",
        }))
        seen_urls.add(r["url"])

    for points, o in catalog.search(query, limit=SEARCH_LIMIT * 3):
        if o.feed in my_urls or o.domain in my_domains or (o.feed and o.feed in seen_urls):
            continue
        if o.feed and is_private_feed(o.feed):
            continue
        found.append((points, {
            "name": o.name,
            "site": o.site,
            "domain": o.domain,
            "feed": o.feed or None,
            "kind": "rss",
            "icon": proxied_icon(ctx.secret, o.icon or f"https://{o.domain}/favicon.ico"),
            "origin": "catalog",
            "country": o.country,
            "topic": o.topic,
        }))

    found.sort(key=lambda x: (-x[0], len(x[1]["name"])))
    outlets = []
    instance_domains = {item["domain"] for _, item in found if item["origin"] == "instance"}
    # Da dove arriva una testata non si dice: per chi cerca è una lista sola (#93).
    for _, item in found:
        # I feed dell'istanza ci sono tutti (anche più d'uno dello stesso sito); del catalogo una testata
        # per sito, e solo se nell'istanza quel sito non c'è già.
        if item["origin"] == "catalog":
            if item["domain"] in instance_domains or item["domain"] in seen_domains:
                continue
            seen_domains.add(item["domain"])
        outlets.append({k: v for k, v in item.items() if k != "origin"})
        if len(outlets) >= SEARCH_LIMIT:
            break
    return {"outlets": outlets}


@router.get("")
def sources(user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    return {"sources": list_sources(conn, user.id, ctx.secret), "intervals": INTERVALS, "default_interval": default_interval(ctx)}


class NewSource(BaseModel):
    url: str
    title: str = ""
    folder_id: int | None = None
    interval_min: int | None = None
    tag: str = Field(default="", max_length=60)  # tag da mettere subito: l'argomento, nei consigli dell'AI (#47)


ICON_WAIT_SECONDS = 6


async def quick_icon(conn: sqlite3.Connection, ctx: AppContext, feed_id: int, url: str) -> None:
    """L'icona di una fonte appena aggiunta, subito (#93): quella del catalogo se la testata c'è,
    altrimenti la si cerca per qualche secondo prima di rispondere (poi continua in sottofondo)."""
    known = next((o.icon for o in catalog.load() if o.feed == url and o.icon), "")
    if known:
        with conn:
            conn.execute("UPDATE feeds SET icon_url = ?, icon_checked_at = ? WHERE id = ?", (known, now(), feed_id))
        return
    if ctx.icons is None:
        return
    task = asyncio.create_task(ctx.icons.refresh(feed_id))
    await asyncio.wait({task}, timeout=ICON_WAIT_SECONDS)


@router.post("", status_code=201)
async def add_source(
    body: NewSource, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    try:
        url = normalize_feed_url(normalize_input_url(body.url))
    except FetchError as exc:
        raise HTTPException(status_code=422, detail=exc.message)
    interval = check_interval(body.interval_min, ctx)
    check_folder(conn, user.id, body.folder_id)
    title = " ".join(body.title.split())[:120]

    existing = conn.execute(
        "SELECT s.id FROM subscriptions s JOIN feeds f ON f.id = s.feed_id WHERE s.user_id = ? AND f.url = ?",
        (user.id, url),
    ).fetchone()
    if existing:
        raise HTTPException(status_code=409, detail=tk("Segui già questa fonte."))

    with conn:
        feed_id, created = ensure_feed(conn, url)
    if created:
        # Primo controllo subito: se l'indirizzo non è un feed lo si dice adesso.
        outcome = await ctx.fetcher.fetch_feed(feed_id)
        if not outcome.ok:
            with conn:
                remove_feed_if_orphan(conn, feed_id)
            raise HTTPException(status_code=422, detail=tk("Non riesco ad aggiungere questa fonte. {error}", error=outcome.error))
    if created:
        await quick_icon(conn, ctx, feed_id, url)
    with conn:
        source_id = subscribe(conn, user.id, feed_id, body.folder_id, title, interval)
    if source_id is None:
        raise HTTPException(status_code=409, detail=tk("Segui già questa fonte."))
    if body.tag.strip():
        with conn:
            set_source_tags(conn, user.id, source_id, [body.tag[:30]])
    # Tag proposti subito, dagli articoli appena scaricati (se l'utente li vuole).
    if tagging.wants_auto_tags(conn, user.id):
        tagging.apply_suggestions(conn, source_id)
    # Lo scheduler cerca subito anche l'icona del sito.
    ctx.scheduler.wake()
    return {"source": one_source(conn, user.id, source_id, ctx.secret)}


class SourcePatch(BaseModel):
    title: str | None = None
    folder_id: int | None = None
    interval_min: int | None = None
    # Nazione scelta dall'utente per sé: «IT», "" (nessuna) oppure null (torna a quella automatica).
    country: str | None = None

    @field_validator("country")
    @classmethod
    def _country(cls, v: str | None) -> str | None:
        return check_country(v)


def check_country(v: str | None) -> str | None:
    if v is None:
        return None
    v = v.strip().upper()
    if v and not (len(v) == 2 and v.isalpha()):
        raise ValueError(tk("Nazione non valida: usa il codice di due lettere, per esempio IT."))
    return v


@router.patch("/{source_id}")
def update_source(
    source_id: int, body: SourcePatch, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    row = get_source(conn, user.id, source_id)
    fields = body.model_fields_set
    title = row["custom_title"] if "title" not in fields else " ".join((body.title or "").split())[:120]
    folder_id = row["folder_id"]
    if "folder_id" in fields:
        check_folder(conn, user.id, body.folder_id)
        folder_id = body.folder_id
    interval = row["interval_min"] if body.interval_min is None else check_interval(body.interval_min)
    country = body.country if "country" in fields else row["country_user"]
    with conn:
        conn.execute(
            "UPDATE subscriptions SET title = ?, folder_id = ?, interval_min = ?, country = ? WHERE id = ?",
            (title, folder_id, interval, country, source_id),
        )
        recompute_interval(conn, row["feed_id"])
    return {"source": one_source(conn, user.id, source_id, ctx.secret)}


@router.delete("/{source_id}")
def delete_source(source_id: int, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    row = get_source(conn, user.id, source_id)
    with conn:
        conn.execute("DELETE FROM subscriptions WHERE id = ?", (source_id,))
        recompute_interval(conn, row["feed_id"])
        # Se nessun altro la segue, il feed e i suoi articoli spariscono.
        remove_feed_if_orphan(conn, row["feed_id"])
    return {"ok": True}


@router.post("/{source_id}/refresh")
async def refresh_source(
    source_id: int, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    row = get_source(conn, user.id, source_id)
    outcome = await ctx.fetcher.fetch_feed(row["feed_id"])
    ctx.scheduler.wake()
    return {"source": one_source(conn, user.id, source_id, ctx.secret), "new_articles": outcome.new}


# ---------- Icona ----------


class IconChoice(BaseModel):
    # auto: l'icona trovata in automatico · custom: un'immagine scelta dall'utente · none: le iniziali
    mode: Literal["auto", "custom", "none"]
    url: str = ""


@router.put("/{source_id}/icon")
async def set_icon(
    source_id: int, body: IconChoice, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    """La scelta dell'utente per la sua fonte. L'aggiornamento automatico non la cambia."""
    get_source(conn, user.id, source_id)
    custom = ""
    if body.mode == "custom":
        try:
            custom = normalize_input_url(body.url)
        except FetchError as exc:
            raise HTTPException(status_code=422, detail=exc.message)
        if not await check_image(ctx.http, custom):
            raise HTTPException(
                status_code=422,
                detail=tk("A questo indirizzo non trovo un'immagine utilizzabile (PNG, JPEG, GIF, WebP, AVIF o ICO, al massimo 1 MB)."),
            )
    with conn:
        conn.execute(
            "UPDATE subscriptions SET icon_mode = ?, icon_custom = CASE WHEN ? = 'custom' THEN ? ELSE icon_custom END"
            " WHERE id = ?",
            (body.mode, body.mode, custom, source_id),
        )
    return {"source": one_source(conn, user.id, source_id, ctx.secret)}


@router.post("/{source_id}/icon/refresh")
async def refresh_icon(
    source_id: int, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    """Ripete subito la ricerca automatica dell'icona del sito (vale per chi segue lo stesso feed)."""
    row = get_source(conn, user.id, source_id)
    found = await ctx.icons.refresh(row["feed_id"])
    return {"source": one_source(conn, user.id, source_id, ctx.secret), "found": bool(found)}


@router.post("/refresh")
async def refresh_all(
    user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx)
):
    """Il pulsante «Aggiorna»: controlla subito le fonti dell'utente.

    Aspetta al massimo 25 secondi; i feed più lenti finiscono in sottofondo.
    """
    recent = now() - REFRESH_MIN_SECONDS
    rows = conn.execute(
        "SELECT f.id, f.last_fetch_at FROM subscriptions s JOIN feeds f ON f.id = s.feed_id WHERE s.user_id = ?",
        (user.id,),
    ).fetchall()
    to_fetch = [r["id"] for r in rows if r["last_fetch_at"] is None or r["last_fetch_at"] < recent]
    tasks = [ctx.fetcher.fetch_feed(fid) for fid in to_fetch]
    done, pending = (await asyncio.wait(tasks, timeout=REFRESH_WAIT_SECONDS)) if tasks else (set(), set())
    outcomes = [t.result() for t in done if not t.cancelled() and t.exception() is None]
    ctx.scheduler.wake()
    return {
        "sources": len(rows),
        "checked": len(outcomes),
        "skipped": len(rows) - len(to_fetch),
        "in_progress": len(pending),
        "new_articles": sum(o.new for o in outcomes),
        "errors": sum(1 for o in outcomes if not o.ok),
    }


# ---------- Tag ----------


class SourceTags(BaseModel):
    tags: list[str] = Field(default_factory=list, max_length=30)


@router.put("/{source_id}/tags")
def put_source_tags(
    source_id: int, body: SourceTags, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    """I tag della fonte scelti dall'utente (per nome; quelli nuovi si creano)."""
    get_source(conn, user.id, source_id)
    try:
        with conn:
            set_source_tags(conn, user.id, source_id, body.tags)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"source": one_source(conn, user.id, source_id, ctx.secret)}


@router.post("/{source_id}/tags/suggest")
def suggest_source_tags(
    source_id: int, user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    """Ripete la proposta automatica dei tag (senza rimettere quelli tolti dall'utente)."""
    get_source(conn, user.id, source_id)
    added = tagging.apply_suggestions(conn, source_id)
    return {"source": one_source(conn, user.id, source_id, ctx.secret), "added": added}
