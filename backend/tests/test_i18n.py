"""Traduzioni dei testi del server (#116): ogni testo segnato con t() o tk() ha la sua traduzione inglese."""

import ast
import re
from pathlib import Path

from app.i18n import EN, set_lang, reset_lang, t, tk, tr

APP = Path(__file__).resolve().parent.parent / "app"
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def used_texts() -> dict[str, str]:
    """I testi passati a t() e tk() nel codice del server, con il file in cui compaiono."""
    found: dict[str, str] = {}
    for path in APP.rglob("*.py"):
        if "i18n" in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("t", "tk") and node.args:
                first = node.args[0]
                if isinstance(first, ast.Constant) and isinstance(first.value, str):
                    found.setdefault(first.value, str(path.relative_to(APP)))
    return found


def test_ogni_testo_ha_la_traduzione_inglese():
    missing = sorted(f"{where}: {text}" for text, where in used_texts().items() if text not in EN)
    assert missing == []


def test_i_segnaposto_coincidono():
    wrong = [k for k, v in EN.items() if sorted(PLACEHOLDER.findall(k)) != sorted(PLACEHOLDER.findall(v))]
    assert wrong == []


def test_nessuna_traduzione_inutile():
    used = used_texts()
    assert sorted(k for k in EN if k not in used) == []


def test_tr_traduce_i_messaggi_composti():
    message = tk("Puoi avere al massimo {n} interessi.", n=7)
    assert tr(message, "it") == message
    assert tr(message, "en") == t("Puoi avere al massimo {n} interessi.", "en", n=7)
    assert tr("un testo che non conosce", "en") == "un testo che non conosce"


def test_lingua_della_richiesta():
    token = set_lang("en")
    try:
        assert t("Fonte non trovata.") == EN["Fonte non trovata."]
    finally:
        reset_lang(token)
    assert t("Fonte non trovata.") == "Fonte non trovata."


# ---------- Dalle API ----------

EN_HEADERS = {"X-Lang": "en"}


def test_errori_nella_lingua_della_richiesta(admin):
    assert admin.patch("/api/sources/999999", json={}).json()["detail"] == "Fonte non trovata."
    assert admin.patch("/api/sources/999999", json={}, headers=EN_HEADERS).json()["detail"] == "Source not found."
    # Con i valori dentro e senza X-Lang ma con il cookie (pagine aperte senza l'app).
    admin.cookies.set("gf_lang", "en")
    r = admin.post("/api/interests/keywords", json={"keyword": " "})
    admin.cookies.delete("gf_lang")
    assert r.status_code == 422 and r.json()["detail"] == EN["Scrivi una parola o un argomento."]


def test_validazione_in_inglese(admin):
    r = admin.post("/api/folders", json={}, headers=EN_HEADERS)
    assert r.status_code == 422 and r.json()["detail"] == "The field «name» is missing or isn't valid."


def test_nomi_predefiniti_e_descrizioni(admin):
    c = admin.post("/api/edition-configs", json={}).json()["configs"][0]
    assert c["name"] == "La mia Edizione" and c["description"] == "ogni giorno alle 07:30"
    c = admin.get("/api/edition-configs", headers=EN_HEADERS).json()["configs"][0]
    assert c["name"] == "My Edition" and c["description"] == "every day at 07:30"
    presets = [p["name"] for p in admin.get("/api/interests", headers=EN_HEADERS).json()["presets"]]
    assert "Motors" in presets and "Motori" not in presets


def test_errori_delle_fonti_salvati_in_italiano(admin, app):
    from tests.helpers import entry, feed

    feed(app, admin, "https://a.example/feed", [entry("Prima")], title="A")
    with app.state.ctx.db.session() as conn, conn:
        conn.execute("UPDATE feeds SET error_message = ?, error_since = 1", (tk("Il sito ha risposto con un errore ({status}).", status=418),))
    def error(**kw):
        return next(s for s in admin.get("/api/sources", **kw).json()["sources"] if s["title"] == "A")["error"]

    assert error() == "Il sito ha risposto con un errore (418)."
    assert error(headers=EN_HEADERS) == "The site answered with an error (418)."


def test_preferenza_lingua(admin):
    assert admin.get("/api/me").json()["user"]["prefs"]["lang"] == ""
    r = admin.patch("/api/me", json={"prefs": {"lang": "en"}})
    assert r.status_code == 200 and r.json()["user"]["prefs"]["lang"] == "en"
    assert admin.patch("/api/me", json={"prefs": {"lang": "fr"}}).status_code == 422
