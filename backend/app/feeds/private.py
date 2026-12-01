"""Feed privati (#93): quelli che non si propongono mai agli altri utenti.

Un feed è privato quando il suo indirizzo contiene una credenziale (una chiave nei parametri, utente e
password) o quando il sito ha risposto che serve un accesso. Chi lo trovasse fra le testate da
aggiungere userebbe la chiave di un altro: per questo non compare in Cerca.
"""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlsplit

# Nomi di parametro che di solito portano una chiave personale: token, key, apikey, api_key,
# access_token, secret, auth, sig, signature, password, session, sid, hash, uid…
SECRET_PARAM = re.compile(
    r"(^|[_\-.])(token|key|apikey|secret|auth|authorization|sig|signature|pass|passwd|password|pwd|"
    r"session|sessionid|sid|hash|uid|userid|user|username|login|email|code|otp|ticket|credentials?)($|[_\-.])",
    re.I,
)
# Valori che sembrano chiavi anche con nomi qualsiasi: lunghe stringhe di lettere e cifre.
SECRET_VALUE = re.compile(r"^[A-Za-z0-9_\-]{24,}$")
# Parametri pubblici con valori lunghi che non sono chiavi (per esempio l'id di un canale YouTube).
PUBLIC_PARAM = {"channel_id", "playlist_id", "list", "id", "v", "q", "query", "search", "tag", "tags", "cat", "category", "feed", "format", "type", "lang", "hl", "gl", "page"}
SECRET_PATH = re.compile(r"/(private|privato|privata|token|secret|auth)(/|=|$)", re.I)
LOGIN_STATUS = {401, 403, 407}


def is_private_url(url: str) -> bool:
    """True se l'indirizzo contiene una credenziale e non va mostrato agli altri."""
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return True
    if parts.username or parts.password:
        return True
    for name, value in parse_qsl(parts.query, keep_blank_values=True):
        if SECRET_PARAM.search(name):
            return True
        if name.lower() in PUBLIC_PARAM:
            continue
        if SECRET_VALUE.match(value) and any(c.isdigit() for c in value) and any(c.isalpha() for c in value):
            return True
    if SECRET_PATH.search(parts.path):
        return True
    return False


def is_private_feed(url: str, last_status: int | None = None) -> bool:
    """True se il feed non si propone agli altri: credenziale nell'indirizzo o sito che chiede un accesso."""
    return is_private_url(url) or (last_status in LOGIN_STATUS)
