"""Nazione e lingua di una fonte, proposte in automatico (issue #20, rese più affidabili con #137).

- Lingua: quella dei titoli, indovinata dalle parole più comuni (italiano, inglese, francese,
  tedesco, spagnolo, portoghese); se i titoli non bastano, quella dichiarata dal feed (<language>,
  xml:lang) o dalla pagina del sito (<html lang>, og:locale).
- Nazione, nell'ordine:
  1. quella della testata nel catalogo (#93), se il sito o il feed ci sono;
  2. il dominio nazionale (.it, .co.uk, .de…), tranne quelli usati come generici (.tv, .fm, .ai…);
  3. la regione della lingua dichiarata dalla pagina del sito («it-IT», «it_IT»), poi quella del
     feed («en-US»), ma solo se è la stessa lingua dei titoli: molti feed dichiarano «en-US» per
     abitudine anche se scrivono in italiano;
  4. la lingua, quando è parlata quasi solo in una nazione (it → IT). L'inglese, lo spagnolo, il
     portoghese, il francese e il tedesco da soli non dicono la nazione: resta vuota, meglio che
     sbagliata.
La nazione scelta a mano (dall'utente o dall'amministratore) sta in altre colonne e vince sempre.
"""

from __future__ import annotations

import re
from collections import Counter
from urllib.parse import urlsplit

from ..reading.text import normalize
from . import catalog

# Domini nazionali che non coincidono con il codice ISO, più i secondi livelli comuni.
TLD_COUNTRY = {"uk": "GB", "eu": ""}
# I generici, più i domini nazionali che i siti usano come generici (.tv, .fm, .ai, .st…).
GENERIC_TLDS = {
    "com", "org", "net", "info", "io", "co", "eu", "app", "dev", "news", "blog", "xyz", "online", "site", "media",
    "biz", "int", "edu", "gov", "mil",
    "tv", "me", "fm", "ai", "st", "ly", "gg", "to", "cc", "ws", "is", "am", "im", "sh", "so", "vc", "la", "nu",
    "tk", "ac", "re", "pw", "cx", "gl", "mu", "sc", "lol", "one", "live", "world", "today", "press", "tech",
}
# Lingue parlate quasi solo in una nazione. Non ci sono l'inglese, lo spagnolo, il portoghese, il
# francese e il tedesco: dicono la nazione solo con la regione («es-MX») o con il dominio.
LANGUAGE_COUNTRY = {"it": "IT", "nl": "NL", "ja": "JP", "pl": "PL", "sv": "SE", "da": "DK", "fi": "FI", "el": "GR", "cs": "CZ", "hu": "HU", "ro": "RO", "ko": "KR", "uk": "UA", "tr": "TR", "no": "NO", "nb": "NO", "sk": "SK", "sl": "SI", "hr": "HR", "bg": "BG", "lt": "LT", "lv": "LV", "et": "EE", "he": "IL", "th": "TH", "vi": "VN", "id": "ID"}

STOPWORDS = {
    "it": "il lo la gli le di del della dei che per con una un non sono anche come più nel alla questo".split(),
    "en": "the of and to in for on with is are this that from by at how why what new will".split(),
    "fr": "le la les des du de et pour avec une dans est sur pas qui plus aux par".split(),
    "de": "der die das und den mit von für ist ein eine nicht auf dem des im zu".split(),
    "es": "el la los las de del y para con una por que en es más se como".split(),
    "pt": "o a os as de do da e para com uma em que não no na por mais".split(),
}
_CODE = re.compile(r"^[a-z]{2,3}$")


def clean_language(value: str | None) -> str:
    """«it-IT» → «it»; quello che non è un codice di lingua diventa ""."""
    code = (value or "").strip().lower().replace("_", "-").split("-")[0]
    return code if _CODE.match(code) else ""


def language_region(value: str | None) -> str:
    """«en-US» → «US»."""
    parts = (value or "").strip().replace("_", "-").split("-")
    return parts[1].upper() if len(parts) > 1 and len(parts[1]) == 2 and parts[1].isalpha() else ""


def guess_language(titles: list[str]) -> str:
    """La lingua dei titoli, dalle parole più comuni. "" se non è chiaro."""
    words = Counter(w for t in titles for w in normalize(t).split())
    scores = {lang: sum(words[w] for w in sw) for lang, sw in STOPWORDS.items()}
    best = max(scores, key=scores.get)
    second = sorted(scores.values())[-2]
    return best if scores[best] >= 3 and scores[best] >= 1.5 * max(second, 1) else ""


def country_from_host(url: str) -> str:
    host = (urlsplit(url or "").hostname or "").lower().rstrip(".")
    if not host or host.replace(".", "").isdigit():
        return ""
    tld = host.rsplit(".", 1)[-1]
    if tld in GENERIC_TLDS or len(tld) != 2:
        return ""
    return TLD_COUNTRY.get(tld, tld.upper())


def catalog_country(urls: list[str]) -> str:
    """La nazione della testata nel catalogo il cui sito è quello di uno degli indirizzi."""
    countries = catalog.countries_by_domain()
    for url in urls:
        host = catalog.site_domain(url or "")
        while host and "." in host:
            if host in countries:
                return countries[host]
            host = host.split(".", 1)[1]
    return ""


def guess_country(urls: list[str], declared_language: str | None, language: str, site_language: str | None = None) -> str:
    country = catalog_country(urls)
    if country:
        return country
    for url in urls:
        country = country_from_host(url)
        if country:
            return country
    # La regione conta solo se la lingua dichiarata è quella dei titoli (o i titoli non la dicono).
    for declared in (site_language, declared_language):
        region = language_region(declared)
        if region and (not language or clean_language(declared) == language):
            return region
    return LANGUAGE_COUNTRY.get(language, "")


def pick_language(declared_language: str | None, titles: list[str], site_language: str | None = None) -> str:
    """La lingua dei titoli; se non è chiara, quella dichiarata dal feed o dalla pagina del sito."""
    return guess_language(titles) or clean_language(declared_language) or clean_language(site_language)


def detect(urls: list[str], declared_language: str | None, titles: list[str], site_language: str | None = None) -> tuple[str, str]:
    """(lingua, nazione) proposte per una fonte."""
    language = pick_language(declared_language, titles, site_language)
    return language, guess_country(urls, declared_language, language, site_language)


def page_language(html: str) -> str:
    """La lingua dichiarata da una pagina: <html lang>, og:locale o content-language. "" se manca."""
    head = html[:200_000]
    found = re.search(r"<html\b[^>]*?\blang\s*=\s*[\"']?([A-Za-z]{2,3}(?:[-_][A-Za-z]{2})?)\b", head, re.I)
    if found:
        return found.group(1)
    for pattern in (
        r"<meta\b[^>]*?property\s*=\s*[\"']og:locale[\"'][^>]*?content\s*=\s*[\"']([A-Za-z]{2,3}[-_][A-Za-z]{2})",
        r"<meta\b[^>]*?content\s*=\s*[\"']([A-Za-z]{2,3}[-_][A-Za-z]{2})[\"'][^>]*?property\s*=\s*[\"']og:locale[\"']",
        r"<meta\b[^>]*?http-equiv\s*=\s*[\"']content-language[\"'][^>]*?content\s*=\s*[\"']([A-Za-z]{2,3}(?:[-_][A-Za-z]{2})?)",
    ):
        found = re.search(pattern, head, re.I)
        if found:
            return found.group(1)
    return ""


def recompute(conn, feed_id: int, declared_language: str | None = None, titles: list[str] | None = None) -> None:
    """Ricalcola lingua e nazione automatiche di un feed con quello che si sa (titoli, lingue dichiarate)."""
    from ..db import now

    f = conn.execute("SELECT url, site_url, feed_language, site_language FROM feeds WHERE id = ?", (feed_id,)).fetchone()
    if f is None:
        return
    if titles is None:
        titles = [r["title"] for r in conn.execute(
            "SELECT title FROM articles WHERE feed_id = ? ORDER BY published_at DESC LIMIT 40", (feed_id,)
        )]
    declared = declared_language if declared_language is not None else f["feed_language"]
    language, country = detect([f["site_url"], f["url"]], declared, titles, f["site_language"])
    conn.execute(
        "UPDATE feeds SET language = ?, country = ?, feed_language = ?, geo_checked_at = ? WHERE id = ?",
        (language, country, declared or "", now(), feed_id),
    )


def backfill(conn, limit: int = 50) -> int:
    """Lingua e nazione per i feed che non le hanno ancora (seguiti prima di questa versione, o da ricalcolare)."""
    feeds = conn.execute(
        "SELECT id FROM feeds WHERE geo_checked_at IS NULL AND last_success_at IS NOT NULL LIMIT ?", (limit,)
    ).fetchall()
    with conn:
        for f in feeds:
            recompute(conn, f["id"])
    return len(feeds)
