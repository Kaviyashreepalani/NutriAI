"""NutriAI assistant: grounded, multilingual Q&A.

Pipeline for every message:
 1. Safety triage (deterministic): emergency symptoms -> urgent-care message; requests for medicine doses -> refusal.
 2. Skills (see skills.py): exact cards from the database, such as food values, the user's results or recipe.
    Retrieval: rank the reviewed Learn articles by keyword overlap with the question.
 3. Gemini answers using ONLY the user's own results (context JSON) + retrieved article text + chat history.
 4. Number Guard: any number not present in that grounding is rejected -> deterministic answer instead.
 5. Without an API key, the best-matching article is returned in the user's language.
"""
import re
from typing import Any, Dict, List, Optional, Tuple

from app.services.llm import client, skills
from app.services.llm.explanations import LANG_NAMES
from app.services.llm.number_guard import NumberGuard

EMERGENCY_PATTERNS = [
    r"chest pain", r"faint(ed|ing)?", r"unconscious", r"can'?t breathe", r"cannot breathe", r"severe(ly)? breathless",
    r"vomiting blood", r"blood in (stool|vomit)", r"heavy bleeding", r"suicid", r"kill myself",
    r"நெஞ்சு வலி", r"மயக்கம்", r"सीने में दर्द", r"बेहोश", r"ఛాతి నొప్పి", r"స్పృహ", r"നെഞ്ചുവേദന", r"ബോധം",
]
DOSE_PATTERNS = [r"how many (\w+ ){0,3}(tablets?|pills?|capsules?|sachets?|injections?)\b", r"how many mg", r"\d[\d,]*\s*(k\s*)?iu\b",
                 r"(எத்தனை|कितनी|ఎన్ని|എത്ര).{0,30}(மாத்திரை|गोली|गोलियाँ|गोलियां|टैबलेट|టాబ్లెట్|మాత్ర|ഗുളിക)", r"(dose|dosage) of", r"how much iron (tablet|supplement|syrup)",
                 r"can i take .* (tablets?|supplements?|injection)", r"which (tablet|medicine|supplement)"]

EMERGENCY_MSG = {
    "en": "Your symptoms may need urgent medical care. Please go to the nearest hospital or call 108 / 112 now. NutriAI cannot help in an emergency.",
    "ta": "உங்கள் அறிகுறிகளுக்கு அவசர மருத்துவ சிகிச்சை தேவைப்படலாம். உடனே அருகிலுள்ள மருத்துவமனைக்குச் செல்லுங்கள் அல்லது 108 / 112 ஐ அழையுங்கள்.",
    "hi": "आपके लक्षणों के लिए तुरंत चिकित्सा सहायता की ज़रूरत हो सकती है। कृपया अभी नज़दीकी अस्पताल जाएँ या 108 / 112 पर कॉल करें।",
    "te": "మీ లక్షణాలకు అత్యవసర వైద్య సహాయం అవసరం కావచ్చు. వెంటనే దగ్గరలోని ఆసుపత్రికి వెళ్లండి లేదా 108 / 112 కి కాల్ చేయండి.",
    "ml": "നിങ്ങളുടെ ലക്ഷണങ്ങൾക്ക് അടിയന്തര ചികിത്സ ആവശ്യമായേക്കാം. ഉടൻ അടുത്തുള്ള ആശുപത്രിയിൽ പോകുക അല്ലെങ്കിൽ 108 / 112 വിളിക്കുക.",
}
DOSE_MSG = {
    "en": "I can't advise on medicines or doses. Iron, vitamin D and other supplements should be taken only as prescribed by a doctor or your health worker. I'm happy to explain foods and your NutriAI results.",
    "ta": "மருந்துகள் அல்லது அளவுகள் பற்றி என்னால் ஆலோசனை கூற முடியாது. இரும்புச்சத்து மற்றும் பிற சப்ளிமென்ட்களை மருத்துவர் அல்லது சுகாதாரப் பணியாளர் பரிந்துரைத்தபடி மட்டுமே எடுக்கவும்.",
    "hi": "मैं दवाओं या उनकी मात्रा के बारे में सलाह नहीं दे सकती। आयरन और अन्य सप्लीमेंट केवल डॉक्टर या स्वास्थ्य कार्यकर्ता की सलाह पर ही लें।",
    "te": "మందులు లేదా మోతాదుల గురించి నేను సలహా ఇవ్వలేను. ఐరన్ మరియు ఇతర సప్లిమెంట్లను డాక్టర్ లేదా ఆరోగ్య కార్యకర్త సూచించినట్లే తీసుకోండి.",
    "ml": "മരുന്നുകളെക്കുറിച്ചോ അളവുകളെക്കുറിച്ചോ ഉപദേശിക്കാൻ എനിക്ക് കഴിയില്ല. ഇരുമ്പും മറ്റ് സപ്ലിമെന്റുകളും ഡോക്ടറോ ആരോഗ്യ പ്രവർത്തകയോ നിർദ്ദേശിച്ചതുപോലെ മാത്രം കഴിക്കുക.",
}
NO_MATCH_MSG = {
    "en": "I can help with anaemia, iron-rich foods, vitamin C pairing, your lab results and your NutriAI product. Could you ask in a little more detail?",
    "ta": "இரத்த சோகை, இரும்புச்சத்து நிறைந்த உணவுகள், உங்கள் ஆய்வக முடிவுகள் மற்றும் NutriAI தயாரிப்பு பற்றி உதவ முடியும். இன்னும் கொஞ்சம் விரிவாகக் கேட்க முடியுமா?",
    "hi": "मैं एनीमिया, आयरन से भरपूर भोजन, आपकी जाँच रिपोर्ट और आपके NutriAI उत्पाद के बारे में मदद कर सकती हूँ। क्या आप थोड़ा और विस्तार से पूछ सकती हैं?",
    "te": "రక్తహీనత, ఐరన్ అధిక ఆహారాలు, మీ ల్యాబ్ ఫలితాలు మరియు మీ NutriAI ఉత్పత్తి గురించి సహాయం చేయగలను. కొంచెం వివరంగా అడగగలరా?",
    "ml": "വിളർച്ച, ഇരുമ്പ് സമ്പുഷ്ടമായ ഭക്ഷണം, നിങ്ങളുടെ ലാബ് ഫലങ്ങൾ, NutriAI ഉൽപ്പന്നം എന്നിവയെക്കുറിച്ച് സഹായിക്കാം. കുറച്ചുകൂടി വിശദമായി ചോദിക്കാമോ?",
}

SYSTEM = (
    "You are the NutriAI assistant for Indian adolescent girls and women (10-49 years) on nutrition for preventing anaemia and vitamin D deficiency. "
    "Answer ONLY from the USER CONTEXT and KNOWLEDGE sections. If they do not contain the answer, say you are not sure and "
    "suggest asking a doctor or health worker. Rules: never diagnose; never prescribe or give medicine/supplement doses; "
    "never say a food cures or treats anaemia; only use numbers that appear in USER CONTEXT or KNOWLEDGE, copied exactly; "
    "for severe symptoms advise urgent care. When CARDS are given, the app already shows them under your answer with every number: "
    "use the one or two numbers that answer the question and say what they mean for this person; do not list the rest or talk about 'the card'. Never suggest a food that contains one of the user's allergens. Start with the direct answer: no greeting, no filler, no repeated advice to see a doctor unless the topic needs it. "
    "If the question is not about food, nutrition, anaemia, vitamin D or this app, say that you can only help with those. Reply in the requested language and script, in at most 120 words, warm and simple."
)

TOKEN_RE = re.compile(r"[\w஀-௿ऀ-ॿఀ-౿ഀ-ൿ]+", re.UNICODE)


def _tokens(text: str) -> List[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "") if len(t) > 2]


def triage(message: str) -> Optional[str]:
    low = message.lower()
    if any(re.search(p, low) for p in EMERGENCY_PATTERNS):
        return "emergency"
    if any(re.search(p, low) for p in DOSE_PATTERNS):
        return "dose"
    return None


def retrieve(question: str, articles: List[Dict[str, Any]], language: str, k: int = 2) -> List[Dict[str, Any]]:
    q = set(_tokens(question))
    scored: List[Tuple[float, Dict[str, Any]]] = []
    for a in articles:
        kw = set(t for k_ in a.get("keywords", []) for t in _tokens(k_))
        title = a["title"].get(language) or a["title"].get("en", "")
        body = a["body"].get(language) or a["body"].get("en", "")
        words = set(_tokens(title + " " + body + " " + a["body"].get("en", "")))
        score = 3.0 * len(q & kw) + len(q & words)
        if score > 0:
            scored.append((score, a))
    scored.sort(key=lambda s: -s[0])
    return [a for _, a in scored[:k]]


def _first_paragraph(article: Dict[str, Any], language: str) -> str:
    body = article["body"].get(language) or article["body"].get("en", "")
    return body.split("\n\n")[0].strip()


async def answer(
    message: str,
    language: str,
    articles: List[Dict[str, Any]],
    user_context: Dict[str, Any],
    history: List[Dict[str, str]],
    skill: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    lang = language if language in LANG_NAMES else "en"
    skill = skill or {"cards": [], "actions": [], "lead": None, "follow_ups": []}
    extra = {"cards": skill["cards"], "actions": skill["actions"], "follow_ups": skill["follow_ups"]}
    nothing: Dict[str, Any] = {"cards": [], "actions": [], "follow_ups": []}
    kind = triage(message)
    if kind == "emergency":
        return {"content": EMERGENCY_MSG[lang], "mode": "safety_emergency", "sources": [], "number_guard_passed": True, **nothing}
    if kind == "dose":
        return {"content": DOSE_MSG[lang], "mode": "safety_dose", "sources": [], "number_guard_passed": True, **nothing}

    hits = retrieve(message, articles, lang)
    sources = [{"slug": a["slug"], "title": a["title"].get(lang) or a["title"].get("en")} for a in hits]
    knowledge = "\n\n".join(f"[{a['slug']}] {a['body'].get('en', '')}" for a in hits) or "(no matching article)"

    lead = skills.LEAD[skill["lead"]][lang] if skill["lead"] else None
    if lead and not skill["cards"]:
        # Nothing to look up (no results yet, or personal answers are off): say so plainly.
        return {"content": lead, "mode": "skill", "sources": [], "number_guard_passed": True, **extra}
    if skill["cards"] and skill["lead"] != "recipe":
        sources = []  # the card names its own source

    if client.is_available():
        prompt = (
            f"Reply language: {LANG_NAMES[lang]}\n\nUSER CONTEXT (this user's own NutriAI results):\n{user_context}\n\n"
            f"CARDS:\n{skill['cards'] or '(none)'}\n\nKNOWLEDGE:\n{knowledge}\n\nQUESTION: {message}"
        )
        text = await client.generate_text(SYSTEM, prompt, history=history[-8:], temperature=0.3)
        if text:
            ok, problems = NumberGuard.audit_llm_response(text, {"ctx": user_context, "cards": skill["cards"], "kb": knowledge, "q": message})
            if ok:
                return {"content": text.strip(), "mode": "ai", "sources": sources, "number_guard_passed": True, **extra}
            fallback = lead or (_first_paragraph(hits[0], lang) if hits else NO_MATCH_MSG[lang])
            return {"content": fallback, "mode": "guarded_fallback", "sources": sources[:1], "number_guard_passed": False, "rejected": problems, **extra}

    if lead:
        return {"content": lead, "mode": "skill", "sources": sources[:1], "number_guard_passed": True, **extra}
    if hits:
        return {"content": _first_paragraph(hits[0], lang), "mode": "knowledge_base", "sources": sources[:1], "number_guard_passed": True, **extra}
    return {"content": NO_MATCH_MSG[lang], "mode": "knowledge_base", "sources": [], "number_guard_passed": True, **extra}
