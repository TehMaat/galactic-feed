"""Scheduler interno: ogni minuto controlla i feed in scadenza e completa i testi.

Non serve cron né un altro container: è un ciclo asincrono che parte con il server.
Le azioni dell'utente (aggiungi fonte, aggiorna) lo svegliano subito con wake().
"""

from __future__ import annotations

import asyncio
import logging

from ..db import now
from ..reading import edition, tagging
from . import geo

log = logging.getLogger("galactic_feed.scheduler")

TICK_SECONDS = 60
DUE_BATCH = 100
CLEANUP_EVERY = 6 * 3600


class Scheduler:
    def __init__(self, ctx, tick: int = TICK_SECONDS):
        self.ctx = ctx
        self.tick = tick
        self._event = asyncio.Event()
        self._task: asyncio.Task | None = None
        self._last_cleanup = 0
        self.last_run_at: int | None = None

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._loop(), name="scheduler")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    def wake(self) -> None:
        self._event.set()

    async def _loop(self) -> None:
        while True:
            try:
                await self.run_once()
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("Errore nello scheduler")
            try:
                await asyncio.wait_for(self._event.wait(), self.tick)
            except TimeoutError:
                pass
            self._event.clear()

    def _due_feeds(self) -> list[int]:
        with self.ctx.db.session() as conn:
            rows = conn.execute(
                "SELECT id FROM feeds WHERE next_fetch_at <= ?"
                " AND EXISTS (SELECT 1 FROM subscriptions s WHERE s.feed_id = feeds.id)"
                " ORDER BY next_fetch_at LIMIT ?",
                (now(), DUE_BATCH),
            ).fetchall()
        return [r["id"] for r in rows]

    def _suggest_tags(self) -> None:
        with self.ctx.db.session() as conn:
            tagging.run_due(conn)
            # Lingua e nazione dei feed seguiti prima che l'app le riconoscesse.
            geo.backfill(conn)

    async def run_once(self) -> None:
        self.last_run_at = now()
        due = await asyncio.to_thread(self._due_feeds)
        if due:
            await asyncio.gather(*(self.ctx.fetcher.fetch_feed(fid) for fid in due), return_exceptions=True)
        # Testi completi a piccoli lotti, finché ce ne sono.
        for _ in range(5):
            if not await self.ctx.extractor.extract_pending():
                break
        # Icone dei siti: quelle delle fonti nuove e quelle da ricontrollare (ogni 7 giorni).
        if self.ctx.icons:
            await self.ctx.icons.run_due()
        # Tag proposti per le fonti che non li hanno ancora (per esempio importate con l'OPML).
        await asyncio.to_thread(self._suggest_tags)
        # Filtro AI sugli articoli nuovi, prima di comporre le edizioni.
        if self.ctx.relevance:
            await self.ctx.relevance.run()
        # Notifiche delle notizie importanti appena arrivate.
        if self.ctx.notifier:
            await self.ctx.notifier.notify_news()
        # Edizioni arrivate all'orario.
        made = await asyncio.to_thread(edition.run_due, self.ctx)
        for user_id, edition_id in made:
            await self.ctx.hooks.emit_edition_ready(user_id, edition_id)
        # Pezzi dell'Edizione come giornale (#92): in sottofondo, un modello locale può metterci molto.
        if self.ctx.stories:
            self.ctx.stories.kick()
        if now() - self._last_cleanup > CLEANUP_EVERY:
            self._last_cleanup = now()
            await asyncio.to_thread(cleanup, self.ctx)


SAVED = "EXISTS (SELECT 1 FROM user_articles ua WHERE ua.article_id = articles.id AND ua.saved_at IS NOT NULL)"


def cleanup(ctx) -> None:
    """Toglie gli articoli troppo vecchi, i feed che nessuno segue più e le sessioni scadute. I salvati restano sempre."""
    limit = now() - ctx.instance.get("retention_days") * 86400
    with ctx.db.session() as conn, conn:
        conn.execute(f"DELETE FROM articles WHERE published_at < ? AND fetched_at < ? AND NOT {SAVED}", (limit, limit))
        orphan = "NOT EXISTS (SELECT 1 FROM subscriptions s WHERE s.feed_id = articles.feed_id)"
        conn.execute(f"DELETE FROM articles WHERE {orphan} AND NOT {SAVED}")
        conn.execute(
            "DELETE FROM feeds WHERE NOT EXISTS (SELECT 1 FROM subscriptions s WHERE s.feed_id = feeds.id)"
            " AND NOT EXISTS (SELECT 1 FROM articles a WHERE a.feed_id = feeds.id)"
        )
        # Sessioni scadute (soprattutto quelle senza «Ricordami», che durano poche ore).
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now(),))
