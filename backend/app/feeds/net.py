"""Download dal web: client HTTP condiviso, limiti e messaggi d'errore chiari.

Ogni richiesta del server verso i siti passa da qui, così timeout, user agent,
dimensione massima e blocco della rete locale valgono ovunque.
"""

from __future__ import annotations

import asyncio
import ipaddress
import socket
from dataclasses import dataclass, field
from typing import Callable
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit, urlunsplit

import httpx

from ..config import Settings
from ..i18n import tk

TIMEOUT_SECONDS = 20
MAX_FEED_BYTES = 10 * 1024 * 1024
MAX_PAGE_BYTES = 5 * 1024 * 1024

FEED_ACCEPT = "application/rss+xml, application/atom+xml, application/xml;q=0.9, text/xml;q=0.9, */*;q=0.5"
PAGE_ACCEPT = "text/html, application/xhtml+xml, application/xml;q=0.9, */*;q=0.5"


class FetchError(Exception):
    """Errore di download con un messaggio da mostrare all'utente."""

    def __init__(self, message: str, status: int | None = None, retry_after: int | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.retry_after = retry_after


@dataclass
class Fetched:
    url: str  # indirizzo finale, dopo eventuali redirect
    status: int
    content: bytes
    headers: dict[str, str] = field(default_factory=dict)
    permanent_redirect: str | None = None

    @property
    def content_type(self) -> str:
        return self.headers.get("content-type", "").split(";")[0].strip().lower()

    def text(self) -> str:
        charset = None
        for part in self.headers.get("content-type", "").split(";")[1:]:
            key, _, value = part.strip().partition("=")
            if key.lower() == "charset":
                charset = value.strip("\"' ")
        try:
            return self.content.decode(charset or "utf-8")
        except (LookupError, UnicodeDecodeError):
            return self.content.decode("utf-8", errors="replace")


# Immagini raster che il proxy serve (niente SVG, che può contenere script).
IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp", "image/avif", "image/x-icon"}


def image_type(content: bytes, declared: str = "") -> str | None:
    """Il tipo dell'immagine, riconosciuto dai primi byte; None se non è un'immagine ammessa.

    I siti a volte dichiarano un tipo sbagliato (favicon.ico come text/plain o
    application/octet-stream): conta il contenuto, non l'header.
    """
    head = content[:16]
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return "image/webp"
    if head[4:8] == b"ftyp" and head[8:12] in (b"avif", b"avis"):
        return "image/avif"
    if head.startswith(b"\x00\x00\x01\x00") and len(content) > 22:
        return "image/x-icon"
    # AVIF con un'altra marca principale (per esempio «mif1»): vale l'header, se il file è un ISO BMFF.
    if (declared or "").lower() == "image/avif" and head[4:8] == b"ftyp":
        return "image/avif"
    return None


def image_size(content: bytes) -> tuple[int, int]:
    """Larghezza e altezza lette dall'intestazione del file; (0, 0) se non si capiscono."""
    try:
        kind = image_type(content)
        if kind == "image/png":
            return int.from_bytes(content[16:20]), int.from_bytes(content[20:24])
        if kind == "image/gif":
            return int.from_bytes(content[6:8], "little"), int.from_bytes(content[8:10], "little")
        if kind == "image/webp":
            if content[12:16] == b"VP8X":
                return int.from_bytes(content[24:27], "little") + 1, int.from_bytes(content[27:30], "little") + 1
            if content[12:16] == b"VP8L":
                bits = int.from_bytes(content[21:25], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
            return int.from_bytes(content[26:28], "little") & 0x3FFF, int.from_bytes(content[28:30], "little") & 0x3FFF
        if kind == "image/avif":
            at = content.index(b"ispe") + 8
            return int.from_bytes(content[at : at + 4]), int.from_bytes(content[at + 4 : at + 8])
        if kind == "image/jpeg":
            at = 2
            while at + 9 < len(content):
                if content[at] != 0xFF:
                    return 0, 0
                marker = content[at + 1]
                if marker == 0xFF or marker == 0x01 or 0xD0 <= marker <= 0xD8:  # riempitivo o segno senza contenuto
                    at += 1 if marker == 0xFF else 2
                    continue
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    return int.from_bytes(content[at + 7 : at + 9]), int.from_bytes(content[at + 5 : at + 7])
                at += 2 + int.from_bytes(content[at + 2 : at + 4])
    except (ValueError, IndexError):
        pass
    return 0, 0


def normalize_input_url(raw: str) -> str:
    """Rende utilizzabile quello che l'utente incolla: spazi, schema mancante, maiuscole."""
    value = (raw or "").strip()
    if not value:
        raise FetchError(tk("Scrivi l'indirizzo di un sito, di un feed o di un canale YouTube."))
    if value.startswith("@"):
        value = "https://www.youtube.com/" + value
    if value.startswith("feed:"):
        value = value[5:].lstrip("/")
        if not value.startswith("http"):
            value = "https://" + value
    if "://" not in value:
        value = "https://" + value
    try:
        parts = urlsplit(value)
        parts.port  # solleva ValueError se la porta non è un numero
    except ValueError:
        raise FetchError(tk("Questo indirizzo non è valido."))
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise FetchError(tk("L'indirizzo deve iniziare con http:// o https://."))
    netloc = parts.netloc.lower() if "@" not in parts.netloc else parts.netloc
    return urlunsplit((parts.scheme.lower(), netloc, parts.path or "/", parts.query, ""))


def _is_private(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return not addr.is_global


async def resolve_public(host: str) -> list[str]:
    """Gli indirizzi IP di un host, se sono tutti pubblici; altrimenti FetchError."""
    try:
        ipaddress.ip_address(host)
        addresses = [host]
    except ValueError:
        try:
            infos = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
        except socket.gaierror:
            raise FetchError(tk("Impossibile raggiungere il sito: l'indirizzo non esiste."))
        addresses = [info[4][0] for info in infos]
    if not addresses or any(_is_private(a) for a in addresses):
        raise FetchError(tk("Su questo server le fonti nella rete locale sono disattivate dall'amministratore."))
    return addresses


def make_client(
    settings: Settings, block_private: Callable[[], bool] = lambda: False, transport: httpx.AsyncBaseTransport | None = None
) -> httpx.AsyncClient:
    """Client HTTP condiviso. block_private dice, a ogni richiesta, se la rete locale è vietata.

    Con la rete locale vietata la richiesta si collega all'indirizzo IP già controllato, non al nome:
    così un DNS che cambia risposta tra il controllo e il collegamento (DNS rebinding) non porta
    la richiesta su un indirizzo privato. Host e nome per il certificato TLS restano quelli del sito.
    """

    async def guard(request: httpx.Request) -> None:
        # Vale anche per ogni redirect, non solo per il primo indirizzo.
        if not block_private():
            return
        host = request.url.host
        address = (await resolve_public(host))[0]
        request.headers["Host"] = request.url.netloc.decode("ascii")
        if request.url.scheme == "https":
            request.extensions["sni_hostname"] = host
        request.extensions["gf_url"] = request.url
        request.url = request.url.copy_with(host=address)

    async def restore(response: httpx.Response) -> None:
        # Fatta la richiesta torna il nome del sito al posto dell'indirizzo IP: da qui si ricavano i link
        # relativi, i redirect e l'indirizzo che si salva.
        original = response.request.extensions.pop("gf_url", None)
        if original is not None:
            response.request.url = original

    return httpx.AsyncClient(
        transport=transport,
        timeout=httpx.Timeout(TIMEOUT_SECONDS),
        follow_redirects=True,
        max_redirects=5,
        headers={"User-Agent": settings.user_agent, "Accept-Language": "it, en;q=0.8"},
        event_hooks={"request": [guard], "response": [restore]},
    )


def _retry_after(value: str | None) -> int | None:
    if not value:
        return None
    value = value.strip()
    if value.isdigit():
        return int(value)
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    import time

    return max(0, int(when.timestamp() - time.time()))


def status_message(status: int) -> str:
    if status == 401:
        return tk("Il sito chiede una password per questo feed (errore 401).")
    if status == 403:
        return tk("Il sito blocca l'accesso ai programmi automatici (errore 403).")
    if status == 404:
        return tk("A questo indirizzo non c'è più niente (errore 404).")
    if status == 410:
        return tk("Il sito ha eliminato questo feed (errore 410).")
    if status == 429:
        return tk("Il sito chiede di rallentare (errore 429): riprovo più tardi.")
    if 500 <= status < 600:
        return tk("Il sito ha un problema temporaneo (errore {status}).", status=status)
    return tk("Il sito ha risposto con un errore ({status}).", status=status)


async def fetch(
    client: httpx.AsyncClient,
    url: str,
    *,
    accept: str = FEED_ACCEPT,
    max_bytes: int = MAX_FEED_BYTES,
    etag: str | None = None,
    last_modified: str | None = None,
    cookies: dict[str, str] | None = None,
) -> Fetched:
    """Scarica un indirizzo. Restituisce anche le risposte 304; gli altri errori diventano FetchError."""
    headers = {"Accept": accept}
    if etag:
        headers["If-None-Match"] = etag
    if last_modified:
        headers["If-Modified-Since"] = last_modified
    try:
        async with client.stream("GET", url, headers=headers, cookies=cookies) as resp:
            permanent = None
            for hop in resp.history:
                if hop.status_code in (301, 308):
                    permanent = str(resp.url)
                else:
                    permanent = None
                    break
            if resp.status_code == 304:
                return Fetched(str(resp.url), 304, b"", dict(resp.headers), permanent)
            if resp.status_code >= 400:
                raise FetchError(
                    status_message(resp.status_code),
                    status=resp.status_code,
                    retry_after=_retry_after(resp.headers.get("retry-after")),
                )
            declared = resp.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > max_bytes:
                raise FetchError(tk("La risposta del sito è troppo grande."), status=resp.status_code)
            chunks, size = [], 0
            async for chunk in resp.aiter_bytes():
                size += len(chunk)
                if size > max_bytes:
                    raise FetchError(tk("La risposta del sito è troppo grande."), status=resp.status_code)
                chunks.append(chunk)
            return Fetched(str(resp.url), resp.status_code, b"".join(chunks), dict(resp.headers), permanent)
    except FetchError:
        raise
    except httpx.TimeoutException:
        raise FetchError(tk("Il sito non ha risposto entro {n} secondi.", n=TIMEOUT_SECONDS))
    except httpx.TooManyRedirects:
        raise FetchError(tk("Il sito rimanda da un indirizzo all'altro senza fermarsi (troppi redirect)."))
    except httpx.ProxyError:
        raise FetchError(tk("Il proxy di rete del server ha rifiutato la connessione al sito."))
    except httpx.ConnectError as exc:
        text = str(exc).lower()
        if "certificate" in text or "ssl" in text:
            raise FetchError(tk("Il certificato HTTPS del sito non è valido."))
        if "name or service" in text or "nodename" in text or "getaddrinfo" in text or "resolution" in text:
            raise FetchError(tk("Impossibile raggiungere il sito: l'indirizzo non esiste."))
        raise FetchError(tk("Impossibile collegarsi al sito: è spento o rifiuta la connessione."))
    except httpx.HTTPError:
        raise FetchError(tk("Il collegamento con il sito si è interrotto."))
