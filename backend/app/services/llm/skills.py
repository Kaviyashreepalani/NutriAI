"""What the assistant can look up or do by itself, in five languages.

`plan()` reads a question and returns cards (exact figures from the database), actions (buttons the app shows)
and follow-up questions. No AI is involved, so these work without an API key and their numbers are always the
app's own. When AI is available it only puts the cards into words.
"""
import re
from typing import Any, Dict, Iterable, List, Optional

from app.services.assessment import reference as ref
from app.services.formulation.candidates import filter_candidate_ingredients

NUTRIENT_WORDS = {
    "iron": r"\biron\b|இரும்பு|आयरन|लौह|ఐరన్|ఇనుము|ഇരുമ്പ്|അയൺ",
    "calcium": r"\bcalcium\b|கால்சியம்|कैल्शियम|కాల్షియం|കാൽസ്യം|കാത്സ്യം",
    "protein": r"\bproteins?\b|புரதம|புரதச்|प्रोटीन|ప్రోటీన్|పోషక మాంస|പ്രോട്ടീൻ",
    "vit_c": r"\bvitamin c\b|வைட்டமின் c|विटामिन (c|सी)|విటమిన్ (c|సి)|വിറ്റാമിൻ (c|സി)",
    "folate": r"\bfolate\b|\bfolic\b|ஃபோலேட்|ஃபோலிக்|फोलेट|फोलिक|ఫోలేట్|ఫోలిక్|ഫോളേറ്റ്|ഫോളിക്",
    "fibre": r"\bfib(re|er)\b|நார்ச்சத்து|फाइबर|రేశా|ఫైబర్|നാര്",
}
FOOD_WORDS = r"\bfoods?\b|\brich\b|\bsources?\b|\bhighest\b|\bbest\b|\btop\b|\beat\b|உணவு|நிறைந்த|சாப்பிட|खाद्य|भोजन|खाना|खाने|खाऊँ|भरपूर|ఆహార|తినాలి|ఎక్కువ|ഭക്ഷണ|കഴിക്ക|കൂടുതൽ"
NEED_WORDS = r"\bneeds?\b|\brequire|\brda\b|per day|each day|every day|\bdaily\b|தேவை|ज़रूरत|जरूरत|ज़रूरी मात्रा|चाहिए|అవసరం|కావాలి|വേണം|ആവശ്യ"
RESULT_WORDS = (r"\bmy\b.{0,30}\b(results?|reports?|blood|tests?|labs?|ha?emoglobin|hb|ferritin)\b|முடிவு|அறிக்கை|என் .*ஹீமோகுளோபின்|रिपोर्ट|नतीज|परिणाम|मेरा हीमोग्लोबिन"
                r"|ఫలిత|రిపోర్ట్|నా హిమోగ్లోబిన్|ഫലങ്ങ|ഫലം|റിപ്പോർട്ട്|എന്റെ ഹീമോഗ്ലോബിൻ")
RECIPE_WORDS = r"\brecipes?\b|\bmy (product|laddoo|bar|chikki|mix)\b|செய்முறை|रेसिपी|నా రెసిపీ|రెసిపీ|പാചകക്കുറിപ്പ|റെസിപ്പി"
PROGRESS_WORDS = r"\bprogress\b|\bstreak\b|\blog\b|\btoday'?s serving\b|முன்னேற்ற|இன்றைய|प्रगति|आज की सर्विंग|పురోగతి|ఈరోజు|പുരോഗതി|ഇന്നത്തെ"
VITD_WORDS = r"\bvitamin d\b|வைட்டமின் d|विटामिन (d|डी)|విటమిన్ (d|డి)|വിറ്റാമിൻ (d|ഡി)"
UPLOAD_WORDS = r"\bupload\b|பதிவேற்ற|अपलोड|అప్‌లోడ్|అప్లోడ్|അപ്‌ലോഡ്|അപ്ലോഡ്"

CARD_NUTRIENTS = ("energy", "protein", "iron", "calcium", "vit_c", "folate", "fibre")
UNITS = {"energy": "kcal", "protein": "g", "iron": "mg", "calcium": "mg", "vit_c": "mg", "folate": "µg", "fibre": "g", "vit_d": "µg", "b12": "µg"}
FOOD_CATEGORIES = ("cereal_millet", "pulse_legume", "oilseed_nut", "leafy_green", "fruit_veggie", "dairy", "fungi")
# Words that describe how a food is processed, not which food it is.
_PROCESS = r"\b(powder|seeds?|fruit|dehydrated|roasted|rolled|dried|organic|unsweetened|defatted|flour|leaf|sprouted|indian|paste|ripe|white|black|cow|skimmed|whole)\b"
_LOCAL_PROCESS = r"\s*(பவுடர்|பொடி|மாவு|விதை|இலை|பழ|पाउडर|आटा|के बीज|पत्ता|పొడి|పిండి|గింజలు|పౌడర్|പൊടി|പൗഡർ|വിത്തുകൾ)(?=\s|$)"
_EXTRA_NAMES = {
    "Roasted Bengal Gram (Chana Dalia)": ["chana", "chickpea", "bengal gram"], "Sprouted Green Moong Flour": ["moong", "mung", "green gram"],
    "Roasted Peanuts (Groundnut)": ["peanut", "groundnut"], "Dehydrated Moringa Leaf Powder": ["moringa", "drumstick lea", "murungai"],
    "Dehydrated Amaranth Leaf Powder": ["amaranth", "keerai"], "Finger Millet (Ragi)": ["ragi", "finger millet"],
    "Skimmed Milk Powder": ["milk powder", "skimmed milk"], "Whole Milk Powder": ["whole milk"], "Dried Dates Paste / Powder (Khajoor)": ["dates", "khajoor", "khajur"],
    "Soybean Flour (Defatted)": ["soy", "soya", "soybean"], "Oyster Mushroom Powder": ["mushroom"], "Black Raisins (Kishmish)": ["raisin", "kishmish"],
    "Groundnut Oil": ["groundnut oil", "peanut oil"], "Sesame Oil (Gingelly)": ["sesame oil", "gingelly oil", "gingelly"], "Cow Ghee": ["ghee"],
}

LEAD = {
    "foods": {"en": "Here are the measured values per 100 g.", "ta": "100 கிராமுக்கான அளவுகள் இதோ.", "hi": "प्रति 100 ग्राम के मान यहाँ हैं।", "te": "100 గ్రాములకు విలువలు ఇవి.", "ml": "100 ഗ്രാമിലെ അളവുകൾ ഇതാ."},
    "top_foods": {"en": "These foods fit your diet and allergies, highest first.", "ta": "உங்கள் உணவு முறைக்கும் ஒவ்வாமைக்கும் ஏற்ற உணவுகள், அதிகத்திலிருந்து.",
                  "hi": "ये खाद्य पदार्थ आपके आहार और एलर्जी के अनुसार हैं, सबसे अधिक वाले पहले।", "te": "ఇవి మీ ఆహార విధానానికి, అలర్జీలకు సరిపోయే ఆహారాలు; ఎక్కువ ఉన్నవి ముందుగా.",
                  "ml": "നിങ്ങളുടെ ഭക്ഷണരീതിക്കും അലർജിക്കും യോജിച്ച ഭക്ഷണങ്ങൾ, കൂടുതലുള്ളത് ആദ്യം."},
    "results": {"en": "These are your latest confirmed results.", "ta": "இவை உங்கள் சமீபத்திய முடிவுகள்.", "hi": "ये आपके नवीनतम नतीजे हैं।", "te": "ఇవి మీ తాజా ఫలితాలు.", "ml": "ഇവ നിങ്ങളുടെ ഏറ്റവും പുതിയ ഫലങ്ങളാണ്."},
    "needs": {"en": "This is what ICMR recommends each day for you.", "ta": "உங்களுக்கு ICMR பரிந்துரைக்கும் தினசரி அளவு இது.", "hi": "ICMR आपके लिए रोज़ इतनी मात्रा की सिफ़ारिश करता है।", "te": "మీకు ICMR సిఫార్సు చేసే రోజువారీ పరిమాణం ఇది.", "ml": "നിങ്ങൾക്ക് ICMR ശുപാർശ ചെയ്യുന്ന ദൈനംദിന അളവ് ഇതാണ്."},
    "recipe": {"en": "This recipe meets your iron, vitamin C, sugar, salt and budget limits with foods that fit your diet.", "ta": "உங்கள் உணவு முறைக்கு ஏற்ற பொருட்களுடன் இரும்பு, வைட்டமின் C, சர்க்கரை, உப்பு, பட்ஜெட் வரம்புகளை இந்தச் செய்முறை பூர்த்தி செய்கிறது.",
               "hi": "यह रेसिपी आपके आहार के अनुकूल सामग्री से आयरन, विटामिन C, चीनी, नमक और बजट की सीमाएँ पूरी करती है।", "te": "మీ ఆహారానికి సరిపోయే పదార్థాలతో ఐరన్, విటమిన్ C, చక్కెర, ఉప్పు, బడ్జెట్ పరిమితులను ఈ రెసిపీ పాటిస్తుంది.",
               "ml": "നിങ്ങളുടെ ഭക്ഷണരീതിക്ക് യോജിച്ച ചേരുവകളോടെ ഇരുമ്പ്, വിറ്റാമിൻ C, പഞ്ചസാര, ഉപ്പ്, ബജറ്റ് പരിധികൾ ഈ പാചകക്കുറിപ്പ് പാലിക്കുന്നു."},
    "progress": {"en": "Here is your plan so far.", "ta": "இதுவரை உங்கள் திட்டம் இதோ.", "hi": "अब तक आपकी योजना यह रही।", "te": "ఇప్పటివరకు మీ ప్లాన్ ఇది.", "ml": "ഇതുവരെയുള്ള നിങ്ങളുടെ പ്ലാൻ ഇതാ."},
    "no_results": {"en": "You have no blood results in NutriAI yet. Add a report and I can explain it.", "ta": "NutriAI-இல் உங்கள் இரத்தப் பரிசோதனை முடிவுகள் இன்னும் இல்லை. அறிக்கையைச் சேர்த்தால் விளக்குகிறேன்.", "hi": "NutriAI में अभी आपके रक्त जाँच के नतीजे नहीं हैं। रिपोर्ट जोड़ें, फिर उसे समझाया जा सकता है।", "te": "NutriAI లో మీ రక్త పరీక్ష ఫలితాలు ఇంకా లేవు. రిపోర్ట్ జోడిస్తే వివరిస్తాను.", "ml": "NutriAI-യിൽ നിങ്ങളുടെ രക്തപരിശോധനാ ഫലങ്ങൾ ഇതുവരെയില്ല. റിപ്പോർട്ട് ചേർത്താൽ വിശദീകരിക്കാം."},
    "no_recipe": {"en": "You have no recipe yet. Create a plan and I can explain it.", "ta": "உங்களிடம் இன்னும் செய்முறை இல்லை. திட்டத்தை உருவாக்கினால் விளக்குகிறேன்.", "hi": "आपकी अभी कोई रेसिपी नहीं है। योजना बनाएँ, फिर उसे समझाया जा सकता है।", "te": "మీకు ఇంకా రెసిపీ లేదు. ప్లాన్ సృష్టిస్తే వివరిస్తాను.", "ml": "നിങ്ങൾക്ക് ഇതുവരെ പാചകക്കുറിപ്പില്ല. പ്ലാൻ ഉണ്ടാക്കിയാൽ വിശദീകരിക്കാം."},
    "no_progress": {"en": "You are not tracking a recipe yet. Open a recipe and start a plan.", "ta": "நீங்கள் இன்னும் எந்தச் செய்முறையையும் பின்தொடரவில்லை. ஒரு செய்முறையைத் திறந்து திட்டத்தைத் தொடங்குங்கள்.", "hi": "आप अभी किसी रेसिपी को ट्रैक नहीं कर रहे हैं। रेसिपी खोलें और योजना शुरू करें।", "te": "మీరు ఇంకా ఏ రెసిపీని ట్రాక్ చేయడం లేదు. రెసిపీ తెరిచి ప్లాన్ ప్రారంభించండి.", "ml": "നിങ്ങൾ ഇതുവരെ ഒരു പാചകക്കുറിപ്പും ട്രാക്ക് ചെയ്യുന്നില്ല. ഒരെണ്ണം തുറന്ന് പ്ലാൻ തുടങ്ങൂ."},
    "consent_off": {"en": "You turned off personal answers, so I can't look at your results. You can turn them on in Settings.", "ta": "தனிப்பட்ட பதில்களை அணைத்துள்ளீர்கள்; எனவே உங்கள் முடிவுகளைப் பார்க்க முடியாது. அமைப்புகளில் இயக்கலாம்.", "hi": "आपने निजी जवाब बंद किए हैं, इसलिए आपके नतीजे नहीं देखे जा सकते। इन्हें सेटिंग्स में चालू कर सकते हैं।", "te": "మీరు వ్యక్తిగత సమాధానాలను ఆపివేశారు, కాబట్టి మీ ఫలితాలను చూడలేను. సెట్టింగ్స్‌లో ఆన్ చేయవచ్చు.", "ml": "വ്യക്തിഗത മറുപടികൾ നിങ്ങൾ ഓഫാക്കിയതിനാൽ ഫലങ്ങൾ കാണാനാവില്ല. ക്രമീകരണങ്ങളിൽ ഓണാക്കാം."},
}
FOLLOW_UPS = {
    "foods": ["iron_foods", "calcium_foods", "needs"], "top_foods": ["compare", "tea", "needs"], "results": ["iron_foods", "doctor", "recipe"],
    "needs": ["iron_foods", "calcium_foods", "vitd"], "recipe": ["progress", "tea", "results"], "progress": ["recipe", "iron_foods", "results"],
}
DEFAULT_FOLLOW_UPS = ["iron_foods", "needs", "results"]


def _has(pattern: str, text: str) -> bool:
    return re.search(pattern, text) is not None


def food_names(ing: Dict[str, Any]) -> List[str]:
    """Every way a person might write this food, lower case, longest first."""
    names = set(_EXTRA_NAMES.get(ing["name"], []))
    for part in re.split(r"[()/]", ing["name"].lower()):
        core = re.sub(r"\s+", " ", re.sub(_PROCESS, " ", part)).strip()
        if len(core) > 2:
            names.add(core)
    for local in (ing.get("local_names") or {}).values():
        for part in re.split(r"[()/]", local):
            core = re.sub(_LOCAL_PROCESS, "", part.strip()).strip()
            if len(core) > 1:
                names.add(core)
    return sorted(names, key=len, reverse=True)


def _mentions(name: str, text: str) -> bool:
    if name.isascii():
        return re.search(rf"\b{re.escape(name)}", text) is not None
    # Indian languages add case endings, often changing the last sign, so longer names match on their stem.
    stem = name[:-1] if len(name) >= 5 else name
    return re.search(rf"(?:^|[\s\"'(,]){re.escape(stem)}", text) is not None


def find_foods(text: str, ingredients: Iterable[Dict[str, Any]], limit: int = 4) -> List[Dict[str, Any]]:
    hits = []
    for ing in ingredients:
        name = next((n for n in food_names(ing) if _mentions(n, text)), None)
        if name:
            hits.append((name, ing))
    # "sesame oil" should not also return sesame seeds: drop a match contained in a longer one, unless named by itself too.
    out = [(n, i) for n, i in hits if not any(n != m and n in m and not _mentions(n, text.replace(m, " ")) for m, _ in hits)]
    out.sort(key=lambda h: text.find(h[0][:3]))
    return [i for _, i in out[:limit]]


def _food_view(ing: Dict[str, Any], keys: Iterable[str]) -> Dict[str, Any]:
    n = ing.get("nutrients") or {}
    return {"name": ing["name"], "local_names": ing.get("local_names") or {}, "category": ing["category"], "source_ref": ing.get("source_ref"),
            "values": {k: round(float(n[k]), 1) for k in keys if n.get(k) is not None}}


def plan(message: str, ingredients: List[Dict[str, Any]], me: Dict[str, Any], personal: bool) -> Dict[str, Any]:
    """`me`: diet_type, allergens, life_stage, pregnancy_status and the optional ready-made results / recipe / progress cards."""
    text = " ".join(message.lower().split())
    cards: List[Dict[str, Any]] = []
    actions: List[Dict[str, Any]] = []
    lead: Optional[str] = None

    asked = [k for k, pattern in NUTRIENT_WORDS.items() if _has(pattern, text)]
    wants_personal = {k: _has(p, text) for k, p in (("results", RESULT_WORDS), ("recipe", RECIPE_WORDS), ("progress", PROGRESS_WORDS))}
    foods = [] if any(wants_personal.values()) else find_foods(text, ingredients)

    for kind, action in (("results", "upload_report"), ("recipe", "create_plan"), ("progress", "my_recipes")):
        if not wants_personal[kind] or cards:
            continue
        if not personal:
            lead = lead or "consent_off"
            actions = [{"id": "settings"}]
        elif me.get(kind):
            cards.append(me[kind])
        elif not lead:
            lead = f"no_{kind}"
            actions = [{"id": action}]
    if not cards and not lead:
        if foods:
            cards.append({"type": "foods", "per_g": 100, "items": [_food_view(i, CARD_NUTRIENTS) for i in foods], "units": UNITS})
        elif _has(NEED_WORDS, text) and (asked or _has(VITD_WORDS, text) or _has(r"\brda\b|nutrient", text)) and me.get("life_stage"):
            rda = ref.rda_for(me["life_stage"], me.get("pregnancy_status") or "")
            keys = asked + (["vit_d"] if _has(VITD_WORDS, text) else [])
            keys = [k for k in keys if k in rda] or ["iron", "calcium", "protein", "vit_c", "folate", "vit_d"]
            cards.append({"type": "needs", "source": ref.RDA_SOURCE,
                          "rows": [{"key": k, "value": rda[k], "unit": UNITS[k]} for k in keys]})
        elif asked and _has(FOOD_WORDS, text):
            allowed, _ = filter_candidate_ingredients(ingredients, me.get("diet_type") or "vegetarian", me.get("allergens") or [],
                                                      {"allowed_ingredient_categories": list(FOOD_CATEGORIES)})
            key = asked[0]
            ranked = sorted((i for i in allowed if (i["nutrients"].get(key) or 0) > 0), key=lambda i: -i["nutrients"][key])[:6]
            cards.append({"type": "top_foods", "per_g": 100, "nutrient": key, "unit": UNITS[key], "items": [_food_view(i, (key,)) for i in ranked]})

    kinds = [c["type"] for c in cards]
    if "results" in kinds and not me.get("recipe"):
        actions.append({"id": "create_plan"})
    if "recipe" in kinds:
        actions.append({"id": "open_recipe", "recipe_id": cards[0]["id"]})
    if "progress" in kinds and not cards[0]["today_logged"]:
        actions.append({"id": "log_today"})
    if _has(VITD_WORDS, text):
        actions.append({"id": "vitamin_d"})
    if _has(UPLOAD_WORDS, text) and not any(a["id"] == "upload_report" for a in actions):
        actions.append({"id": "upload_report"})
    return {"cards": cards, "actions": actions[:3], "lead": lead or (kinds[0] if kinds else None),
            "follow_ups": FOLLOW_UPS.get(kinds[0] if kinds else "", DEFAULT_FOLLOW_UPS)}
