"""Sends malformed, extreme and unexpected input to every endpoint. Any 5xx answer, or any exception, is a bug."""
import json
import random
import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1 import chat
from app.core.config import settings
from app.core.security import auth_rate_limiter
from app.main import app

ODD = ["", " ", "\u0000", "a" * 5000, "🙂🥣", "இரும்பு", "' OR 1=1 --", "<script>", "NaN", "-1", None, True, [], {}, [None], -1, 0, 10**12, 1e308, 0.0001, "2026-02-30",
       "0001-01-01", "9999-12-31", str(uuid.UUID(int=0))]
BROKEN_FILES = [b"", b"%PDF-1.4 broken", b"\x89PNG\r\n\x1a\nbroken", b"\xff\xd8\xff broken", b"RIFF\x00\x00\x00\x00WAVE", b"\x00" * 4096]
SKIP = {("delete", "/api/v1/settings/account"), ("post", "/api/v1/auth/change-password")}  # they end the session under test; covered in test_api_flow


def _resolve(schema, spec):
    while "$ref" in schema:
        node = spec
        for part in schema["$ref"].lstrip("#/").split("/"):
            node = node[part]
        schema = node
    for key in ("anyOf", "oneOf", "allOf"):
        if key in schema:
            return _resolve(next((s for s in schema[key] if s.get("type") != "null"), {}), spec)
    return schema


def _valid(schema, spec, rnd):
    s = _resolve(schema, spec)
    if "enum" in s:
        return rnd.choice(s["enum"])
    kind, fmt = s.get("type"), s.get("format")
    if kind == "object":
        return {k: _valid(v, spec, rnd) for k, v in s.get("properties", {}).items()}
    if kind == "array":
        return [_valid(s.get("items", {}), spec, rnd)]
    if kind in ("integer", "number"):
        low, high = s.get("minimum", 1), s.get("maximum", 100)
        return rnd.choice([low, high, int((low + high) / 2)])
    if kind == "boolean":
        return rnd.choice([True, False])
    if fmt == "uuid":
        return str(uuid.uuid4())
    if fmt == "date":
        return "2000-01-31"
    if fmt == "email":
        return f"crash{rnd.randrange(10**9)}@example.com"
    if "pattern" in s and "|" in s["pattern"] and "(" in s["pattern"]:
        return s["pattern"].split("(", 1)[1].split(")")[0].split("|")[0]
    return "iron" * max(1, s.get("minLength", 1) // 4 + 1)


@pytest.mark.asyncio
async def test_no_endpoint_crashes_on_odd_input(monkeypatch):
    rnd = random.Random(7)
    spec = app.openapi()
    monkeypatch.setattr(chat.chat_limiter, "limit", 100000)
    monkeypatch.setattr(chat.voice_limiter, "limit", 100000)
    monkeypatch.setattr(auth_rate_limiter, "limit", 100000)
    failures, calls, limited = [], 0, 0
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test") as c:
            headers = {}
            for role in ("kavita.demo", "admin"):
                token = (await c.post("/api/v1/auth/login", json={"email": f"{role}@nutriai.app", "password": settings.DEMO_PASSWORD})).json()["token"]
                headers[role] = {"Authorization": f"Bearer {token}"}
            for path, ops in spec["paths"].items():
                for method, op in ops.items():
                    if (method, path) in SKIP:
                        continue
                    body = op.get("requestBody", {}).get("content", {})
                    json_schema = body.get("application/json", {}).get("schema")
                    ops_todo = [None] * 4
                    if json_schema:
                        fields = list(_resolve(json_schema, spec).get("properties", {}))
                        ops_todo = [None, None] + [(f, v) for f in fields for v in ODD] + [("*", v) for v in ([], None, "text", 5)]
                    for attempt, change in enumerate(ops_todo):
                        url, params = path, {}
                        for p in op.get("parameters", []):
                            value = _valid(p["schema"], spec, rnd) if attempt % 2 == 0 else rnd.choice(["x", "-1", "0", "🙂", "%00", "9" * 30, str(uuid.uuid4())])
                            if p["in"] == "path":
                                url = url.replace("{" + p["name"] + "}", str(value))
                            else:
                                params[p["name"]] = str(value)
                        kw = {}
                        if json_schema:
                            data = _valid(json_schema, spec, rnd)
                            if change:
                                data = change[1] if change[0] == "*" else {**data, change[0]: change[1]}
                            kw["content"] = json.dumps(data)
                            kw["headers"] = {"Content-Type": "application/json"}
                        elif "multipart/form-data" in body:
                            name = next(k for k, v in _resolve(body["multipart/form-data"]["schema"], spec)["properties"].items()
                                        if v.get("format") == "binary" or "contentMediaType" in v)
                            blob = BROKEN_FILES[attempt % len(BROKEN_FILES)]
                            kw["files"] = {name: (rnd.choice(["a.pdf", "a.png", "../../x", "🙂.jpg", "a.wav"]), blob, rnd.choice(["application/pdf", "image/png", "audio/wav", "x/y"]))}
                        who = "admin" if "/admin" in path else "kavita.demo"
                        kw["headers"] = {**kw.get("headers", {}), **headers[who]}
                        res = await c.request(method.upper(), url, params=params, **kw)
                        calls += 1
                        limited += res.status_code == 429
                        if res.status_code >= 500:
                            failures.append(f"{method.upper()} {url} {params} {change!r:.120} -> {res.status_code} {res.text[:160]}")
    assert limited == 0, "rate limiting hid part of this test"
    assert calls > 500
    assert not failures, "\n".join(failures[:60])
