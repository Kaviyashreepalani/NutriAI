"""End-to-end API flow against a real PostgreSQL database (skipped when DATABASE_URL is unreachable).

Covers the full user journey plus the security bugs fixed in v2: password checks, no self-made admins,
no raw-key tokens, ownership (IDOR), 404s that are 404s, and the safety gate.
"""
import asyncio
import os
import uuid
from datetime import date

import httpx
import pytest

from app.core.config import settings
from app.db.session import async_engine, check_database
from app.main import app

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def _run(coro):
    async def wrapper():
        try:
            return await coro()
        finally:
            await async_engine.dispose()
    return asyncio.run(wrapper())


def _db_up() -> bool:
    return _run(check_database)


pytestmark = pytest.mark.skipif(not _db_up(), reason="database not reachable")


def _client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1", timeout=60)


async def _register(c, email=None, dob="1997-04-10"):
    email = email or f"t{uuid.uuid4().hex[:10]}@example.com"
    r = await c.post("/auth/register", json={"full_name": "Test User", "email": email, "password": "Secret123",
                                             "date_of_birth": dob, "consent_data": True, "consent_health": True})
    assert r.status_code == 201, r.text
    return email, {"Authorization": f"Bearer {r.json()['token']}"}


async def _upload(c, h, name):
    with open(os.path.join(FIX, name), "rb") as fh:
        r = await c.post("/reports", headers=h, files={"file": (name, fh.read(), "application/pdf")})
    assert r.status_code == 201, r.text
    return r.json()


def test_auth_security():
    async def go():
        async with _client() as c:
            r = await c.post("/auth/login", json={"email": "admin@nutriai.app", "password": "wrong-password1"})
            assert r.status_code == 401
            r = await c.post("/auth/login", json={"email": "admin@nutriai.app", "password": settings.DEMO_PASSWORD})
            assert r.status_code == 200 and r.json()["user"]["role"] == "admin"

            email, h = await _register(c)
            me = await c.get("/auth/me", headers=h)
            assert me.json()["role"] == "user"
            r = await c.post("/auth/register", json={"full_name": "X Y", "email": f"z{uuid.uuid4().hex[:8]}@ex.com", "password": "Secret123",
                                                     "date_of_birth": "1995-01-01", "consent_data": True, "consent_health": True, "role": "admin"})
            assert r.status_code == 201 and r.json()["user"]["role"] == "user"  # role cannot be self-assigned
            r = await c.post("/auth/register", json={"full_name": "Dup", "email": email, "password": "Secret123", "date_of_birth": "1995-01-01",
                                                     "consent_data": True, "consent_health": True})
            assert r.status_code == 409
            minor_dob = date(date.today().year - 15, 1, 1).isoformat()
            r = await c.post("/auth/register", json={"full_name": "Minor", "email": f"m{uuid.uuid4().hex[:8]}@ex.com", "password": "Secret123",
                                                     "date_of_birth": minor_dob, "consent_data": True, "consent_health": True})
            assert r.status_code == 400 and r.json()["error"]["code"] == "GUARDIAN_CONSENT_REQUIRED"
            assert (await c.get("/auth/me", headers={"Authorization": "Bearer dev-admin"})).status_code == 401
            assert (await c.get("/admin/audit-logs", headers=h)).status_code == 403
    _run(go)


def test_full_journey_and_ownership():
    async def go():
        async with _client() as c:
            _, h = await _register(c)
            _, other = await _register(c)

            rep = await _upload(c, h, "sample_report_adolescent.pdf")
            codes = {r["parameter_code"] for r in rep["results"]}
            assert {"HB", "FERRITIN", "MCV"} <= codes

            # another user cannot read, edit or confirm it, and gets a plain 404
            assert (await c.get(f"/reports/{rep['id']}", headers=other)).status_code == 404
            hb = next(r for r in rep["results"] if r["parameter_code"] == "HB")
            r = await c.patch(f"/reports/{rep['id']}/results", headers=other, json={"corrections": [{"id": hb["id"], "value": 14}]})
            assert r.status_code == 404
            assert (await c.post(f"/reports/{rep['id']}/confirm", headers=other)).status_code == 404
            assert (await c.get(f"/reports/{uuid.uuid4()}", headers=h)).status_code == 404

            # implausible correction rejected; real correction persists and recomputes the flag
            r = await c.patch(f"/reports/{rep['id']}/results", headers=h, json={"corrections": [{"id": hb["id"], "value": 95}]})
            assert r.status_code == 400 and r.json()["error"]["code"] == "IMPLAUSIBLE_VALUE"
            r = await c.patch(f"/reports/{rep['id']}/results", headers=h, json={"corrections": [{"id": hb["id"], "value": 11.6}]})
            assert next(x for x in r.json()["results"] if x["parameter_code"] == "HB")["canonical_value"] == 11.6

            # assessment requires confirmation, and cannot use someone else's report
            assert (await c.post("/assessments", headers=h, json={"report_id": rep["id"]})).status_code == 400
            assert (await c.post(f"/reports/{rep['id']}/confirm", headers=h)).status_code == 200
            assert (await c.post("/assessments", headers=other, json={"report_id": rep["id"]})).status_code == 404
            a = (await c.post("/assessments", headers=h, json={"report_id": rep["id"]})).json()
            assert a["anaemia_severity"] == "mild" and a["generation_allowed"]

            await c.patch("/profile", headers=h, json={"diet_type": "vegetarian", "allergens": ["sesame", "peanuts"], "budget_per_serving_inr": 30})
            g = await c.post("/formulations/generate", headers=h, json={"assessment_id": a["id"], "format_slug": "laddoos", "language": "ta"})
            assert g.status_code == 201, g.text
            recs = g.json()["recommendations"]
            assert 1 <= len(recs) <= 3
            for rec in recs:
                assert all("sesame" not in i["allergens"] and "peanut" not in i["allergens"] for i in rec["formulation"]["ingredients"])
                assert rec["formulation"]["validation"]["passed"]
                assert rec["explanation"]["ta"]["summary"]
            rid = recs[0]["id"]
            assert (await c.get(f"/recommendations/{rid}", headers=other)).status_code == 404
            d = (await c.get(f"/recommendations/{rid}?language=hi", headers=h)).json()
            assert "hi" in d["explanation"]
            pdf = await c.get(f"/recommendations/{rid}/report.pdf", headers=h)
            assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
            if len(recs) >= 2:
                cmp_ = await c.get(f"/recommendations/compare?ids={recs[0]['id']},{recs[1]['id']}", headers=h)
                assert cmp_.status_code == 200 and len(cmp_.json()) == 2

            # cart / checkout with the user's own formulation; others cannot buy it
            fid = recs[0]["formulation"]["id"]
            assert (await c.post("/cart/items", headers=other, json={"formulation_id": fid})).status_code == 404
            cart = (await c.post("/cart/items", headers=h, json={"formulation_id": fid, "quantity": 2})).json()
            assert cart["count"] == 2
            bad = await c.post("/checkout", headers=h, json={"shipping_address": {"full_name": "T", "phone": "123", "address_line": "x",
                                                                                 "city": "C", "state": "S", "pin_code": "000000"}})
            assert bad.status_code == 422
            o = await c.post("/checkout", headers=h, json={"shipping_address": {"full_name": "Test User", "phone": "9876543210",
                             "address_line": "12 Main Road", "city": "Chennai", "state": "Tamil Nadu", "pin_code": "600001"}})
            assert o.status_code == 201 and o.json()["status"] == "confirmed"
            assert (await c.get("/cart", headers=h)).json()["count"] == 0

            # progress
            p = (await c.post("/progress/plans", headers=h, json={"recommendation_id": rid})).json()
            assert p["plan"]["today_logged"] is False
            p = (await c.post("/progress/log", headers=h, json={})).json()
            assert p["plan"]["today_logged"] is True and p["plan"]["streak_days"] == 1
            assert p["lab_trend"][0]["hb"] == 11.6

            # chat safety + grounding
            e = (await c.post("/chat/message", headers=h, json={"message": "I have chest pain and fainted"})).json()
            assert e["message"]["mode"] == "safety_emergency"
            q = (await c.post("/chat/message", headers=h, json={"message": "Does tea reduce iron absorption?", "session_id": e["session_id"]})).json()
            assert q["message"]["sources"] and q["message"]["sources"][0]["slug"] == "tea-coffee-and-iron"

            assert (await c.get("/dashboard", headers=h)).status_code == 200
            exp = await c.get("/settings/export", headers=h)
            assert exp.status_code == 200 and b"password_hash" not in exp.content
            assert (await c.delete("/settings/account", headers=h)).status_code == 204
            assert (await c.get("/auth/me", headers=h)).status_code == 401
    _run(go)


def test_safety_gate_blocks_severe():
    async def go():
        async with _client() as c:
            _, h = await _register(c)
            rep = await _upload(c, h, "sample_report_severe.pdf")
            assert (await c.post(f"/reports/{rep['id']}/confirm", headers=h)).status_code == 200
            a = (await c.post("/assessments", headers=h, json={"report_id": rep["id"]})).json()
            assert a["safety_status"] == "blocked" and not a["generation_allowed"]
            g = await c.post("/formulations/generate", headers=h, json={"assessment_id": a["id"], "format_slug": "bars"})
            assert g.status_code == 400 and g.json()["error"]["code"] == "SAFETY_GATE_BLOCKED"
            # manual implausible lab value is rejected
            r = await c.post("/assessments", headers=h, json={"manual_labs": {"HB": 45}})
            assert r.status_code == 400
    _run(go)


def test_password_change_ends_old_sessions():
    async def go():
        async with _client() as c:
            email, h = await _register(c)
            r = await c.post("/auth/change-password", headers=h, json={"current_password": "wrong", "new_password": "NewSecret456"})
            assert r.status_code == 400 and r.json()["error"]["code"] == "WRONG_PASSWORD"
            r = await c.post("/auth/change-password", headers=h, json={"current_password": "Secret123", "new_password": "NewSecret456"})
            assert r.status_code == 200
            assert (await c.get("/auth/me", headers=h)).status_code == 401
            assert (await c.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['token']}"})).status_code == 200
            assert (await c.post("/auth/login", json={"email": email, "password": "Secret123"})).status_code == 401
            assert (await c.post("/auth/login", json={"email": email, "password": "NewSecret456"})).status_code == 200
    _run(go)


def test_vitamin_d_design_flow():
    async def go():
        async with _client() as c:
            _, h = await _register(c)
            _, other = await _register(c)
            body = {"age": 72, "sex": "male", "format": "laddoo", "diet_type": "vegetarian", "vitd_ng_ml": 15, "dose_iu": 800}
            r = await c.post("/vitamin-d/design", headers=h, json=body)
            assert r.status_code == 201, r.text
            d = r.json()
            assert d["assessment"]["status"] == "insufficient" and d["options"][0]["vitamin_d"]["label_iu"] == 800
            assert all(i["source_ref"] for i in d["options"][0]["ingredients"])
            assert (await c.get(f"/vitamin-d/designs/{d['id']}", headers=other)).status_code == 404
            pdf = await c.get(f"/vitamin-d/designs/{d['id']}/report.pdf", headers=h)
            assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
            assert len((await c.get("/vitamin-d/designs", headers=h)).json()) == 1
            assert b"vitamin_d_designs" in (await c.get("/settings/export", headers=h)).content
            for change, code in (({"age": 30}, "DOSE_NOT_ALLOWED"), ({"vitd_ng_ml": 80}, "VITD_SAFETY_BLOCKED"), ({"vitd_ng_ml": 900}, "IMPLAUSIBLE_VALUE"),
                                 ({"conditions": ["kidney_disease"]}, "VITD_SAFETY_BLOCKED"), ({"age": 2, "dose_iu": 400}, "VITD_FORMAT_AGE")):
                r = await c.post("/vitamin-d/design", headers=h, json={**body, **change})
                assert r.status_code >= 400 and r.json()["error"]["code"] == code, r.text
            assert (await c.delete(f"/vitamin-d/designs/{d['id']}", headers=h)).status_code == 204
            assert (await c.post("/vitamin-d/design", json=body)).status_code == 401
            assert (await c.get("/public/vitamin-d")).json()["requirements"][0]["rda_iu"] == 600
    _run(go)
