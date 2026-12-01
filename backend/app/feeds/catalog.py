"""Catalogo delle testate (#93): giornali, agenzie e riviste da cercare per nome in Cerca.

Il file `catalog.json` accanto a questo modulo elenca le testate (nome, sito, nazione, lingua,
argomento). Il feed e l'icona di ognuna li trova e li ricontrolla il workflow «Catalogo» con
`scripts/catalog.py`: una testata segnata `broken` (nessun feed che funziona) o con un feed privato
(feeds/private.py) non si propone.
Senza feed, il «+» di Cerca cerca i feed dal sito come quando si incolla un indirizzo.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from .private import is_private_url

CATALOG_FILE = Path(__file__).with_name("catalog.json")


@dataclass(frozen=True)
class Outlet:
    name: str
    site: str
    country: str
    lang: str
    topic: str
    feed: str
    icon: str

    @property
    def domain(self) -> str:
        return site_domain(self.site)


def fold(text: str) -> str:
    """Minuscole, senza accenti e con solo lettere e cifre separate da spazi: «Città» → «citta»."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", text))


def site_domain(url: str) -> str:
    """Il dominio senza «www.»: serve a riconoscere la stessa testata con indirizzi diversi."""
    try:
        host = urlsplit(url if "//" in url else f"https://{url}").hostname or ""
    except ValueError:
        return ""
    return host.lower().removeprefix("www.")


@lru_cache(maxsize=4)
def _load(path: str, mtime: float) -> tuple[Outlet, ...]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    outlets = []
    for row in data.get("outlets", []):
        if row.get("broken") or not row.get("name") or not row.get("site"):
            continue
        if row.get("feed") and is_private_url(row["feed"]):
            continue
        outlets.append(
            Outlet(
                name=row["name"],
                site=row["site"],
                country=row.get("country", ""),
                lang=row.get("lang", ""),
                topic=row.get("topic", ""),
                feed=row.get("feed", ""),
                icon=row.get("icon", ""),
            )
        )
    return tuple(outlets)


@lru_cache(maxsize=4)
def _countries(path: str, mtime: float) -> dict[str, str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for row in data.get("outlets", []):
        # Anche le testate senza feed che funziona: la nazione di un sito non cambia per questo.
        domain = site_domain(row.get("site", ""))
        if domain and row.get("country") and domain not in out:
            out[domain] = row["country"].upper()
    return out


def countries_by_domain(path: Path | None = None) -> dict[str, str]:
    """Dominio del sito → nazione, per tutte le testate del catalogo (#137)."""
    path = path or CATALOG_FILE
    if not path.exists():
        return {}
    return _countries(str(path), path.stat().st_mtime)


def load(path: Path | None = None) -> tuple[Outlet, ...]:
    path = path or CATALOG_FILE
    if not path.exists():
        return ()
    return _load(str(path), path.stat().st_mtime)


def score(query: str, name: str, domain: str = "") -> int:
    """Quanto un nome (o un dominio) somiglia alla ricerca: 0 = per niente, più alto = meglio."""
    q = fold(query)
    if not q:
        return 0
    n = fold(name)
    d = fold(domain)
    if n == q:
        return 100
    if n.startswith(q):
        return 80
    if f" {q}" in f" {n}":
        return 60
    if d.startswith(q) or f" {q}" in f" {d}":
        return 50
    if q in n.replace(" ", "") or q in d.replace(" ", ""):
        return 30
    return 0


def search(query: str, limit: int = 20, path: Path | None = None) -> list[tuple[int, Outlet]]:
    """Le testate del catalogo che somigliano alla ricerca, dalla più simile."""
    found = [(s, o) for o in load(path) if (s := score(query, o.name, o.domain))]
    found.sort(key=lambda x: (-x[0], len(x[1].name)))
    return found[:limit]
