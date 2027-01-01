"""Le query degli articoli visti da un utente: filtri, ricerca, doppioni, paginazione.

Un utente vede gli articoli dei feed che segue, più quelli che ha salvato (anche se nel
frattempo ha smesso di seguire la fonte). Per i doppioni, prima si applicano i filtri e
poi, per ogni notizia, si tiene l'articolo pubblicato per primo.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field, replace

from .text import normalize
from ..i18n import tk

VIEWS = ("tutti", "perte", "nonletti", "video", "salvati")
# Articoli di cui si ha solo l'estratto del feed: il sito non lascia leggere il resto
# (estrazione fallita, oppure saltata perché l'articolo era già vecchio all'arrivo).
PARTIAL_SQL = "a.full_status IN ('failed', 'skipped')"
MAX_SEARCH_WORDS = 8

# Filtri a inclusione ed esclusione del Notiziario (#68). Ogni chiave è «tipo:valore»:
#   t:<id> tag delle fonti, g:<id> gruppo di parole (interessi), f:<id>|f:none cartella,
#   s:<id> fonte (abbonamento), c:<XX> nazione, v video.
# Tag e gruppi sono entrambi «interessi»: tra quelli inclusi ne basta uno. Tra tipi diversi
# devono valere tutti (per esempio un interesse e una fonte). Gli esclusi tolgono sempre.
FILTER_KEY_RE = re.compile(r"^(?:[tgs]:\d{1,12}|f:(?:\d{1,12}|none)|c:[A-Z]{2}|v)$")
MAX_FILTER_KEYS = 60
_KIND = {"t": "interessi", "g": "interessi", "f": "cartelle", "s": "fonti", "c": "nazioni", "v": "tipo"}


def check_filter_keys(values) -> list[str]:
    """Le chiavi dei filtri, pulite e senza doppioni. ValueError se una non è valida."""
    out: list[str] = []
    for raw in values or []:
        key = str(raw).strip()
        if not key:
            continue
        if key.startswith("c:"):
            key = key.upper().replace("C:", "c:", 1)
        if not FILTER_KEY_RE.match(key):
            raise ValueError(tk("Filtro non valido: {key}", key=key))
        if key not in out:
            out.append(key)
    if len(out) > MAX_FILTER_KEYS:
        raise ValueError(tk("Troppi filtri insieme."))
    return out


def _key_sql(key: str) -> tuple[str, list]:
    kind, _, value = key.partition(":")
    if kind == "t":
        return "s.id IN (SELECT subscription_id FROM source_tags WHERE tag_id = ? AND origin != 'rejected')", [int(value)]
    if kind == "g":
        return "m.group_id = ?", [int(value)]
    if kind == "f":
        if value == "none":
            return "(s.id IS NOT NULL AND s.folder_id IS NULL)", []
        return "s.folder_id = ?", [int(value)]
    if kind == "s":
        return "s.id = ?", [int(value)]
    if kind == "c":
        return "COALESCE(s.country, f.country_admin, f.country) = ?", [value]
    return "a.video_id IS NOT NULL", []


@dataclass
class ArticleFilter:
    view: str = "tutti"
    folder: int | None = None
    no_folder: bool = False
    source: int | None = None
    tag: int | None = None
    country: str | None = None
    q: str = ""
    show_muted: bool = False
    dedupe: bool = True
    # Preferenza dell'utente: niente articoli con solo l'estratto. show_partial li mostra lo stesso.
    hide_partial: bool = False
    show_partial: bool = False
    before: int | None = None
    since: int | None = None
    # Notiziario (#68): chiavi incluse ed escluse (vedi FILTER_KEY_RE) e «solo non letti».
    include: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    unread: bool = False
    # Calendario (#129): un giorno, [inizio, fine) in secondi. Per i salvati conta quando li hai
    # salvati, per gli altri quando sono usciti.
    day_start: int | None = None
    day_end: int | None = None

    @property
    def sort_column(self) -> str:
        return "saved_at" if self.view == "salvati" else "published_at"


def fts_query(text: str) -> str | None:
    """Ogni parola cercata deve comparire, anche come inizio di parola: «galass» trova «galassie»."""
    words = normalize(text).split()[:MAX_SEARCH_WORDS]
    if not words:
        return None
    return " ".join(f'"{w}"*' for w in words)


def visible_cte(user_id: int, f: ArticleFilter, muted: bool | None = False) -> tuple[str, list]:
    """CTE «vis»: gli articoli che passano i filtri. muted=None li prende tutti, True solo i silenziati."""
    where = ["(s.id IS NOT NULL OR ua.saved_at IS NOT NULL)"]
    params: list = [user_id, user_id, user_id]
    if f.view == "perte":
        where.append("m.level IS NOT NULL")
    elif f.view == "nonletti":
        where.append("ua.read_at IS NULL")
    elif f.view == "video":
        where.append("a.video_id IS NOT NULL")
    elif f.view == "salvati":
        where.append("ua.saved_at IS NOT NULL")
    if f.folder is not None:
        where.append("s.folder_id = ?")
        params.append(f.folder)
    elif f.no_folder:
        where.append("s.id IS NOT NULL AND s.folder_id IS NULL")
    if f.source is not None:
        where.append("s.id = ?")
        params.append(f.source)
    if f.country is not None:
        # La nazione che vale per l'utente: la sua scelta, quella dell'amministratore o quella automatica.
        where.append("COALESCE(s.country, f.country_admin, f.country) = ?")
        params.append(f.country)
    if f.tag is not None:
        where.append("s.id IN (SELECT subscription_id FROM source_tags WHERE tag_id = ? AND origin != 'rejected')")
        params.append(f.tag)
    if f.q.strip():
        like = "%" + f.q.strip().replace("%", "").replace("_", "") + "%"
        match = fts_query(f.q)
        clause = "s.title LIKE ? OR f.title LIKE ?"
        params += [like, like]
        if match:
            clause = "a.id IN (SELECT rowid FROM articles_fts WHERE articles_fts MATCH ?) OR " + clause
            params.insert(len(params) - 2, match)
        where.append(f"({clause})")
    if f.unread:
        where.append("ua.read_at IS NULL")
    if f.include:
        kinds: dict[str, list[tuple[str, list]]] = {}
        for key in f.include:
            kinds.setdefault(_KIND[key[0]], []).append(_key_sql(key))
        for parts in kinds.values():
            where.append("(" + " OR ".join(sql for sql, _ in parts) + ")")
            for _, p in parts:
                params.extend(p)
    for key in f.exclude:
        sql, p = _key_sql(key)
        where.append(f"NOT COALESCE(({sql}), 0)")
        params.extend(p)
    if f.day_start is not None and f.day_end is not None:
        column = "ua.saved_at" if f.view == "salvati" else "a.published_at"
        where.append(f"{column} >= ? AND {column} < ?")
        params += [f.day_start, f.day_end]
    if f.before is not None:
        where.append("a.published_at <= ?")
        params.append(f.before)
    if f.since is not None:
        where.append("a.published_at >= ?")
        params.append(f.since)
    if f.hide_partial and not f.show_partial and f.view != "salvati":
        # I salvati restano: se l'utente l'ha salvato, lo vuole ritrovare.
        where.append(f"(NOT {PARTIAL_SQL} OR ua.saved_at IS NOT NULL)")
    if muted is True:
        where.append("COALESCE(m.muted, 0) = 1")
    elif muted is False and not f.show_muted and f.view != "salvati":
        where.append("COALESCE(m.muted, 0) = 0")

    sql = (
        "vis AS (SELECT a.id, a.cluster_id, a.published_at, a.video_id, ua.saved_at, ua.read_at,"
        " m.level, s.folder_id, s.id AS sub_id, COALESCE(s.country, f.country_admin, f.country) AS country"
        " FROM articles a JOIN feeds f ON f.id = a.feed_id"
        " LEFT JOIN subscriptions s ON s.feed_id = a.feed_id AND s.user_id = ?"
        " LEFT JOIN user_articles ua ON ua.article_id = a.id AND ua.user_id = ?"
        " LEFT JOIN user_matches m ON m.article_id = a.id AND m.user_id = ?"
        " WHERE " + " AND ".join(where) + ")"
    )
    return sql, params


def ranked_sql(f: ArticleFilter) -> str:
    """CTE «ranked»: con i doppioni uniti, rn = 1 indica l'articolo da mostrare per ogni notizia."""
    if f.dedupe and f.view != "salvati":
        return (
            "ranked AS (SELECT vis.*, ROW_NUMBER() OVER (PARTITION BY cluster_id ORDER BY published_at, id) AS rn,"
            " COUNT(*) OVER (PARTITION BY cluster_id) AS dup FROM vis)"
        )
    return "ranked AS (SELECT vis.*, 1 AS rn, 1 AS dup FROM vis)"


def list_page(
    conn: sqlite3.Connection, user_id: int, f: ArticleFilter, cursor: tuple[int, int] | None, limit: int
) -> tuple[list[sqlite3.Row], tuple[int, int] | None]:
    cte, params = visible_cte(user_id, f)
    col = f.sort_column
    sql = f"WITH {cte}, {ranked_sql(f)} SELECT id, cluster_id, dup, {col} AS sort FROM ranked WHERE rn = 1"
    if cursor:
        sql += f" AND ({col} < ? OR ({col} = ? AND id < ?))"
        params += [cursor[0], cursor[0], cursor[1]]
    sql += f" ORDER BY {col} DESC, id DESC LIMIT ?"
    params.append(limit + 1)
    rows = conn.execute(sql, params).fetchall()
    more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = (rows[-1]["sort"], rows[-1]["id"]) if more and rows else None
    return rows, next_cursor


def count(conn: sqlite3.Connection, user_id: int, f: ArticleFilter, muted: bool | None = False) -> int:
    cte, params = visible_cte(user_id, f, muted)
    return conn.execute(f"WITH {cte}, {ranked_sql(f)} SELECT COUNT(*) FROM ranked WHERE rn = 1", params).fetchone()[0]


def tally(conn: sqlite3.Connection, user_id: int, f: ArticleFilter) -> dict:
    """Quante notizie ha un filtro e quante sono ancora da leggere («X notizie · X da leggere», #66)."""
    cte, params = visible_cte(user_id, f)
    row = conn.execute(
        f"WITH {cte}, {ranked_sql(f)} SELECT COUNT(*) AS total, COALESCE(SUM(read_at IS NULL), 0) AS unread FROM ranked WHERE rn = 1",
        params,
    ).fetchone()
    return {"total": row["total"], "unread": row["unread"]}


def partial_hidden(conn: sqlite3.Connection, user_id: int, f: ArticleFilter) -> int:
    """Quante notizie spariscono dal filtro perché il sito ne dà solo l'estratto."""
    if not f.hide_partial or f.show_partial or f.view == "salvati":
        return 0
    return count(conn, user_id, replace(f, show_partial=True)) - count(conn, user_id, f)


def counts(conn: sqlite3.Connection, user_id: int, f: ArticleFilter) -> dict:
    """I numeri sui filtri del Flusso, per la ricerca in corso."""
    base = ArticleFilter(q=f.q, dedupe=f.dedupe, show_muted=f.show_muted, hide_partial=f.hide_partial, show_partial=f.show_partial)
    cte, params = visible_cte(user_id, base)
    row = conn.execute(
        f"WITH {cte}, {ranked_sql(base)} SELECT COUNT(*) AS tutti,"
        " COALESCE(SUM(level IS NOT NULL), 0) AS perte,"
        " COALESCE(SUM(read_at IS NULL), 0) AS nonletti,"
        " COALESCE(SUM(video_id IS NOT NULL), 0) AS video"
        " FROM ranked WHERE rn = 1",
        params,
    ).fetchone()
    folders = conn.execute(
        f"WITH {cte}, {ranked_sql(base)} SELECT folder_id, COUNT(*) AS n FROM ranked WHERE rn = 1 GROUP BY folder_id",
        params,
    ).fetchall()
    tags = conn.execute(
        f"WITH {cte}, {ranked_sql(base)} SELECT st.tag_id, COUNT(*) AS n FROM ranked"
        " JOIN source_tags st ON st.subscription_id = ranked.sub_id AND st.origin != 'rejected'"
        " WHERE rn = 1 GROUP BY st.tag_id",
        params,
    ).fetchall()
    countries = conn.execute(
        f"WITH {cte}, {ranked_sql(base)} SELECT country, COUNT(*) AS n FROM ranked WHERE rn = 1 AND country != '' GROUP BY country",
        params,
    ).fetchall()
    saved = count(conn, user_id, ArticleFilter(view="salvati", q=f.q))
    return {
        "tutti": row["tutti"],
        "perte": row["perte"],
        "nonletti": row["nonletti"],
        "video": row["video"],
        "salvati": saved,
        "folders": {str(r["folder_id"]): r["n"] for r in folders if r["folder_id"] is not None},
        "no_folder": next((r["n"] for r in folders if r["folder_id"] is None), 0),
        "tags": {str(r["tag_id"]): r["n"] for r in tags},
        "countries": {r["country"]: r["n"] for r in countries},
        "hidden": count(conn, user_id, base, muted=True) if not f.show_muted else 0,
    }


def is_visible(conn: sqlite3.Connection, user_id: int, article_id: int) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM articles a"
            " LEFT JOIN subscriptions s ON s.feed_id = a.feed_id AND s.user_id = ?"
            " LEFT JOIN user_articles ua ON ua.article_id = a.id AND ua.user_id = ?"
            " WHERE a.id = ? AND (s.id IS NOT NULL OR ua.saved_at IS NOT NULL)",
            (user_id, user_id, article_id),
        ).fetchone()
        is not None
    )


def article_rows(conn: sqlite3.Connection, user_id: int, ids: list[int], full: bool = False) -> dict[int, sqlite3.Row]:
    if not ids:
        return {}
    marks = ",".join("?" * len(ids))
    content = ", a.content_html, a.full_html, a.full_status, a.categories" if full else ""
    rows = conn.execute(
        "SELECT a.id, a.cluster_id, a.url, a.title, a.author, a.excerpt, a.image_url, a.video_id, a.word_count,"
        " a.published_at, f.kind, f.title AS feed_title, f.site_url, f.icon_url, s.id AS sub_id, s.title AS sub_title,"
        " s.folder_id, s.icon_mode, s.icon_custom,"
        f" ua.read_at, ua.saved_at, m.keyword, m.level, COALESCE(m.muted, 0) AS muted, g.name AS group_name{content}"
        " FROM articles a JOIN feeds f ON f.id = a.feed_id"
        " LEFT JOIN subscriptions s ON s.feed_id = a.feed_id AND s.user_id = ?"
        " LEFT JOIN user_articles ua ON ua.article_id = a.id AND ua.user_id = ?"
        " LEFT JOIN user_matches m ON m.article_id = a.id AND m.user_id = ?"
        " LEFT JOIN word_groups g ON g.id = m.group_id"
        f" WHERE a.id IN ({marks})",
        [user_id, user_id, user_id, *ids],
    ).fetchall()
    return {r["id"]: r for r in rows}


def also_on(conn: sqlite3.Connection, user_id: int, clusters: dict[int, int]) -> dict[int, list[sqlite3.Row]]:
    """Per ogni notizia unita (cluster → articolo mostrato), le altre fonti che la riportano."""
    if not clusters:
        return {}
    marks = ",".join("?" * len(clusters))
    rows = conn.execute(
        "SELECT a.id, a.cluster_id, a.published_at, s.id AS sub_id, COALESCE(NULLIF(s.title, ''), NULLIF(f.title, ''), f.url) AS title, a.url,"
        " s.folder_id, s.icon_mode, s.icon_custom, f.icon_url"
        " FROM articles a JOIN feeds f ON f.id = a.feed_id"
        " JOIN subscriptions s ON s.feed_id = a.feed_id AND s.user_id = ?"
        f" WHERE a.cluster_id IN ({marks}) ORDER BY a.published_at, a.id",
        [user_id, *clusters.keys()],
    ).fetchall()
    out: dict[int, list[sqlite3.Row]] = {}
    for r in rows:
        if clusters.get(r["cluster_id"]) == r["id"]:
            continue
        out.setdefault(r["cluster_id"], []).append(r)
    return out
