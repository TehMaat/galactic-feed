#!/usr/bin/env python3
"""Catalogo delle testate di Cerca (#93): trova e controlla i feed.

    python3 scripts/catalog.py risolvi            # trova feed e icona delle testate senza feed o con il feed guasto
    python3 scripts/catalog.py risolvi --tutte    # li ricontrolla per tutte le testate
    python3 scripts/catalog.py controlla          # ricontrolla i feed e segna quelli che non rispondono
    python3 scripts/catalog.py conta              # quante testate, con feed, senza, guaste

Usa la stessa ricerca dei feed dell'app (backend/app/feeds/discovery.py), quindi serve la rete: lo fa
girare il workflow «Catalogo» su GitHub. Scrive in backend/app/feeds/catalog.json i campi feed, icon,
checked e broken (con il motivo in error); nome, sito, nazione, lingua e argomento si scrivono a mano.

Feed scritti a mano (#138): per i giornali che dalla home non dicono il loro feed, l'indirizzo si scrive
nel campo feed. risolvi lo controlla per primo e cerca dal sito solo se non risponde con un feed
valido; finché non passa il controllo la testata resta segnata broken e non compare in Cerca.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

CATALOG = ROOT / "backend" / "app" / "feeds" / "catalog.json"
# Il resoconto per la descrizione della PR «Catalogo aggiornato»: solo numeri, niente nomi di testate.
REPORT = ROOT / "catalog-report.md"
CONCURRENCY = 12
FIELDS = ("name", "site", "country", "lang", "topic", "feed", "icon", "checked", "broken", "error")


def read() -> tuple[dict, list[dict]]:
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    return data, data["outlets"]


def write(data: dict, outlets: list[dict]) -> None:
    """Una testata per riga, così le differenze nelle PR si leggono."""
    lines = []
    for o in outlets:
        row = {k: o[k] for k in FIELDS if k in o}
        lines.append("    " + json.dumps(row, ensure_ascii=False))
    head = json.dumps({"about": data.get("about", "")}, ensure_ascii=False, indent=2)[:-2]
    CATALOG.write_text(head + ',\n  "outlets": [\n' + ",\n".join(lines) + "\n  ]\n}\n", encoding="utf-8")


def client():
    from app.config import Settings
    from app.feeds.net import make_client

    return make_client(Settings.from_env(), block_private=lambda: True)


def best(candidates):
    """Il feed principale: quello con più articoli fra quelli che non sono commenti o una sola rubrica."""
    return max(candidates, key=lambda c: (c.items, c.per_week or 0))


async def resolve_one(http, outlet: dict) -> None:
    from app.feeds.discovery import NothingFound, discover
    from app.feeds.icons import find_icon
    from app.feeds.net import FetchError
    from app.feeds.private import is_private_feed

    # Prima il feed che c'è già (scritto a mano o trovato prima): se funziona si tiene.
    if outlet.get("feed") and not is_private_feed(outlet["feed"]) and await check_one(http, outlet):
        if not outlet.get("icon"):
            try:
                outlet["icon"] = await find_icon(http, {"url": outlet["feed"], "site_url": outlet["site"], "kind": "rss"})
            except Exception:  # noqa: BLE001 - l'icona è facoltativa
                pass
        return
    try:
        candidates = [c for c in await discover(http, outlet["site"]) if not is_private_feed(c.url)]
        if not candidates:
            raise NothingFound("Solo feed privati.")
        chosen = best(candidates)
        outlet["feed"] = chosen.url
        outlet.pop("broken", None)
        outlet.pop("error", None)
        try:
            outlet["icon"] = await find_icon(http, {"url": chosen.url, "site_url": chosen.site_url or outlet["site"], "kind": chosen.kind})
        except Exception:  # noqa: BLE001 - l'icona è facoltativa
            outlet["icon"] = outlet.get("icon", "")
    except (NothingFound, FetchError) as exc:
        outlet["broken"] = True
        outlet["error"] = getattr(exc, "message", str(exc))[:200]
    except Exception as exc:  # noqa: BLE001 - una testata non ferma le altre
        outlet["broken"] = True
        outlet["error"] = f"{type(exc).__name__}: {exc}"[:200]
    outlet["checked"] = date.today().isoformat()


async def check_one(http, outlet: dict) -> bool:
    """True se il feed risponde ancora con un feed valido."""
    from app.feeds.discovery import _try_parse
    from app.feeds.net import FetchError, fetch

    try:
        got = await fetch(http, outlet["feed"])
        ok = got.status == 304 or _try_parse(got.url, got.content, got.content_type) is not None
        error = "" if ok else "La risposta non è più un feed RSS o Atom."
    except FetchError as exc:
        ok, error = False, exc.message
    except Exception as exc:  # noqa: BLE001
        ok, error = False, f"{type(exc).__name__}: {exc}"
    outlet["checked"] = date.today().isoformat()
    if ok:
        outlet.pop("broken", None)
        outlet.pop("error", None)
    else:
        outlet["broken"] = True
        outlet["error"] = error[:200]
    return ok


async def run(work, outlets: list[dict]) -> list:
    sem = asyncio.Semaphore(CONCURRENCY)
    async with client() as http:

        async def one(o):
            async with sem:
                return await asyncio.wait_for(work(http, o), timeout=90)

        results = await asyncio.gather(*(one(o) for o in outlets), return_exceptions=True)
    for o, r in zip(outlets, results):
        if isinstance(r, Exception):
            o["broken"] = True
            o["error"] = f"{type(r).__name__}"[:200]
            o["checked"] = date.today().isoformat()
    return results


def count(outlets: list[dict]) -> str:
    total = len(outlets)
    ok = sum(1 for o in outlets if o.get("feed") and not o.get("broken"))
    broken = sum(1 for o in outlets if o.get("broken"))
    todo = total - ok - broken
    return f"{total} testate: {ok} con un feed, {broken} senza feed che funzioni, {todo} da cercare."


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("risolvi")
    r.add_argument("--tutte", action="store_true", help="ricerca il feed anche per le testate che lo hanno")
    sub.add_parser("controlla")
    sub.add_parser("conta")
    args = parser.parse_args(argv)

    data, outlets = read()
    if args.cmd == "conta":
        print(count(outlets))
        return 0
    if args.cmd == "risolvi":
        todo = [o for o in outlets if args.tutte or not o.get("feed") or o.get("broken")]
        print(f"Cerco il feed di {len(todo)} testate…")
        asyncio.run(run(resolve_one, todo))
        write(data, outlets)
        print(count(outlets))
        return 0

    # controlla: i feed che prima funzionavano e ora no finiscono nel resoconto per la issue.
    todo = [o for o in outlets if o.get("feed") and not o.get("broken")]
    print(f"Controllo {len(todo)} feed…")
    asyncio.run(run(check_one, todo))
    gone = [o for o in todo if o.get("broken")]
    write(data, outlets)
    REPORT.write_text(
        f"Controllo settimanale del catalogo delle testate (#93): {len(gone)} feed non rispondono più "
        "e sono segnati `broken` (non compaiono in Cerca finché `scripts/catalog.py risolvi` non ne trova uno "
        f"nuovo).\n\n{count(outlets)}\n",
        encoding="utf-8",
    )
    print(count(outlets), f"{len(gone)} feed non rispondono più.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
