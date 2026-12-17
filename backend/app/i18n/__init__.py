"""Lingua dei testi che il server manda all'app (#116): errori, notifiche, nomi predefiniti.

Come nel frontend, il testo italiano fa da chiave e en.py contiene la traduzione inglese.
Nel codice i messaggi restano in italiano e si segnano con tk() («da tradurre»):

    raise HTTPException(404, detail=tk("Fonte non trovata."))
    raise ValueError(tk("Al massimo {n} orari.", n=MAX_TIMES))

La traduzione avviene in un punto solo, quando il messaggio esce verso l'app (tr(), negli
handler degli errori e dove si mandano testi salvati nel database). Così gli errori delle
fonti, salvati una volta per tutti, si leggono nella lingua di chi li guarda. Le notifiche,
che partono senza una richiesta, usano t() con la lingua dell'utente. Il log resta in italiano.

La lingua di una richiesta arriva dall'app nell'intestazione X-Lang (main.py).
Il test tests/test_i18n.py controlla che ogni testo segnato abbia la sua traduzione.
"""

from __future__ import annotations

import re
from contextvars import ContextVar
from functools import lru_cache
from typing import Any

from .en import EN

LANGS = ("it", "en")
DEFAULT_LANG = "it"
_DICTIONARIES: dict[str, dict[str, str]] = {"en": EN}
_current: ContextVar[str] = ContextVar("lang", default=DEFAULT_LANG)

_PLACEHOLDER = re.compile(r"\{(\w+)\}")


def clean_lang(value: Any) -> str:
    """Una delle lingue dell'app; altrimenti l'italiano."""
    value = str(value or "").strip().lower()[:2]
    return value if value in LANGS else DEFAULT_LANG


def set_lang(lang: Any):
    """Imposta la lingua della richiesta in corso. Restituisce il token per tornare indietro."""
    return _current.set(clean_lang(lang))


def reset_lang(token) -> None:
    _current.reset(token)


def current_lang() -> str:
    return _current.get()


def user_lang(prefs: dict | None) -> str:
    """La lingua scelta dall'utente nelle preferenze."""
    return clean_lang((prefs or {}).get("lang"))


def _fill(text: str, params: dict[str, Any]) -> str:
    if not params:
        return text
    return _PLACEHOLDER.sub(lambda m: str(params[m.group(1)]) if m.group(1) in params else m.group(0), text)


def tk(text: str, **params: Any) -> str:
    """Segna un messaggio da tradurre quando esce verso l'app; restituisce l'italiano."""
    return _fill(text, params)


def t(text: str, lang: str | None = None, **params: Any) -> str:
    """Il testo nella lingua indicata (o in quella della richiesta), con i segnaposto sostituiti."""
    dictionary = _DICTIONARIES.get(lang or current_lang())
    translated = dictionary.get(text, text) if dictionary else text
    return _fill(translated, params)


@lru_cache(maxsize=None)
def _patterns(lang: str) -> list[tuple[re.Pattern, str]]:
    """Le chiavi con segnaposto come espressioni regolari, dalla più lunga."""
    out = []
    for key, value in _DICTIONARIES[lang].items():
        # Senza segnaposto basta il confronto esatto; quelle che iniziano con un segnaposto
        # («{list} e {last}») si usano solo con t(): qui troverebbero pezzi di altri messaggi.
        if "{" not in key or key.startswith("{"):
            continue
        names: list[str] = []

        def group(m: re.Match) -> str:
            name = m.group(1)
            if name in names:
                return f"(?P={name})"
            names.append(name)
            return f"(?P<{name}>.+?)"

        pattern = re.escape(key).replace(r"\{", "{").replace(r"\}", "}")
        pattern = _PLACEHOLDER.sub(group, pattern)
        out.append((re.compile(f"^{pattern}$", re.S), value))
    out.sort(key=lambda p: -len(p[0].pattern))
    return out


def tr(message: Any, lang: str | None = None) -> Any:
    """Traduce un messaggio già composto in italiano (con tk() o salvato nel database).

    Cerca prima il testo esatto, poi le chiavi con segnaposto; i valori dentro si traducono a
    loro volta se sono testi noti. Se non lo conosce, lo lascia com'è.
    """
    if not isinstance(message, str) or not message:
        return message
    lang = lang or current_lang()
    dictionary = _DICTIONARIES.get(lang)
    if not dictionary:
        return message
    if message in dictionary:
        return dictionary[message]
    for pattern, value in _patterns(lang):
        m = pattern.match(message)
        if m:
            params = {k: dictionary.get(v, v) for k, v in m.groupdict().items()}
            return _fill(value, params)
    return message
