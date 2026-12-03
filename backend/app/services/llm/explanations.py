"""Plain-language explanations of a computed formulation.

The facts (numbers) come only from the deterministic pipeline. Gemini may rephrase them into friendly
text in the user's language; the Number Guard rejects any output with a number that is not in the facts.
If the LLM is unavailable or rejected, a deterministic template in the same language is used.
"""
from typing import Any, Dict, Tuple

from app.services.llm import client
from app.services.llm.number_guard import NumberGuard

LANG_NAMES = {"en": "English", "ta": "Tamil", "hi": "Hindi", "te": "Telugu", "ml": "Malayalam"}

TEMPLATES = {
    "en": ("{name} gives {iron} mg of iron in one {serving} g serving (about {pct}% of your daily need). "
           "{vitc_src} adds {vitc} mg of vitamin C to help your body absorb that iron. "
           "It costs about Rs {cost} per serving and fits your diet and allergy choices."),
    "ta": ("{name} ஒரு {serving} கிராம் பரிமாறலில் {iron} மி.கி இரும்புச்சத்தை வழங்குகிறது (தினசரி தேவையில் சுமார் {pct}%). "
           "இரும்புச்சத்தை உடல் உறிஞ்ச உதவ {vitc_src} {vitc} மி.கி வைட்டமின் C சேர்க்கிறது. "
           "ஒரு பரிமாறலுக்கு சுமார் ₹{cost}; உங்கள் உணவு முறை மற்றும் ஒவ்வாமை தேர்வுகளுக்கு ஏற்றது."),
    "hi": ("{name} एक {serving} ग्राम सर्विंग में {iron} मि.ग्रा. आयरन देता है (आपकी दैनिक ज़रूरत का लगभग {pct}%)। "
           "आयरन के अवशोषण में मदद के लिए {vitc_src} {vitc} मि.ग्रा. विटामिन C जोड़ता है। "
           "प्रति सर्विंग लगभग ₹{cost}; यह आपके आहार और एलर्जी विकल्पों के अनुसार है।"),
    "te": ("{name} ఒక {serving} గ్రాముల సర్వింగ్‌లో {iron} మి.గ్రా. ఐరన్ ఇస్తుంది (మీ రోజువారీ అవసరంలో సుమారు {pct}%). "
           "ఐరన్‌ను శరీరం గ్రహించడానికి {vitc_src} {vitc} మి.గ్రా. విటమిన్ C జోడిస్తుంది. "
           "ఒక సర్వింగ్‌కు సుమారు ₹{cost}; మీ ఆహార విధానం మరియు అలర్జీ ఎంపికలకు సరిపోతుంది."),
    "ml": ("{name} ഒരു {serving} ഗ്രാം സെർവിംഗിൽ {iron} മി.ഗ്രാം ഇരുമ്പ് നൽകുന്നു (ദൈനംദിന ആവശ്യത്തിന്റെ ഏകദേശം {pct}%). "
           "ഇരുമ്പ് ശരീരം ആഗിരണം ചെയ്യാൻ സഹായിക്കാൻ {vitc_src} {vitc} മി.ഗ്രാം വിറ്റാമിൻ C ചേർക്കുന്നു. "
           "ഒരു സെർവിംഗിന് ഏകദേശം ₹{cost}; നിങ്ങളുടെ ഭക്ഷണരീതിക്കും അലർജി തിരഞ്ഞെടുപ്പുകൾക്കും അനുയോജ്യം."),
}

SYSTEM = (
    "You explain a computed food formulation to an Indian girl or woman in simple, warm language. "
    "Rules: use ONLY numbers that appear in the FACTS JSON, copied exactly; never add new numbers. "
    "Never diagnose, never promise to cure or treat anaemia, never give medicine or supplement doses. "
    "Write for a reading level of about 12 years. Use the requested language and its script."
)

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "summary": {"type": "STRING", "description": "2-3 sentences explaining what this product does for the user"},
        "highlights": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "3 short bullet points"},
        "tip": {"type": "STRING", "description": "one practical eating tip (e.g. avoid tea within an hour)"},
    },
    "required": ["summary", "highlights", "tip"],
}

TIPS = {
    "en": "Avoid tea or coffee for an hour before and after eating it, so the iron is absorbed better.",
    "ta": "இரும்புச்சத்து நன்றாக உறிஞ்சப்பட, சாப்பிடுவதற்கு ஒரு மணி நேரம் முன்பும் பின்பும் டீ, காபி தவிர்க்கவும்.",
    "hi": "आयरन बेहतर अवशोषित हो, इसके लिए खाने से एक घंटा पहले और बाद में चाय या कॉफ़ी न लें।",
    "te": "ఐరన్ బాగా గ్రహించబడాలంటే, తినడానికి గంట ముందు మరియు తర్వాత టీ లేదా కాఫీ తాగకండి.",
    "ml": "ഇരുമ്പ് നന്നായി ആഗിരണം ചെയ്യാൻ, കഴിക്കുന്നതിന് ഒരു മണിക്കൂർ മുമ്പും ശേഷവും ചായയോ കാപ്പിയോ ഒഴിവാക്കുക.",
}


def build_facts(product_name: str, option: Dict[str, Any], targets: Dict[str, Any], language: str) -> Dict[str, Any]:
    totals = option["validation"]["totals"]
    bio = option["bioavailability"]
    rda_iron = float(targets.get("rda_daily", {}).get("iron", 0) or 0)
    vitc_src = max(option["ingredients"], key=lambda i: float((i.get("nutrients") or {}).get("vit_c", 0)) * i["grams_per_serving"])
    iron_src = max(option["ingredients"], key=lambda i: float((i.get("nutrients") or {}).get("iron", 0)) * i["grams_per_serving"])
    local = (vitc_src.get("local_names") or {}).get(language)
    return {
        "product_name": product_name,
        "serving_size_g": option["serving_size_g"],
        "iron_mg": round(totals["iron"], 1),
        "iron_pct_of_daily_need": round(totals["iron"] / rda_iron * 100) if rda_iron else None,
        "vitamin_c_mg": round(totals["vit_c"], 1),
        "main_vitamin_c_source": local or vitc_src["name"].split(" (")[0],
        "main_iron_source": (iron_src.get("local_names") or {}).get(language) or iron_src["name"].split(" (")[0],
        "estimated_absorbable_iron_mg": bio["absorbable_iron_mg"],
        "folate_ug": round(totals["folate"], 1),
        "protein_g": round(totals["protein"], 1),
        "added_sugar_g": round(totals["added_sugar"], 1),
        "cost_per_serving_inr": option["validation"]["cost_per_serving_inr"],
        "ingredients": [i["name"].split(" (")[0] for i in option["ingredients"]],
        "avoid_tea_coffee_hours_before_after": 1,
        "servings_per_day": 1,
    }


def template_explanation(facts: Dict[str, Any], language: str) -> Dict[str, Any]:
    lang = language if language in TEMPLATES else "en"
    summary = TEMPLATES[lang].format(
        name=facts["product_name"], iron=facts["iron_mg"], serving=f"{facts['serving_size_g']:g}",
        pct=facts["iron_pct_of_daily_need"], vitc_src=facts["main_vitamin_c_source"], vitc=facts["vitamin_c_mg"],
        cost=f"{facts['cost_per_serving_inr']:.0f}",
    )
    return {"summary": summary, "highlights": [], "tip": TIPS[lang], "generated_by": "template"}


async def explain(facts: Dict[str, Any], language: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Returns (explanation, audit). audit records whether the AI text passed the Number Guard."""
    lang = language if language in LANG_NAMES else "en"
    fallback = template_explanation(facts, lang)
    if not client.is_available():
        return fallback, {"provider": "none", "number_guard_passed": None}
    prompt = (
        f"Language: {LANG_NAMES[lang]}.\nFACTS JSON:\n{facts}\n\n"
        "Explain why this product suits the user, mention the iron and vitamin C pairing and the cost."
    )
    out = await client.generate_json(SYSTEM, [{"text": prompt}], SCHEMA, temperature=0.3)
    if not out or not isinstance(out.get("summary"), str):
        return fallback, {"provider": client.provider_name(), "number_guard_passed": None, "error": "no_output"}
    text = " ".join([out.get("summary", ""), *[str(h) for h in out.get("highlights", [])], str(out.get("tip", ""))])
    ok, problems = NumberGuard.audit_llm_response(text, facts)
    if not ok:
        return fallback, {"provider": client.provider_name(), "number_guard_passed": False, "rejected": problems}
    return (
        {"summary": out["summary"], "highlights": [str(h) for h in out.get("highlights", [])][:4], "tip": out.get("tip") or TIPS[lang], "generated_by": "ai"},
        {"provider": client.provider_name(), "number_guard_passed": True},
    )
