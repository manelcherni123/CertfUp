"""
Client LLM compatible OpenAI (OpenAI, Azure OpenAI, Groq, Ollama, etc.).

Variables d'environnement :
  OPENAI_API_KEY      obligatoire pour activer l'IA générative
  OPENAI_BASE_URL     optionnel (défaut https://api.openai.com/v1)
  OPENAI_MODEL        optionnel (défaut gpt-4o-mini)
  OPENAI_TIMEOUT      secondes (défaut 60)
"""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from typing import Any

logger = logging.getLogger(__name__)


class LLMNotConfigured(Exception):
    """OPENAI_API_KEY manquante."""


class LLMError(Exception):
    """Erreur d'appel au modèle."""


def _settings() -> dict[str, Any]:
    key = (os.environ.get("OPENAI_API_KEY") or "").strip()
    base = (os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    model = (os.environ.get("OPENAI_MODEL") or "gpt-4o-mini").strip()
    timeout = int(os.environ.get("OPENAI_TIMEOUT") or "60")
    return {"api_key": key, "base_url": base, "model": model, "timeout": timeout}


def is_configured() -> bool:
    return bool(_settings()["api_key"])



def _friendly_http_error(code: int, detail: str, cfg: dict) -> str:
    """Message lisible pour les erreurs HTTP courantes (403 Cloudflare, 401, etc.)."""
    base = cfg.get("base_url") or ""
    model = cfg.get("model") or ""
    low = (detail or "").lower()
    if code == 401:
        return (
            f"API LLM HTTP 401 (clé refusée) [{base} | {model}]. "
            "Vérifiez OPENAI_API_KEY dans .env."
        )
    if code == 403 or "error code: 1010" in low or "access denied" in low:
        return (
            f"API LLM HTTP 403 (accès refusé, souvent Cloudflare/Groq code 1010) "
            f"[{base} | {model}]. Régénérez la clé API, vérifiez le compte "
            "ou changez de fournisseur (OPENAI_BASE_URL / OPENAI_MODEL)."
        )
    if code == 429:
        return f"API LLM HTTP 429 (quota / rate-limit) [{base} | {model}]. Réessayez plus tard."
    return f"API LLM HTTP {code} [{base} | {model}]: {detail}"



def chat_json(system: str, user: str, *, temperature: float = 0.1, max_tokens: int = 4000) -> dict:
    cfg = _settings()
    if not cfg["api_key"]:
        raise LLMNotConfigured(
            "OPENAI_API_KEY non définie. Ajoutez-la dans .env pour activer l'extraction IA."
        )
    def _post(payload: dict) -> dict:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{cfg['base_url']}/chat/completions",
            data=data,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "CertiUp/1.0",
                "Authorization": f"Bearer {cfg['api_key']}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=cfg["timeout"]) as resp:
            return json.loads(resp.read().decode("utf-8"))

    payload = {
        "model": cfg["model"],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "response_format": {"type": "json_object"},
    }
    try:
        body = _post(payload)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        # Certains fournisseurs (ou modèles) refusent response_format → 2e essai sans
        if exc.code in (400, 422) and "response_format" in payload:
            logger.warning("LLM refuse response_format (%s), nouvel essai sans : %s", exc.code, detail[:200])
            payload.pop("response_format", None)
            try:
                body = _post(payload)
            except urllib.error.HTTPError as exc2:
                detail2 = exc2.read().decode("utf-8", errors="replace")[:500]
                logger.error("LLM HTTP %s: %s", exc2.code, detail2)
                raise LLMError(f"API LLM HTTP {exc2.code} [{cfg['base_url']} | {cfg['model']}]: {detail2}") from exc2
        else:
            logger.error("LLM HTTP %s: %s", exc.code, detail)
            raise LLMError(f"API LLM HTTP {exc.code} [{cfg['base_url']} | {cfg['model']}]: {detail}") from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"Réseau LLM [{cfg['base_url']}]: {exc}") from exc

    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"Réponse LLM inattendue: {str(body)[:400]}") from exc

    content = (content or "").strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.lower().startswith("json"):
            content = content[4:].lstrip()
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        raise LLMError(f"JSON invalide du modèle: {content[:300]}") from exc
    if not isinstance(parsed, dict):
        raise LLMError("Le modèle n'a pas renvoyé un objet JSON.")
    return parsed


def chat_text(system: str, user: str, *, temperature: float = 0.4, max_tokens: int = 800,
              timeout: int | None = None) -> str:
    cfg = _settings()
    if not cfg["api_key"]:
        raise LLMNotConfigured("OPENAI_API_KEY non définie.")
    payload = {
        "model": cfg["model"],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{cfg['base_url']}/chat/completions",
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "CertiUp/1.0",
            "Authorization": f"Bearer {cfg['api_key']}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout or cfg["timeout"]) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return (body["choices"][0]["message"]["content"] or "").strip()
    except Exception as exc:
        logger.warning("chat_text failed: %s", exc)
        raise LLMError(str(exc)) from exc


def chat_text_stream(system: str, user: str, *, temperature: float = 0.3, max_tokens: int = 300,
                     timeout: int | None = None):
    """Yield text chunks as they arrive from an OpenAI-compatible SSE stream."""
    cfg = _settings()
    if not cfg["api_key"]:
        raise LLMNotConfigured("OPENAI_API_KEY non définie.")
    payload = {
        "model": cfg["model"],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{cfg['base_url']}/chat/completions",
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "User-Agent": "CertiUp/1.0",
            "Authorization": f"Bearer {cfg['api_key']}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout or cfg["timeout"]) as resp:
            for raw in resp:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                chunk = line[5:].strip()
                if not chunk or chunk == "[DONE]":
                    if chunk == "[DONE]":
                        break
                    continue
                try:
                    body = json.loads(chunk)
                    delta = body["choices"][0]["delta"].get("content") or ""
                except (json.JSONDecodeError, KeyError, IndexError, TypeError):
                    continue
                if delta:
                    yield delta
    except Exception as exc:
        logger.warning("chat_text_stream failed: %s", exc)
        raise LLMError(str(exc)) from exc
