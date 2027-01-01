"""Quando mandare le notifiche, e a chi.

- Notizie importanti: ogni giro dello scheduler (dopo il download dei feed e il filtro AI),
  per ogni utente con almeno un dispositivo iscritto, le notizie «per te» arrivate da poco
  nelle cartelle che ha scelto come importanti, non lette e mai notificate. Più notizie
  insieme diventano una notifica sola; al massimo una ogni THROTTLE secondi per utente.
- Edizione pronta: se l'utente lo vuole, appena il server la compone.
- App Android (#99): non riceve invii, passa a ritirare le sue notifiche ogni 15 minuti. Restano in
  app_queue fino al ritiro, al massimo un giorno. Con Firebase (#101, fcm.py) il server lo sveglia subito.
Ogni notifica porta il numero di non letti, che il service worker mette sull'icona.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from urllib.parse import urlsplit

import httpx

from ..api.common import prefs_with_defaults
from ..db import now
from ..reading import query
from ..reading.query import ArticleFilter
from ..i18n import t, user_lang
from ..reading.edition import display_name
from . import fcm
from .webpush import Subscription, Vapid, send

log = logging.getLogger("galactic_feed.push")

THROTTLE = 10 * 60
RECENT = 3 * 3600
MAX_FAILURES = 5
QUEUE_SECONDS = 24 * 3600
DEVICE_SECONDS = 90 * 24 * 3600  # un telefono che non passa più si dimentica


def unread_count(conn: sqlite3.Connection, user_id: int, dedupe: bool = True, hide_partial: bool = False) -> int:
    return query.count(conn, user_id, ArticleFilter(view="nonletti", dedupe=dedupe, hide_partial=hide_partial))


def news_data(rows: list, lang: str) -> dict:
    """La notifica di una o più notizie: una sola dice fonte e titolo, più di una un elenco."""
    if len(rows) == 1:
        r = rows[0]
        return {"title": r["source"], "body": r["title"], "url": f"/?a={r['id']}", "tag": f"art-{r['id']}"}
    lines = [f"• {r['title']}" for r in rows[:3]]
    if len(rows) > 3:
        lines.append(t("e altre {n}", lang, n=len(rows) - 3))
    return {"title": t("{n} notizie per te", lang, n=len(rows)), "body": "\n".join(lines), "url": "/", "tag": "notizie"}


class Notifier:
    def __init__(self, ctx):
        self.ctx = ctx
        self.vapid: Vapid | None = None
        self.client: httpx.AsyncClient | None = None
        self.fcm: fcm.Fcm | None = None
        self.last_sent: dict[int, int] = {}

    def start(self) -> None:
        settings = self.ctx.settings
        if settings.public_url.startswith("https://"):
            subject = settings.public_url
        else:
            # Apple (Safari, iPhone, iPad, Mac) può rifiutare gli invii senza un contatto valido.
            subject = "mailto:admin@galactic-feed.invalid"
            log.warning("PUBLIC_URL non è un indirizzo https: le notifiche su Safari e iPhone potrebbero non arrivare.")
        self.vapid = Vapid.load_or_create(settings.data_dir / "vapid.pem", subject)
        self.client = httpx.AsyncClient(timeout=15, follow_redirects=False)
        self.fcm = fcm.Fcm(self.ctx, self.client)

    async def close(self) -> None:
        if self.client:
            await self.client.aclose()

    # ---- invio ----

    async def send_to_user(
        self, user_id: int, data: dict, urgency: str = "normal", endpoint: str | None = None,
        articles: list[int] | None = None,
    ) -> tuple[int, list[str]]:
        sql = "SELECT id, endpoint, p256dh, auth FROM push_subscriptions WHERE user_id = ?"
        params: list = [user_id]
        if endpoint is not None:
            sql += " AND endpoint = ?"
            params.append(endpoint)
        with self.ctx.db.session() as conn:
            subs = [Subscription(r["id"], r["endpoint"], r["p256dh"], r["auth"]) for r in conn.execute(sql, params)]
        sent, errors = 0, []
        if endpoint is None:
            with self.ctx.db.session() as conn, conn:
                sent += self.enqueue(conn, user_id, data, articles)
            if sent:
                await self.fcm.wake(user_id)
        for sub in subs:
            outcome = await send(self.client, self.vapid, sub, data, urgency)
            with self.ctx.db.session() as conn, conn:
                if outcome.ok:
                    sent += 1
                    conn.execute("UPDATE push_subscriptions SET last_ok_at = ?, failures = 0 WHERE id = ?", (now(), sub.id))
                elif outcome.gone:
                    conn.execute("DELETE FROM push_subscriptions WHERE id = ?", (sub.id,))
                else:
                    log.warning("Notifica non consegnata a %s: %s", urlsplit(sub.endpoint).hostname, outcome.message)
                    errors.append(outcome.message)
                    conn.execute("UPDATE push_subscriptions SET failures = failures + 1 WHERE id = ?", (sub.id,))
                    conn.execute("DELETE FROM push_subscriptions WHERE id = ? AND failures >= ?", (sub.id, MAX_FAILURES))
        if sent:
            self.last_sent[user_id] = now()
        return sent, errors

    # ---- app Android ----

    @staticmethod
    def enqueue(conn: sqlite3.Connection, user_id: int, data: dict, articles: list[int] | None = None, device: int | None = None) -> int:
        """Mette la notifica in coda per i telefoni dell'utente (o per uno solo). Dice per quanti."""
        ts = now()
        conn.execute("DELETE FROM app_queue WHERE created_at < ?", (ts - QUEUE_SECONDS,))
        conn.execute("DELETE FROM app_devices WHERE last_seen_at < ?", (ts - DEVICE_SECONDS,))
        cur = conn.execute(
            "INSERT INTO app_queue (device_id, data, articles, created_at)"
            " SELECT id, ?, ?, ? FROM app_devices WHERE user_id = ? AND (? IS NULL OR id = ?)",
            (json.dumps(data, ensure_ascii=False), json.dumps(articles) if articles else "", ts, user_id, device, device),
        )
        return cur.rowcount

    def collect(self, conn: sqlite3.Connection, device_id: int, user_id: int, after: int, fcm_token: str | None = None) -> dict:
        """Le notifiche che il telefono non ha ancora: quelle fino a «after» le ha già mostrate.

        Le notizie arrivate tra un controllo e l'altro diventano una notifica sola, senza quelle
        già lette; delle altre con lo stesso tag vale l'ultima. Insieme viaggiano i dati di Firebase:
        il server dice se le notifiche immediate sono accese e con che progetto, il telefono manda il
        suo indirizzo.
        """
        ts = now()
        with conn:
            conn.execute("UPDATE app_devices SET last_seen_at = ? WHERE id = ?", (ts, device_id))
            conn.execute("DELETE FROM app_queue WHERE device_id = ? AND (id <= ? OR created_at < ?)", (device_id, after, ts - QUEUE_SECONDS))
            if fcm_token is not None:
                conn.execute("UPDATE app_devices SET fcm_token = ? WHERE id = ?", (fcm_token, device_id))
        firebase = fcm.load(conn, self.ctx.secret)
        rows = conn.execute("SELECT id, data, articles FROM app_queue WHERE device_id = ? ORDER BY id", (device_id,)).fetchall()
        prefs = prefs_with_defaults(json.loads(conn.execute("SELECT prefs FROM users WHERE id = ?", (user_id,)).fetchone()["prefs"] or "{}"))
        ids = [i for r in rows if r["articles"] for i in json.loads(r["articles"])]
        out: dict[str, dict] = {}
        if ids:
            unread = conn.execute(
                "SELECT a.id, a.title, COALESCE(NULLIF(s.title, ''), NULLIF(f.title, ''), f.url) AS source"
                " FROM articles a JOIN feeds f ON f.id = a.feed_id"
                " JOIN subscriptions s ON s.feed_id = a.feed_id AND s.user_id = ?"
                " LEFT JOIN user_articles ua ON ua.article_id = a.id AND ua.user_id = ?"
                f" WHERE ua.read_at IS NULL AND a.id IN ({','.join('?' * len(ids))}) ORDER BY a.published_at DESC",
                [user_id, user_id, *ids],
            ).fetchall()
            if unread:
                out["notizie"] = news_data(unread, user_lang(prefs))
        for r in rows:
            if not r["articles"]:
                data = json.loads(r["data"])
                out[data.get("tag") or f"n-{r['id']}"] = data
        return {
            "notifications": [
                {
                    "title": d["title"], "body": d.get("body", ""), "url": d.get("url", "/"), "tag": d.get("tag") or key,
                    "channel": "edizione" if d.get("tag") == "edizione" else "notizie",
                }
                for key, d in out.items()
            ],
            "last": rows[-1]["id"] if rows else after,
            "fcm": firebase.app if firebase.ready else None,
            "badge": unread_count(conn, user_id, prefs["dedupe"], prefs["hide_partial"]),
        }

    # ---- notizie importanti ----

    def _users(self, conn: sqlite3.Connection) -> list[tuple[int, dict, int]]:
        rows = conn.execute(
            "SELECT u.id, u.prefs, MIN(p.created_at) AS since FROM users u"
            " JOIN (SELECT user_id, created_at FROM push_subscriptions UNION ALL SELECT user_id, created_at FROM app_devices) p"
            " ON p.user_id = u.id WHERE u.disabled = 0 GROUP BY u.id"
        ).fetchall()
        out = []
        for r in rows:
            try:
                prefs = prefs_with_defaults(json.loads(r["prefs"] or "{}"))
            except ValueError:
                continue
            if prefs["notify_folders"]:
                out.append((r["id"], prefs, r["since"]))
        return out

    def pending_news(
        self, conn: sqlite3.Connection, user_id: int, folders: list[str], since: int, ts: int, hide_partial: bool = False
    ) -> list[sqlite3.Row]:
        ids = [int(f) for f in folders if f.isdigit()]
        clause = []
        params: list = []
        if ids:
            clause.append(f"s.folder_id IN ({','.join('?' * len(ids))})")
            params += ids
        if "none" in folders:
            clause.append("s.folder_id IS NULL")
        if not clause:
            return []
        # Con la preferenza attiva si notifica solo quando il testo completo c'è: gli articoli ancora
        # da estrarre arrivano a un giro successivo, quelli con solo l'estratto non arrivano mai.
        full_only = " AND a.full_status IN ('none', 'ok')" if hide_partial else ""
        return conn.execute(
            "SELECT a.id, a.title, COALESCE(NULLIF(s.title, ''), NULLIF(f.title, ''), f.url) AS source, m.level"
            " FROM articles a JOIN feeds f ON f.id = a.feed_id"
            " JOIN subscriptions s ON s.feed_id = a.feed_id AND s.user_id = ?"
            " JOIN user_matches m ON m.article_id = a.id AND m.user_id = ? AND m.level IS NOT NULL AND m.muted = 0"
            " LEFT JOIN user_articles ua ON ua.article_id = a.id AND ua.user_id = ?"
            " LEFT JOIN push_sent p ON p.article_id = a.id AND p.user_id = ?"
            " WHERE a.fetched_at >= ? AND a.published_at >= ? AND ua.read_at IS NULL AND p.article_id IS NULL"
            " AND (a.cluster_id IS NULL OR a.cluster_id = a.id)"
            f" AND ({' OR '.join(clause)}){full_only}"
            " ORDER BY m.level = 'alta' DESC, a.published_at DESC LIMIT 20",
            [user_id, user_id, user_id, user_id, max(since, ts - RECENT), ts - 24 * 3600, *params],
        ).fetchall()

    async def notify_news(self, ts: int | None = None) -> int:
        """Un giro: restituisce quante notifiche ha mandato."""
        if not self.vapid:
            return 0
        ts = ts or now()
        sent_total = 0
        with self.ctx.db.session() as conn:
            users = self._users(conn)
        for user_id, prefs, since in users:
            if ts - self.last_sent.get(user_id, 0) < THROTTLE:
                continue
            with self.ctx.db.session() as conn:
                rows = self.pending_news(conn, user_id, prefs["notify_folders"], since, ts, prefs["hide_partial"])
                if not rows:
                    continue
                badge = unread_count(conn, user_id, prefs["dedupe"], prefs["hide_partial"])
            data = {**news_data(rows, user_lang(prefs)), "badge": badge}
            urgency = "high" if any(r["level"] == "alta" for r in rows) else "normal"
            sent, _ = await self.send_to_user(user_id, data, urgency, articles=[r["id"] for r in rows])
            if sent:
                sent_total += 1
                with self.ctx.db.session() as conn, conn:
                    conn.executemany(
                        "INSERT OR IGNORE INTO push_sent (user_id, article_id, sent_at) VALUES (?, ?, ?)",
                        [(user_id, r["id"], ts) for r in rows],
                    )
        return sent_total

    # ---- Edizione ----

    async def edition_ready(self, user_id: int, edition_id: int) -> None:
        if not self.vapid:
            return
        with self.ctx.db.session() as conn:
            row = conn.execute(
                "SELECT u.prefs, e.slot, e.stats, c.name, COALESCE(c.notify, 1) AS notify,"
                " (SELECT COUNT(*) FROM edition_configs x WHERE x.user_id = e.user_id) AS configs"
                " FROM editions e JOIN users u ON u.id = e.user_id LEFT JOIN edition_configs c ON c.id = e.config_id"
                " WHERE e.id = ?",
                (edition_id,),
            ).fetchone()
            has_device = conn.execute(
                "SELECT 1 FROM push_subscriptions WHERE user_id = ? UNION ALL SELECT 1 FROM app_devices WHERE user_id = ? LIMIT 1",
                (user_id, user_id),
            ).fetchone()
            if not row or not has_device:
                return
            prefs = prefs_with_defaults(json.loads(row["prefs"] or "{}"))
            # Interruttore generale (Impostazioni → Notifiche) e quello di ogni Edizione.
            if not prefs["notify_edition"] or not row["notify"]:
                return
            selected = json.loads(row["stats"] or "{}").get("selected", 0)
            badge = unread_count(conn, user_id, prefs["dedupe"], prefs["hide_partial"])
        lang = user_lang(prefs)
        body = t("{n} notizie scelte per te.", lang, n=selected) if selected != 1 else t("1 notizia scelta per te.", lang)
        # Con più Edizioni la notifica dice quale.
        if row["name"] and row["configs"] > 1:
            title = t("«{name}» è pronta", lang, name=display_name(row["name"], lang))
        else:
            title = t("L'Edizione delle {slot} è pronta", lang, slot=row["slot"])
        await self.send_to_user(
            user_id,
            {"title": title, "body": body, "url": "/", "tag": "edizione", "badge": badge},
        )
