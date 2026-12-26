"""Assistant skills, chat history, privacy switches and voice input. No AI service is called."""
import io
import json
import math
import struct
import wave
from pathlib import Path

import pytest

from app.core.errors import BadRequestException
from app.seed.data.ingredients import INGREDIENTS_SEED
from app.services.assessment import reference as ref
from app.services.llm import client, skills
from app.services.llm.assistant import triage
from app.services.llm.voice import check_wav
from tests.test_api_flow import _client, _db_up, _register, _run, _upload

ME = {"diet_type": "vegetarian", "allergens": [], "life_stage": ref.life_stage_for(25, "not_pregnant"), "pregnancy_status": "not_pregnant"}
MINE = {"results": {"type": "results", "labs": []}, "recipe": {"type": "recipe", "id": "r1"}, "progress": {"type": "progress", "today_logged": False}}
LANGS = ("en", "ta", "hi", "te", "ml")
needs_db = pytest.mark.skipif(not _db_up(), reason="database not reachable")


def _plan(q, me=None, personal=True):
    return skills.plan(q, INGREDIENTS_SEED, {**ME, **(me or {})}, personal)


def _names(p):
    return [i["name"] for c in p["cards"] for i in c.get("items", [])]


@pytest.mark.parametrize("q,expected", [
    ("Is ragi better than bajra?", ["Finger Millet (Ragi)", "Pearl Millet (Bajra)"]), ("sesame oil or ghee?", ["Sesame Oil (Gingelly)", "Cow Ghee"]),
    ("tell me about halim", ["Garden Cress Seeds (Halim / Aliv)"]), ("கேழ்வரகில் எவ்வளவு கால்சியம்?", ["Finger Millet (Ragi)"]),
    ("रागी और बाजरा की तुलना", ["Finger Millet (Ragi)", "Pearl Millet (Bajra)"]), ("how to steam rice", []), ("is it possible to date", []), ("I am tired", []),
])
def test_foods_are_found_by_everyday_names(q, expected):
    assert _names(_plan(q)) == expected


def test_food_card_values_are_the_database_values():
    card = _plan("ragi")["cards"][0]
    ragi = next(i for i in INGREDIENTS_SEED if i["name"].startswith("Finger Millet"))
    assert card["items"][0]["values"]["iron"] == round(ragi["nutrients"]["iron"], 1)
    assert card["items"][0]["source_ref"]


def test_best_foods_respect_diet_and_allergies():
    ranked = _plan("Which foods are rich in calcium?")["cards"][0]["items"]
    values = [i["values"]["calcium"] for i in ranked]
    assert values == sorted(values, reverse=True) and any("Sesame" in i["name"] for i in ranked)
    safe = _names(_plan("Which foods are rich in calcium?", {"allergens": ["sesame", "dairy"], "diet_type": "vegan"}))
    assert safe and not any("Sesame" in n or "Milk" in n for n in safe)


def test_daily_needs_are_the_icmr_values():
    rows = _plan("How much iron do I need each day?")["cards"][0]["rows"]
    assert rows == [{"key": "iron", "value": ref.RDA[ME["life_stage"]]["iron"], "unit": "mg"}]


@pytest.mark.parametrize("lang", LANGS)
def test_every_suggested_question_is_understood(lang):
    words = json.loads((Path(__file__).parents[2] / "frontend/src/locales" / f"{lang}.json").read_text(encoding="utf-8"))["assistant"]
    expected = {"iron_foods": "top_foods", "calcium_foods": "top_foods", "needs": "needs", "results": "results", "recipe": "recipe", "progress": "progress", "compare": "foods"}
    for key, kind in expected.items():
        q = words["s"][key]
        assert triage(q) is None, q
        assert [c["type"] for c in _plan(q, MINE)["cards"]] == [kind], (lang, key, q)
    assert {f for v in skills.FOLLOW_UPS.values() for f in v} | set(skills.DEFAULT_FOLLOW_UPS) <= set(words["s"])


@pytest.mark.parametrize("q", ["How many iron tablets should I take?", "Can I have vitamin D 60000 IU every day?", "60,000 IU sachet?", "एक दिन में कितनी आयरन की गोलियाँ लूँ?"])
def test_medicine_doses_are_always_refused(q):
    assert triage(q) == "dose"


def test_personal_answers_off():
    p = _plan("Explain my latest results", MINE, personal=False)
    assert p["cards"] == [] and p["lead"] == "consent_off" and p["actions"] == [{"id": "settings"}]


def test_every_lead_has_every_language():
    assert all(set(v) == set(LANGS) for v in skills.LEAD.values())


def _wav(seconds=1.0, volume=0.3, rate=16000):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(32767 * volume * math.sin(i / 8))) for i in range(int(seconds * rate))))
    return out.getvalue()


@pytest.mark.parametrize("data,code", [(b"", "VOICE_INVALID"), (b"not audio", "VOICE_INVALID"), (_wav()[:30], "VOICE_INVALID"), (_wav(70), "VOICE_INVALID"),
                                       (_wav(volume=0), "VOICE_EMPTY"), (_wav(0.1), "VOICE_EMPTY")])
def test_bad_recordings_are_refused(data, code):
    with pytest.raises(BadRequestException) as e:
        check_wav(data)
    assert e.value.code == code


def test_good_recording_passes():
    check_wav(_wav())


@needs_db
def test_chat_history_privacy_and_voice(monkeypatch):
    calls = []

    async def fake_text(system, prompt, history=None, temperature=0.3):
        calls.append(prompt)
        return "Your haemoglobin is 99 g/dL."  # an invented number

    async def fake_json(system, parts, schema, temperature=0.0, budget=None):
        calls.append("json")
        return {"text": "ragi iron"}

    async def go():
        async with _client() as c:
            _, h = await _register(c)
            _, other = await _register(c)
            rep = await _upload(c, h, "sample_report_adolescent.pdf")
            await c.post(f"/reports/{rep['id']}/confirm", headers=h)
            await c.post("/assessments", headers=h, json={"report_id": rep["id"]})

            r = (await c.post("/chat/message", headers=h, json={"message": "Explain my latest results", "input_mode": "voice"})).json()
            assert r["message"]["cards"][0]["type"] == "results"
            assert {"code": "HB", "value": 10.8, "unit": "g/dL"} in r["message"]["cards"][0]["labs"]
            await c.post("/chat/message", headers=h, json={"message": "ragi", "session_id": r["session_id"]})
            view = (await c.get(f"/chat/sessions/{r['session_id']}", headers=h)).json()
            assert [m["role"] for m in view["messages"]] == ["user", "assistant"] * 2 and view["messages"][3]["cards"][0]["type"] == "foods"
            assert [s["title"] for s in (await c.get("/chat/sessions", headers=h)).json()] == ["Explain my latest results"]
            assert (await c.get(f"/chat/sessions/{r['session_id']}", headers=other)).status_code == 404
            assert (await c.delete(f"/chat/sessions/{r['session_id']}", headers=other)).status_code == 404

            # An AI answer with an invented number is replaced; the card stays.
            monkeypatch.setattr(client, "provider_name", lambda: "gemini")
            monkeypatch.setattr(client, "generate_text", fake_text)
            monkeypatch.setattr(client, "generate_json", fake_json)
            g = (await c.post("/chat/message", headers=h, json={"message": "Explain my latest results"})).json()["message"]
            assert g["mode"] == "guarded_fallback" and "99" not in g["content"] and g["cards"] and "10.8" in calls[-1]

            # Privacy switches: results never reach the AI, and photos are not sent to it.
            await c.patch("/settings/consent", headers=h, json={"purpose": "chatbot", "granted": False})
            off = (await c.post("/chat/message", headers=h, json={"message": "Is ragi good for me?"})).json()["message"]
            assert "10.8" not in calls[-1] and off["cards"][0]["type"] == "foods"
            n = len(calls)
            await c.patch("/settings/consent", headers=h, json={"purpose": "report_ocr", "granted": False})
            import fitz
            page = fitz.open()
            page.new_page(width=200, height=200)
            png = page[0].get_pixmap().tobytes("png")
            up = await c.post("/reports", headers=h, files={"file": ("photo.png", png, "image/png")})
            assert up.status_code == 201 and len(calls) == n

            v = await c.post("/chat/transcribe", headers=h, data={"language": "en"}, files={"file": ("v.wav", _wav(), "audio/wav")})
            assert v.status_code == 200 and v.json() == {"text": "ragi iron"}
            assert (await c.delete(f"/chat/sessions/{r['session_id']}", headers=h)).status_code == 204
    _run(go)
