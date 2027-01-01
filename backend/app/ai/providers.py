"""Chiamate al modello: `complete_json` per tutti i fornitori, `search_json` con la ricerca web (#47).

- Anthropic (Claude): SDK ufficiale `anthropic`, con output strutturato (JSON Schema). Sui
  modelli che lo permettono si attiva il ripiego lato server: se il modello rifiuta una
  richiesta (per esempio un articolo su un attacco informatico scambiato per una richiesta
  pericolosa), il servizio la ripete da solo con un altro modello.
- Ollama e servizi compatibili con OpenAI: endpoint /chat/completions con httpx.
- Ricerca web: con Anthropic lo strumento `web_search`, con OpenAI quello dell'API Responses; le
  ricerche le fa il fornitore. Un modello locale non va su internet: risponde con quello che sa.

Gli errori diventano AIError con un messaggio in italiano, da mostrare all'amministratore.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

import anthropic
import httpx

from .config import AIConfig
from ..i18n import tk

TIMEOUT_LOCAL = 180.0  # un modello locale su hardware piccolo può essere lento
TIMEOUT_CLOUD = 90.0
TIMEOUT_SEARCH = 240.0  # con la ricerca web il modello legge i risultati prima di rispondere
MAX_RESUMES = 4  # quante volte si riprende una ricerca lunga che Anthropic ha messo in pausa
ANTHROPIC_URL = "https://api.anthropic.com"

# Modelli Claude che accettano il ripiego lato server («fallbacks»).
FALLBACK_MODELS = ("claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5")
FALLBACK_BETA = "server-side-fallback-2026-07-01"
# Modelli Claude che non accettano il parametro «effort».
NO_EFFORT_PREFIXES = ("claude-3", "claude-haiku-4", "claude-sonnet-4-5", "claude-opus-4-1", "claude-opus-4-0")


class AIError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
        self.usage: Usage | None = None  # quello che la richiesta è costata comunque


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    searches: int = 0  # ricerche web fatte dal fornitore

    @property
    def requests(self) -> int:
        """Quanto pesa sul tetto del giorno: la richiesta più ogni ricerca web."""
        return 1 + self.searches


@dataclass
class WebSearch:
    max_uses: int
    country: str = ""  # «IT»: per risultati della nazione; "" = nessuna preferenza


@dataclass
class Result:
    data: dict
    usage: Usage
    model: str


# Per i test: si può sostituire il client HTTP dei due fornitori.
anthropic_http_client = None
openai_transport = None


class NotFound(AIError):
    """Il servizio ha risposto 404 o 405: indirizzo o modello che non ci sono."""


async def complete_json(
    cfg: AIConfig, system: str, prompt: str, schema: dict, max_tokens: int = 8000, timeout: float | None = None, context: int | None = None
) -> Result:
    """La risposta del modello in JSON. `context`: quanti token deve leggere, per i modelli locali."""
    if not cfg.enabled:
        raise AIError(tk("L'AI non è configurata."))
    if cfg.provider == "anthropic":
        return await _anthropic(cfg, system, prompt, schema, max_tokens)
    if context and cfg.provider == "ollama" and cfg.base_url.rstrip("/").endswith("/v1"):
        try:
            return await _ollama(cfg, system, prompt, schema, max_tokens, timeout or TIMEOUT_LOCAL, context)
        except NotFound:
            pass  # un altro server compatibile con OpenAI, senza l'API di Ollama
    return await _openai(cfg, system, prompt, schema, max_tokens, timeout)


def can_search(cfg: AIConfig) -> bool:
    """Vero se il fornitore può cercare sul web (un modello locale no)."""
    return cfg.enabled and cfg.kind == "cloud"


async def search_json(cfg: AIConfig, system: str, prompt: str, schema: dict, search: WebSearch, max_tokens: int = 16000) -> Result:
    """Come complete_json, ma il modello può cercare sul web prima di rispondere."""
    if not can_search(cfg):
        return await complete_json(cfg, system, prompt, schema, max_tokens)
    if cfg.provider == "anthropic":
        return await _anthropic(cfg, system, prompt, schema, max_tokens, search)
    return await _openai_search(cfg, system, prompt, schema, max_tokens, search)


# ---------- Anthropic ----------


async def _anthropic(
    cfg: AIConfig, system: str, prompt: str, schema: dict, max_tokens: int, search: WebSearch | None = None
) -> Result:
    client = anthropic.AsyncAnthropic(
        api_key=cfg.api_key,
        # Indirizzo esplicito: non deve dipendere da variabili d'ambiente del server.
        base_url=cfg.base_url or ANTHROPIC_URL,
        timeout=TIMEOUT_SEARCH if search else TIMEOUT_CLOUD,
        max_retries=2,
        http_client=anthropic_http_client,
    )
    output_config: dict = {}
    if search:
        # Con la ricerca web la risposta ha le citazioni, che non vanno insieme all'output strutturato:
        # il JSON si chiede nel testo, con il suo schema.
        prompt += "\n\nAlla fine rispondi solo con un JSON che segue questo schema, senza altro testo:\n" + json.dumps(schema, ensure_ascii=False)
    else:
        output_config["format"] = {"type": "json_schema", "schema": schema}
    if not cfg.model.startswith(NO_EFFORT_PREFIXES):
        # Scegliere e riassumere notizie è un compito semplice: poco ragionamento, meno spesa.
        output_config["effort"] = "low"
    params = dict(
        model=cfg.model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    if output_config:
        params["output_config"] = output_config
    if search:
        # La versione di base dello strumento: la accettano tutti i modelli Claude.
        tool: dict = {"type": "web_search_20250305", "name": "web_search", "max_uses": search.max_uses}
        if search.country:
            tool["user_location"] = {"type": "approximate", "country": search.country}
        params["tools"] = [tool]
    usage = Usage()
    try:
        for _ in range(MAX_RESUMES + 1):
            if cfg.model in FALLBACK_MODELS:
                response = await client.beta.messages.create(**params, betas=[FALLBACK_BETA], fallbacks="default")
            else:
                response = await client.messages.create(**params)
            usage.input_tokens += response.usage.input_tokens or 0
            usage.output_tokens += response.usage.output_tokens or 0
            tools_used = getattr(response.usage, "server_tool_use", None)
            usage.searches += (tools_used.web_search_requests or 0) if tools_used else 0
            if response.stop_reason != "pause_turn":
                break
            # Ricerca lunga: si rimanda la risposta com'è e il modello riprende da lì.
            params["messages"] = [*params["messages"], {"role": "assistant", "content": response.content}]
    except anthropic.AuthenticationError:
        raise AIError(tk("Chiave API di Anthropic non valida."))
    except anthropic.PermissionDeniedError:
        raise AIError(tk("La chiave API non ha il permesso di usare questo modello."))
    except anthropic.NotFoundError:
        raise AIError(tk("Modello «{model}» non trovato: controlla il nome.", model=cfg.model))
    except anthropic.RateLimitError:
        raise AIError(tk("Troppe richieste ad Anthropic: riprovo più tardi."))
    except anthropic.BadRequestError as exc:
        raise AIError(tk("Anthropic ha rifiutato la richiesta: {message}", message=exc.message))
    except anthropic.APIStatusError as exc:
        if exc.status_code >= 500:
            raise AIError(tk("Il servizio di Anthropic non risponde: riprovo più tardi."))
        raise AIError(tk("Errore di Anthropic ({status_code}): {message}", status_code=exc.status_code, message=exc.message))
    except anthropic.APIConnectionError:
        raise AIError(tk("Non riesco a collegarmi ad Anthropic. Controlla la rete del server."))
    finally:
        if anthropic_http_client is None:
            await client.close()

    if response.stop_reason == "refusal":
        raise _spent(AIError(tk("Il modello ha rifiutato di rispondere a questa richiesta.")), usage)
    if response.stop_reason in ("max_tokens", "pause_turn"):
        raise _spent(AIError(tk("La risposta del modello è stata troppo lunga.")), usage)
    if search:
        # Le citazioni spezzano la risposta in più pezzi: contano quelli dopo l'ultima ricerca.
        parts: list[str] = []
        for block in response.content:
            if block.type == "text":
                parts.append(block.text)
            elif block.type in ("server_tool_use", "web_search_tool_result"):
                parts = []
        text = "".join(parts)
    else:
        text = next((b.text for b in response.content if b.type == "text"), "")
    return _result(text, usage, response.model)


# ---------- Ollama e compatibili OpenAI ----------


async def _ollama(cfg: AIConfig, system: str, prompt: str, schema: dict, max_tokens: int, timeout: float, context: int) -> Result:
    """L'API propria di Ollama: con quella compatibile con OpenAI non si può scegliere il contesto."""
    native = AIConfig(cfg.provider, cfg.base_url.rstrip("/").removesuffix("/v1"), cfg.model, cfg.api_key)
    payload = await _post(native, "/api/chat", {
        "model": cfg.model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "stream": False,
        "format": schema,
        "options": {"num_ctx": context, "num_predict": max_tokens},
    }, timeout)
    message = payload.get("message")
    if not isinstance(message, dict):
        raise AIError(tk("Risposta del servizio AI non valida."))
    usage = Usage(int(payload.get("prompt_eval_count") or 0), int(payload.get("eval_count") or 0))
    if payload.get("done_reason") == "length":
        raise _spent(AIError(tk("La risposta del modello è stata troppo lunga.")), usage)
    return _result(message.get("content") or "", usage, payload.get("model") or cfg.model)


async def _openai(cfg: AIConfig, system: str, prompt: str, schema: dict, max_tokens: int, timeout: float | None = None) -> Result:
    body: dict = {
        "model": cfg.model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "risposta", "strict": True, "schema": schema}},
    }
    # Ollama usa max_tokens; OpenAI per i modelli recenti max_completion_tokens.
    body["max_tokens" if cfg.provider == "ollama" else "max_completion_tokens"] = max_tokens
    payload = await _post(cfg, "/chat/completions", body, timeout or (TIMEOUT_LOCAL if cfg.provider == "ollama" else TIMEOUT_CLOUD))
    try:
        choice = payload["choices"][0]
        text = choice["message"]["content"] or ""
    except (KeyError, IndexError, TypeError):
        raise AIError(tk("Risposta del servizio AI non valida."))
    u = payload.get("usage") or {}
    usage = Usage(int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0))
    if choice.get("finish_reason") == "length":
        raise _spent(AIError(tk("La risposta del modello è stata troppo lunga.")), usage)
    return _result(text, usage, payload.get("model") or cfg.model)


async def _openai_search(cfg: AIConfig, system: str, prompt: str, schema: dict, max_tokens: int, search: WebSearch) -> Result:
    """L'API Responses di OpenAI con lo strumento web_search."""
    # Senza una nazione va detto comunque «approximate», altrimenti OpenAI cerca come dagli Stati Uniti.
    location = {"type": "approximate", **({"country": search.country} if search.country else {})}
    payload = await _post(cfg, "/responses", {
        "model": cfg.model,
        "instructions": system,
        "input": prompt,
        "tools": [{"type": "web_search", "user_location": location}],
        "max_tool_calls": search.max_uses,
        "max_output_tokens": max_tokens,
        "text": {"format": {"type": "json_schema", "name": "risposta", "strict": True, "schema": schema}},
    }, TIMEOUT_SEARCH, missing=tk("Il modello «{model}» o questo servizio non offre la ricerca web.", model=cfg.model))
    output = payload.get("output")
    if not isinstance(output, list):
        raise AIError(tk("Risposta del servizio AI non valida."))
    items = [i for i in output if isinstance(i, dict)]
    text = "".join(
        c.get("text") or "" for i in items if i.get("type") == "message"
        for c in i.get("content") or [] if isinstance(c, dict) and c.get("type") == "output_text"
    )
    u = payload.get("usage") or {}
    usage = Usage(
        int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0), sum(i.get("type") == "web_search_call" for i in items)
    )
    if payload.get("status") == "incomplete":
        raise _spent(AIError(tk("La risposta del modello è stata troppo lunga.")), usage)
    return _result(text, usage, payload.get("model") or cfg.model)


async def _post(cfg: AIConfig, path: str, body: dict, timeout: float, missing: str | None = None) -> dict:
    """La risposta JSON del servizio, oppure AIError. `missing` è il messaggio per un 404."""
    url = cfg.base_url.rstrip("/") + path
    headers = {"Content-Type": "application/json"}
    if cfg.api_key:
        headers["Authorization"] = f"Bearer {cfg.api_key}"
    try:
        async with httpx.AsyncClient(timeout=timeout, transport=openai_transport) as client:
            res = await client.post(url, json=body, headers=headers)
    except httpx.TimeoutException:
        raise AIError(tk("Il modello non ha risposto in tempo."))
    except httpx.HTTPError:
        raise AIError(tk("Non riesco a collegarmi a {base_url}. Controlla l'indirizzo.", base_url=cfg.base_url))
    if res.status_code == 401:
        raise AIError(tk("Chiave API non valida."))
    if res.status_code in (404, 405):
        raise NotFound(missing or tk("Modello «{model}» o indirizzo non trovato.", model=cfg.model))
    if res.status_code == 429:
        raise AIError(tk("Troppe richieste al servizio AI: riprovo più tardi."))
    if res.status_code >= 400:
        detail = ""
        try:
            err = res.json().get("error")
            detail = err.get("message", "") if isinstance(err, dict) else str(err or "")
        except ValueError:
            pass
        if detail:
            raise AIError(tk("Il servizio AI ha risposto con un errore ({status_code}). {detail}", status_code=res.status_code, detail=detail))
        raise AIError(tk("Il servizio AI ha risposto con un errore ({status_code}).", status_code=res.status_code))
    try:
        payload = res.json()
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        raise AIError(tk("Risposta del servizio AI non valida."))
    return payload


def _spent(error: AIError, usage: Usage) -> AIError:
    error.usage = usage
    return error


def _result(text: str, usage: Usage, model: str) -> Result:
    try:
        return Result(_parse(text), usage, model)
    except AIError as exc:
        raise _spent(exc, usage)


def _parse(text: str) -> dict:
    """JSON della risposta; i modelli locali a volte lo mettono tra ``` o aggiungono testo."""
    text = (text or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        data = json.loads(text)
    except ValueError:
        start, end = text.find("{"), text.rfind("}")
        try:
            data = json.loads(text[start : end + 1]) if start >= 0 and end > start else None
        except ValueError:
            data = None
    if not isinstance(data, dict):
        raise AIError(tk("Il modello non ha risposto nel formato richiesto."))
    return data
