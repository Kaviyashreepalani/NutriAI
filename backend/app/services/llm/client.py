"""Thin LLM client. Gemini (free tier) is the default; Anthropic is optional.

* JSON mode with a response schema for structured extraction.
* Model fallback list (Google retires model IDs; we try the next one on 404).
* Never raises to callers: returns None on any failure so the deterministic path takes over.
* API key is sent in a header, never in the URL (so it does not end up in logs).
"""
import base64
import json
import logging
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings

log = logging.getLogger("nutriai.llm")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"

_working_gemini_model: Optional[str] = None


def provider_name() -> str:
    p = (settings.LLM_PROVIDER or "auto").lower()
    if p == "mock":
        return "none"
    if p in ("gemini", "auto") and settings.GEMINI_API_KEY:
        return "gemini"
    if p in ("anthropic", "auto") and settings.ANTHROPIC_API_KEY:
        return "anthropic"
    return "none"


def is_available() -> bool:
    return provider_name() != "none"


async def _gemini(system: str, contents: List[Dict[str, Any]], schema: Optional[Dict[str, Any]], temperature: float) -> Optional[str]:
    global _working_gemini_model
    models = settings.gemini_models
    if _working_gemini_model in models:
        models = [_working_gemini_model] + [m for m in models if m != _working_gemini_model]
    body: Dict[str, Any] = {
        "contents": contents,
        "generationConfig": {"temperature": temperature, "maxOutputTokens": 2048},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if schema:
        body["generationConfig"]["responseMimeType"] = "application/json"
        body["generationConfig"]["responseSchema"] = schema
    headers = {"x-goog-api-key": settings.GEMINI_API_KEY, "content-type": "application/json"}
    async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
        for model in models:
            try:
                res = await client.post(GEMINI_URL.format(model=model), json=body, headers=headers)
            except httpx.HTTPError as exc:
                log.warning("Gemini request failed (%s): %s", model, exc)
                return None
            if res.status_code in (404, 400) and "not found" in res.text.lower():
                continue  # retired / unknown model id -> try next
            if res.status_code != 200:
                log.warning("Gemini %s returned %s: %s", model, res.status_code, res.text[:300])
                return None
            try:
                data = res.json()
                parts = data["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                _working_gemini_model = model
                return text.strip()
            except (KeyError, IndexError, ValueError):
                log.warning("Gemini %s returned no content", model)
                return None
    return None


async def _anthropic(system: str, user_parts: List[Dict[str, Any]], want_json: bool, temperature: float) -> Optional[str]:
    content: List[Dict[str, Any]] = []
    for p in user_parts:
        if "text" in p:
            content.append({"type": "text", "text": p["text"]})
        elif "inline_data" in p:
            mime = p["inline_data"]["mime_type"]
            kind = "document" if mime == "application/pdf" else "image"
            content.append({"type": kind, "source": {"type": "base64", "media_type": mime, "data": p["inline_data"]["data"]}})
    sys_prompt = system + ("\nRespond with a single JSON object only." if want_json else "")
    body = {"model": settings.ANTHROPIC_MODEL, "max_tokens": 2048, "temperature": temperature, "system": sys_prompt,
            "messages": [{"role": "user", "content": content}]}
    headers = {"x-api-key": settings.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            res = await client.post(ANTHROPIC_URL, json=body, headers=headers)
        if res.status_code != 200:
            log.warning("Anthropic returned %s: %s", res.status_code, res.text[:300])
            return None
        return "".join(b.get("text", "") for b in res.json().get("content", []) if b.get("type") == "text").strip()
    except (httpx.HTTPError, ValueError) as exc:
        log.warning("Anthropic request failed: %s", exc)
        return None


def file_part(data: bytes, mime_type: str) -> Dict[str, Any]:
    return {"inline_data": {"mime_type": mime_type, "data": base64.b64encode(data).decode("ascii")}}


async def generate_text(system: str, prompt: str, history: Optional[List[Dict[str, str]]] = None, temperature: float = 0.3) -> Optional[str]:
    provider = provider_name()
    if provider == "gemini":
        contents = [{"role": "model" if h["role"] == "assistant" else "user", "parts": [{"text": h["content"]}]} for h in (history or [])]
        contents.append({"role": "user", "parts": [{"text": prompt}]})
        return await _gemini(system, contents, None, temperature)
    if provider == "anthropic":
        convo = "".join(f"{h['role'].upper()}: {h['content']}\n" for h in (history or []))
        return await _anthropic(system, [{"text": (convo + "USER: " + prompt) if convo else prompt}], False, temperature)
    return None


async def generate_json(system: str, parts: List[Dict[str, Any]], schema: Dict[str, Any], temperature: float = 0.0) -> Optional[Dict[str, Any]]:
    provider = provider_name()
    raw: Optional[str] = None
    if provider == "gemini":
        raw = await _gemini(system, [{"role": "user", "parts": parts}], schema, temperature)
    elif provider == "anthropic":
        raw = await _anthropic(system, parts, True, temperature)
    if not raw:
        return None
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw[raw.find("{"):]
    try:
        start, end = raw.find("{"), raw.rfind("}")
        return json.loads(raw[start:end + 1])
    except (ValueError, json.JSONDecodeError):
        log.warning("LLM returned invalid JSON")
        return None
