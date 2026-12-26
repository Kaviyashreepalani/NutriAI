"""Seed data for educational content and multilingual medical glossary."""

EDUCATION_MODULES_SEED = [
    {
        "slug": "understanding-anaemia",
        "category": "clinical_basics",
        "title": {
            "en": "Understanding Anaemia: Beyond Just Iron",
            "ta": "இரத்த சோகையைப் புரிந்துகொள்வது: இரும்புச்சத்தை மட்டும் கடந்து",
            "hi": "एनीमिया को समझना: केवल आयरन से आगे",
            "te": "రక్తహీనతను అర్థం చేసుకోవడం: కేవలం ఐరన్ మాత్రమే కాదు",
            "ml": "വിളർച്ചയെക്കുറിച്ച് മനസ്സിലാക്കാം: കേവലം ഇരുമ്പിനപ്പുറം",
        },
        "body": {
            "en": (
                "Anaemia is a condition where the number of red blood cells or the haemoglobin concentration "
                "within them is lower than normal. Haemoglobin is needed to carry oxygen to tissues throughout the body.\n\n"
                "While iron deficiency is the most common cause, anaemia can also arise from folate deficiency, "
                "vitamin B12 deficiency, chronic inflammation, or inherited haemoglobin variants (such as thalassaemia trait). "
                "That is why a comprehensive lab panel (including Ferritin and MCV) is critical before self-prescribing supplements."
            ),
            "ta": (
                "இரத்த சோகை என்பது உடலில் இரத்த சிவப்பணுக்கள் அல்லது ஹீமோகுளோபின் அளவு இயல்பை விட குறைவாக இருக்கும் ஒரு நிலையாகும். "
                "ஹீமோகுளோபின் உடலின் அனைத்து பாகங்களுக்கும் ஆக்ஸிஜனை கொண்டு செல்ல அவசியமானது.\n\n"
                "இரும்புச்சத்து குறைபாடே இதற்கு பொதுவான காரணமாக இருந்தாலும், ஃபோலேட், வைட்டமின் B12 குறைபாடு அல்லது தாலசீமியா போன்ற பரம்பரை "
                "காரணங்களாலும் இது ஏற்படலாம். எனவே முழுமையான ஆய்வக பரிசோதனை மிகவும் அவசியமானது."
            ),
            "hi": (
                "एनीमिया एक ऐसी स्थिति है जिसमें लाल रक्त कोशिकाओं या हीमोग्लोबिन का स्तर सामान्य से कम हो जाता है। "
                "हीमोग्लोबिन शरीर के सभी अंगों तक ऑक्सीजन पहुंचाने का काम करता है।\n\n"
                "यद्यपि आयरन की कमी इसका सबसे सामान्य कारण है, लेकिन यह फोलेट, विटामिन बी12 की कमी या थैलेसीमिया जैसे कारणों से भी हो सकता है।"
            ),
            "te": (
                "రక్తహీనత అనేది శరీరంలో ఎర్ర రక్త కణాలు లేదా హిమోగ్లోబిన్ పరిమాణం తక్కువగా ఉండే పరిస్థితి. "
                "శరీర భాగాలకు ఆక్సిజన్ చేరవేయడానికి హిమోగ్లోబిన్ అవసరం. సరైన ఆహారం మరియు వైద్య పరీక్షలు అవసరం."
            ),
            "ml": (
                "ശരീരത്തിലെ ചുവന്ന രക്താണുക്കളുടെയോ ഹീമോഗ്ലോബിന്റെയോ അളവ് സാധാരണ നിലയേക്കാൾ കുറയുന്ന അവസ്ഥയാണ് വിളർച്ച. "
                "ഇരുമ്പിന്റെ കുറവ് മാത്രമല്ല, ഫോളേറ്റ്, വിറ്റാമിൻ ബി12 എന്നിവയുടെ കുറവും ഇതിന് കാരണമാകാം."
            ),
        },
        "status": "published",
        "translation_review_status": {
            "en": "expert_reviewed",
            "ta": "machine_draft",
            "hi": "machine_draft",
            "te": "machine_draft",
            "ml": "machine_draft",
        },
        "references_list": [
            "WHO. Nutritional anaemias: tools for effective prevention and control. Geneva: World Health Organization; 2017.",
            "ICMR-NIN. Dietary Guidelines for Indians. Hyderabad: National Institute of Nutrition; 2024.",
        ],
    },
    {
        "slug": "bioavailability-and-pairing",
        "category": "dietary_science",
        "title": {
            "en": "The Science of Iron Bioavailability: Enhancers vs Inhibitors",
            "ta": "இரும்பு உறிஞ்சுதல் அறிவியல்: அதிகரிக்கும் மற்றும் தடுக்கும் காரணிகள்",
            "hi": "आयरन अवशोषण का विज्ञान: बढ़ाने वाले और रोकने वाले कारक",
            "te": "ఐరన్ శోషణ విజ్ఞానం: పెంచే మరియు తగ్గించే అంశాలు",
            "ml": "ഇരുമ്പ് ആഗിരണ ശാസ്ത്രം: സഹായിക്കുന്ന ഘടകങ്ങളും തടസ്സങ്ങളും",
        },
        "body": {
            "en": (
                "Plant-based food contains non-heme iron, which requires an acidic reducing environment for optimal absorption. "
                "Pairing iron-rich millets and pulses with natural ascorbic acid (Vitamin C from amla, guava, or lemon) can double "
                "or triple iron bioavailability.\n\n"
                "Conversely, drinking tea or coffee immediately with meals introduces tannins and polyphenols that bind iron and "
                "drastically reduce absorption. Waiting at least 45 minutes between tea and meals supports maximum mineral uptake."
            ),
            "ta": (
                "தாவர உணவுகளில் உள்ள இரும்புச்சத்தை உடல் எளிதாக உறிஞ்சுவதற்கு வைட்டமின் சி அவசியமானது. நெல்லிக்காய், கொய்யாப்பழம் அல்லது எலுமிச்சையை "
                "தினையோடு சேர்த்து உட்கொள்வது இரும்பு உறிஞ்சுதலை 2 முதல் 3 மடங்கு அதிகரிக்கிறது. உணவுடன் தேநீர் அல்லது காபி குடிப்பதை தவிர்க்க வேண்டும்."
            ),
            "hi": (
                "पौधों से मिलने वाले नॉन-हीम आयरन के बेहतर अवशोषण के लिए विटामिन सी बहुत जरूरी है। "
                "भोजन के तुरंत बाद चाय या कॉफी पीने से बचें, क्योंकि इनमें मौजूद टैनिन आयरन के अवशोषण को बाधित करते हैं।"
            ),
            "te": (
                "మొక్కల ఆధారిత ఐరన్ శోషణను విటమిన్ సి గణనీయంగా పెంచుతుంది. ఉసిరి లేదా నిమ్మరసంతో కూడిన ఆహారం మంచిది. భోజన సమయంలో టీ, కాఫీలను నివారించండి."
            ),
            "ml": (
                "സസ്യഭക്ഷണങ്ങളിലെ ഇരുമ്പ് ശരീരം നന്നായി ആഗിരണം ചെയ്യാൻ വിറ്റാമിൻ സി അത്യാവശ്യമാണ്. ഭക്ഷണത്തോടൊപ്പം ചായയോ കാപ്പിയോ കുടിക്കുന്നത് ഒഴിവാക്കുക."
            ),
        },
        "status": "published",
        "translation_review_status": {
            "en": "expert_reviewed",
            "ta": "machine_draft",
            "hi": "machine_draft",
            "te": "machine_draft",
            "ml": "machine_draft",
        },
        "references_list": [
            "Hallberg L, Brune M, Rossander L. The role of vitamin C in iron absorption. Int J Vitam Nutr Res Suppl. 1989;30:103-8.",
        ],
    },
]


# ---------------------------------------------------------------------------------------------
# Additional modules (Dec 2026). Also used as the grounded knowledge base for the NutriAI assistant.
# Non-English text is a careful draft translation and must be reviewed by native speakers.
# ---------------------------------------------------------------------------------------------
EDUCATION_MODULES_SEED += [
    {
        "slug": "iron-rich-indian-foods",
        "category": "dietary_science",
        "keywords": ["food", "foods", "eat", "iron rich", "diet", "vegetarian", "ragi", "bajra", "garden cress", "halim", "moringa", "jaggery", "sesame", "dates", "greens"],
        "title": {
            "en": "Iron-rich Indian foods for vegetarians",
            "ta": "சைவ உணவில் இரும்புச்சத்து நிறைந்த இந்திய உணவுகள்",
            "hi": "शाकाहारियों के लिए आयरन से भरपूर भारतीय खाद्य पदार्थ",
            "te": "శాకాహారుల కోసం ఐరన్ అధికంగా ఉన్న భారతీయ ఆహారాలు",
            "ml": "സസ്യാഹാരികൾക്കായി ഇരുമ്പ് സമ്പുഷ്ടമായ ഇന്ത്യൻ ഭക്ഷണങ്ങൾ",
        },
        "body": {
            "en": ("Good everyday sources of iron in Indian vegetarian diets include garden cress seeds (halim), pearl millet (bajra), "
                   "finger millet (ragi), roasted Bengal gram, horse gram, sesame seeds, and dried leafy greens such as moringa and amaranth.\n\n"
                   "Plant iron is absorbed less easily than iron from meat, so pair these foods with a vitamin C source such as amla, guava, "
                   "orange or lemon in the same meal. Sprouting, fermenting and roasting grains and pulses also reduce phytate, which otherwise blocks iron."),
            "ta": ("ஆளி விதை (ஹலீம்), கம்பு, கேழ்வரகு, வறுத்த கடலை, கொள்ளு, எள், முருங்கை கீரை மற்றும் அரைக்கீரை போன்றவை சைவ உணவில் இரும்புச்சத்தின் நல்ல ஆதாரங்கள்.\n\n"
                   "தாவர இரும்புச்சத்து எளிதில் உறிஞ்சப்படாது; எனவே அதே உணவில் நெல்லிக்காய், கொய்யா, ஆரஞ்சு அல்லது எலுமிச்சை போன்ற வைட்டமின் C ஆதாரத்தைச் சேர்க்கவும். "
                   "தானியங்களை முளைகட்டுதல், புளிக்கவைத்தல், வறுத்தல் ஆகியவை இரும்பைத் தடுக்கும் பைட்டேட்டைக் குறைக்கின்றன."),
            "hi": ("शाकाहारी भारतीय आहार में आयरन के अच्छे स्रोत हैं: हलीम (गार्डन क्रेस) के बीज, बाजरा, रागी, भुना चना, कुल्थी, तिल, और सहजन (मोरिंगा) व चौलाई जैसी सूखी हरी पत्तियाँ।\n\n"
                   "पौधों का आयरन आसानी से अवशोषित नहीं होता, इसलिए इन्हें उसी भोजन में आंवला, अमरूद, संतरा या नींबू जैसे विटामिन C स्रोत के साथ लें। "
                   "अनाज और दालों को अंकुरित करने, खमीर उठाने और भूनने से फाइटेट घटता है, जो आयरन को रोकता है।"),
            "te": ("అలివి (గార్డెన్ క్రెస్) గింజలు, సజ్జలు, రాగులు, వేయించిన శనగపప్పు, ఉలవలు, నువ్వులు, మునగ మరియు తోటకూర వంటి ఎండిన ఆకుకూరలు శాకాహారంలో ఐరన్‌కు మంచి వనరులు.\n\n"
                   "మొక్కల ఐరన్ సులభంగా గ్రహించబడదు, కాబట్టి అదే భోజనంలో ఉసిరి, జామ, నారింజ లేదా నిమ్మ వంటి విటమిన్ C వనరును జోడించండి. "
                   "ధాన్యాలు, పప్పులను మొలకెత్తించడం, పులియబెట్టడం, వేయించడం వల్ల ఐరన్‌ను అడ్డుకునే ఫైటేట్ తగ్గుతుంది."),
            "ml": ("ആശാളി (ഗാർഡൻ ക്രെസ്) വിത്ത്, കമ്പം, റാഗി, വറുത്ത കടല, മുതിര, എള്ള്, മുരിങ്ങ, ചീര തുടങ്ങിയ ഉണക്കിയ ഇലക്കറികൾ സസ്യാഹാരത്തിലെ ഇരുമ്പിന്റെ നല്ല സ്രോതസ്സുകളാണ്.\n\n"
                   "സസ്യങ്ങളിലെ ഇരുമ്പ് എളുപ്പം ആഗിരണം ചെയ്യപ്പെടില്ല; അതിനാൽ അതേ ഭക്ഷണത്തിൽ നെല്ലിക്ക, പേരക്ക, ഓറഞ്ച് അല്ലെങ്കിൽ നാരങ്ങ പോലുള്ള വിറ്റാമിൻ C സ്രോതസ്സ് ചേർക്കുക. "
                   "ധാന്യങ്ങളും പയറുകളും മുളപ്പിക്കുന്നതും പുളിപ്പിക്കുന്നതും വറുക്കുന്നതും ഇരുമ്പിനെ തടയുന്ന ഫൈറ്റേറ്റ് കുറയ്ക്കുന്നു."),
        },
        "status": "published",
        "translation_review_status": {"en": "draft", "ta": "machine_draft", "hi": "machine_draft", "te": "machine_draft", "ml": "machine_draft"},
        "references_list": [
            "Longvah T, et al. Indian Food Composition Tables (IFCT) 2017. ICMR-National Institute of Nutrition, Hyderabad.",
            "Hurrell R, Egli I. Iron bioavailability and dietary reference values. Am J Clin Nutr. 2010;91(5):1461S-1467S.",
        ],
    },
    {
        "slug": "tea-coffee-and-iron",
        "category": "dietary_science",
        "keywords": ["tea", "chai", "coffee", "milk", "calcium", "polyphenol", "tannin", "inhibit", "block", "absorption"],
        "title": {
            "en": "Tea, coffee and iron absorption",
            "ta": "டீ, காபி மற்றும் இரும்புச்சத்து உறிஞ்சுதல்",
            "hi": "चाय, कॉफ़ी और आयरन का अवशोषण",
            "te": "టీ, కాఫీ మరియు ఐరన్ శోషణ",
            "ml": "ചായ, കാപ്പി, ഇരുമ്പ് ആഗിരണം",
        },
        "body": {
            "en": ("Tea and coffee contain polyphenols (tannins) that bind plant iron in the gut and can greatly reduce how much is absorbed. "
                   "You do not need to stop drinking tea: simply keep a gap of about an hour between tea or coffee and your iron-rich meal or snack.\n\n"
                   "Large amounts of calcium (for example a big glass of milk) taken at the same time can also lower iron absorption a little."),
            "ta": ("டீ மற்றும் காபியில் உள்ள பாலிஃபீனால்கள் (டானின்கள்) குடலில் தாவர இரும்புச்சத்தைப் பிணைத்து, உறிஞ்சப்படும் அளவை மிகவும் குறைக்கும். "
                   "டீ குடிப்பதை நிறுத்த வேண்டியதில்லை; இரும்புச்சத்து நிறைந்த உணவுக்கும் டீ/காபிக்கும் இடையே சுமார் ஒரு மணி நேர இடைவெளி விடுங்கள்.\n\n"
                   "அதே நேரத்தில் அதிக கால்சியம் (உதாரணமாக பெரிய டம்ளர் பால்) எடுத்தாலும் இரும்பு உறிஞ்சுதல் சற்றுக் குறையும்."),
            "hi": ("चाय और कॉफ़ी में मौजूद पॉलीफेनॉल (टैनिन) आंत में पौधों के आयरन से जुड़कर उसके अवशोषण को काफ़ी कम कर सकते हैं। "
                   "चाय छोड़ने की ज़रूरत नहीं है: बस आयरन वाले भोजन या नाश्ते और चाय/कॉफ़ी के बीच लगभग एक घंटे का अंतर रखें।\n\n"
                   "उसी समय ज़्यादा कैल्शियम (जैसे दूध का बड़ा गिलास) लेने से भी आयरन का अवशोषण थोड़ा घट सकता है।"),
            "te": ("టీ, కాఫీలోని పాలిఫినాల్స్ (టానిన్లు) పేగులో మొక్కల ఐరన్‌తో కలిసి, శరీరం గ్రహించే పరిమాణాన్ని బాగా తగ్గిస్తాయి. "
                   "టీ మానేయాల్సిన అవసరం లేదు: ఐరన్ ఉన్న భోజనం/స్నాక్‌కు మరియు టీ/కాఫీకి మధ్య సుమారు గంట విరామం ఉంచండి.\n\n"
                   "అదే సమయంలో ఎక్కువ కాల్షియం (ఉదా. పెద్ద గ్లాసు పాలు) తీసుకుంటే కూడా ఐరన్ శోషణ కొంత తగ్గుతుంది."),
            "ml": ("ചായയിലും കാപ്പിയിലുമുള്ള പോളിഫിനോളുകൾ (ടാനിനുകൾ) കുടലിൽ സസ്യ ഇരുമ്പുമായി ചേർന്ന് ആഗിരണം വളരെ കുറയ്ക്കും. "
                   "ചായ നിർത്തേണ്ടതില്ല: ഇരുമ്പ് സമ്പുഷ്ടമായ ഭക്ഷണത്തിനും ചായ/കാപ്പിക്കും ഇടയിൽ ഏകദേശം ഒരു മണിക്കൂർ ഇടവേള വയ്ക്കുക.\n\n"
                   "അതേ സമയം കൂടുതൽ കാൽസ്യം (ഉദാ. വലിയ ഗ്ലാസ് പാൽ) കഴിച്ചാലും ഇരുമ്പ് ആഗിരണം അല്പം കുറയും."),
        },
        "status": "published",
        "translation_review_status": {"en": "draft", "ta": "machine_draft", "hi": "machine_draft", "te": "machine_draft", "ml": "machine_draft"},
        "references_list": ["Hurrell RF, Reddy M, Cook JD. Inhibition of non-haem iron absorption in man by polyphenolic-containing beverages. Br J Nutr. 1999;81(4):289-95."],
    },
    {
        "slug": "when-to-see-a-doctor",
        "category": "clinical_basics",
        "keywords": ["doctor", "symptom", "symptoms", "tired", "breathless", "dizzy", "faint", "pale", "heavy periods", "bleeding", "severe", "hospital", "tablet", "ifa"],
        "title": {
            "en": "When should I see a doctor about anaemia?",
            "ta": "இரத்த சோகைக்கு எப்போது மருத்துவரைப் பார்க்க வேண்டும்?",
            "hi": "एनीमिया के लिए डॉक्टर से कब मिलें?",
            "te": "రక్తహీనత కోసం డాక్టర్‌ను ఎప్పుడు కలవాలి?",
            "ml": "വിളർച്ചയ്ക്ക് എപ്പോൾ ഡോക്ടറെ കാണണം?",
        },
        "body": {
            "en": ("See a doctor soon if you feel very tired, breathless on light work, dizzy or faint, have a fast heartbeat, very pale skin or nails, "
                   "or heavy or long periods. Seek urgent care for chest pain, fainting, or severe breathlessness.\n\n"
                   "Moderate or severe anaemia needs treatment prescribed by a doctor, usually iron-folic acid tablets given free through the "
                   "Anaemia Mukt Bharat programme. Food products like NutriAI's can support your diet but do not replace that treatment."),
            "ta": ("மிகுந்த சோர்வு, சிறிய வேலையிலும் மூச்சுத் திணறல், தலைச்சுற்றல் அல்லது மயக்கம், வேகமான இதயத்துடிப்பு, வெளுத்த தோல்/நகங்கள், அதிக அல்லது நீண்ட மாதவிடாய் இருந்தால் விரைவில் மருத்துவரைப் பாருங்கள். "
                   "நெஞ்சுவலி, மயக்கம் அல்லது கடுமையான மூச்சுத் திணறல் இருந்தால் உடனடியாக அவசர சிகிச்சை பெறுங்கள்.\n\n"
                   "மிதமான அல்லது கடுமையான இரத்த சோகைக்கு மருத்துவர் பரிந்துரைக்கும் சிகிச்சை தேவை; பொதுவாக அனீமியா முக்த் பாரத் திட்டத்தின் மூலம் இலவசமாக வழங்கப்படும் இரும்பு-ஃபோலிக் அமில மாத்திரைகள். "
                   "NutriAI போன்ற உணவுப் பொருட்கள் உணவை ஆதரிக்கலாம்; ஆனால் அந்த சிகிச்சைக்கு மாற்றாகாது."),
            "hi": ("अगर बहुत थकान हो, हल्के काम में भी साँस फूले, चक्कर या बेहोशी आए, धड़कन तेज़ हो, त्वचा या नाखून बहुत पीले हों, या माहवारी भारी या लंबी हो, तो जल्द डॉक्टर से मिलें। "
                   "सीने में दर्द, बेहोशी या साँस की गंभीर तकलीफ़ में तुरंत आपातकालीन इलाज लें।\n\n"
                   "मध्यम या गंभीर एनीमिया के लिए डॉक्टर द्वारा बताया गया इलाज ज़रूरी है, आमतौर पर एनीमिया मुक्त भारत कार्यक्रम में मुफ़्त मिलने वाली आयरन-फोलिक एसिड गोलियाँ। "
                   "NutriAI जैसे खाद्य उत्पाद आहार में मदद कर सकते हैं, पर उस इलाज की जगह नहीं ले सकते।"),
            "te": ("చాలా అలసట, చిన్న పనికే ఆయాసం, తలతిరగడం లేదా స్పృహ తప్పడం, వేగమైన గుండె చప్పుడు, పాలిపోయిన చర్మం/గోళ్లు, ఎక్కువ లేదా దీర్ఘమైన రుతుస్రావం ఉంటే త్వరగా డాక్టర్‌ను కలవండి. "
                   "ఛాతి నొప్పి, స్పృహ తప్పడం లేదా తీవ్రమైన ఆయాసం ఉంటే వెంటనే అత్యవసర చికిత్స పొందండి.\n\n"
                   "మధ్యస్థ లేదా తీవ్రమైన రక్తహీనతకు డాక్టర్ సూచించిన చికిత్స అవసరం; సాధారణంగా అనీమియా ముక్త్ భారత్ కార్యక్రమం ద్వారా ఉచితంగా ఇచ్చే ఐరన్-ఫోలిక్ యాసిడ్ మాత్రలు. "
                   "NutriAI వంటి ఆహార ఉత్పత్తులు ఆహారానికి తోడ్పడవచ్చు, కానీ ఆ చికిత్సకు ప్రత్యామ్నాయం కావు."),
            "ml": ("വളരെ ക്ഷീണം, ചെറിയ ജോലിയിലും ശ്വാസംമുട്ടൽ, തലകറക്കം അല്ലെങ്കിൽ ബോധക്ഷയം, വേഗത്തിലുള്ള ഹൃദയമിടിപ്പ്, വിളറിയ ചർമ്മം/നഖങ്ങൾ, കൂടുതലോ ദീർഘമോ ആയ ആർത്തവം എന്നിവ ഉണ്ടെങ്കിൽ ഉടൻ ഡോക്ടറെ കാണുക. "
                   "നെഞ്ചുവേദന, ബോധക്ഷയം അല്ലെങ്കിൽ കടുത്ത ശ്വാസംമുട്ടൽ ഉണ്ടെങ്കിൽ അടിയന്തര ചികിത്സ തേടുക.\n\n"
                   "മിതമായതോ കടുത്തതോ ആയ വിളർച്ചയ്ക്ക് ഡോക്ടർ നിർദ്ദേശിക്കുന്ന ചികിത്സ ആവശ്യമാണ്; സാധാരണയായി അനീമിയ മുക്ത് ഭാരത് പദ്ധതിയിലൂടെ സൗജന്യമായി ലഭിക്കുന്ന അയൺ-ഫോളിക് ആസിഡ് ഗുളികകൾ. "
                   "NutriAI പോലുള്ള ഭക്ഷ്യ ഉൽപ്പന്നങ്ങൾ ഭക്ഷണത്തെ പിന്തുണയ്ക്കും, പക്ഷേ ആ ചികിത്സയ്ക്ക് പകരമാവില്ല."),
        },
        "status": "published",
        "translation_review_status": {"en": "draft", "ta": "machine_draft", "hi": "machine_draft", "te": "machine_draft", "ml": "machine_draft"},
        "references_list": ["Ministry of Health and Family Welfare. Anaemia Mukt Bharat: Intensified National Iron Plus Initiative, Operational Guidelines. 2018."],
    },
    {
        "slug": "b12-folate-and-anaemia",
        "category": "clinical_basics",
        "keywords": ["b12", "vitamin b12", "folate", "folic", "vegan", "vegetarian", "milk", "curd", "macrocytic", "large cells", "pregnancy"],
        "title": {
            "en": "Vitamin B12, folate and anaemia",
            "ta": "வைட்டமின் B12, ஃபோலேட் மற்றும் இரத்த சோகை",
            "hi": "विटामिन B12, फोलेट और एनीमिया",
            "te": "విటమిన్ B12, ఫోలేట్ మరియు రక్తహీనత",
            "ml": "വിറ്റാമിൻ B12, ഫോളേറ്റ്, വിളർച്ച",
        },
        "body": {
            "en": ("Not all anaemia is caused by low iron. Low vitamin B12 or folate can also cause it, often with larger-than-normal red cells (high MCV). "
                   "Folate is found in pulses, green leafy vegetables and sprouted moong. Vitamin B12 is found almost only in animal foods; for vegetarians, "
                   "milk, curd and paneer are the main sources, and vegans usually need fortified foods or a supplement advised by a doctor.\n\n"
                   "Folate is especially important before and during early pregnancy."),
            "ta": ("எல்லா இரத்த சோகையும் இரும்புச்சத்து குறைவால் ஏற்படுவதில்லை. வைட்டமின் B12 அல்லது ஃபோலேட் குறைவாலும் ஏற்படலாம்; அப்போது சிவப்பணுக்கள் இயல்பை விட பெரிதாக இருக்கும் (அதிக MCV). "
                   "ஃபோலேட் பருப்பு வகைகள், பச்சைக் கீரைகள், முளைகட்டிய பாசிப்பயறு ஆகியவற்றில் உள்ளது. வைட்டமின் B12 பெரும்பாலும் விலங்கு உணவுகளில் மட்டுமே உள்ளது; சைவர்களுக்கு பால், தயிர், பனீர் முக்கிய ஆதாரங்கள்; "
                   "வீகன் உணவு உண்பவர்களுக்கு பொதுவாக செறிவூட்டப்பட்ட உணவுகள் அல்லது மருத்துவர் ஆலோசனைப்படி சப்ளிமென்ட் தேவைப்படும்.\n\n"
                   "கர்ப்பத்திற்கு முன்பும் ஆரம்ப கர்ப்பகாலத்திலும் ஃபோலேட் மிகவும் முக்கியம்."),
            "hi": ("हर एनीमिया आयरन की कमी से नहीं होता। विटामिन B12 या फोलेट की कमी से भी यह हो सकता है, अक्सर सामान्य से बड़ी लाल कोशिकाओं (ज़्यादा MCV) के साथ। "
                   "फोलेट दालों, हरी पत्तेदार सब्ज़ियों और अंकुरित मूंग में मिलता है। विटामिन B12 लगभग केवल पशु-आधारित खाद्य पदार्थों में होता है; शाकाहारियों के लिए दूध, दही और पनीर मुख्य स्रोत हैं, "
                   "और वीगन लोगों को आमतौर पर फोर्टिफाइड खाद्य पदार्थ या डॉक्टर की सलाह से सप्लीमेंट चाहिए।\n\n"
                   "गर्भावस्था से पहले और शुरुआती गर्भावस्था में फोलेट विशेष रूप से ज़रूरी है।"),
            "te": ("అన్ని రక్తహీనతలూ ఐరన్ లోపం వల్లే రావు. విటమిన్ B12 లేదా ఫోలేట్ లోపం వల్ల కూడా రావచ్చు; అప్పుడు ఎర్ర కణాలు సాధారణం కంటే పెద్దవిగా ఉంటాయి (ఎక్కువ MCV). "
                   "ఫోలేట్ పప్పుధాన్యాలు, ఆకుకూరలు, మొలకెత్తిన పెసలలో ఉంటుంది. విటమిన్ B12 దాదాపు జంతు ఆహారాల్లోనే ఉంటుంది; శాకాహారులకు పాలు, పెరుగు, పనీర్ ప్రధాన వనరులు, "
                   "వీగన్‌లకు సాధారణంగా ఫోర్టిఫైడ్ ఆహారాలు లేదా డాక్టర్ సూచించిన సప్లిమెంట్ అవసరం.\n\n"
                   "గర్భధారణకు ముందు మరియు గర్భం ప్రారంభ దశలో ఫోలేట్ చాలా ముఖ్యం."),
            "ml": ("എല്ലാ വിളർച്ചയും ഇരുമ്പിന്റെ കുറവ് കൊണ്ടല്ല. വിറ്റാമിൻ B12 അല്ലെങ്കിൽ ഫോളേറ്റിന്റെ കുറവും കാരണമാകാം; അപ്പോൾ ചുവന്ന രക്താണുക്കൾ സാധാരണയേക്കാൾ വലുതായിരിക്കും (ഉയർന്ന MCV). "
                   "പയറുവർഗങ്ങൾ, ഇലക്കറികൾ, മുളപ്പിച്ച ചെറുപയർ എന്നിവയിൽ ഫോളേറ്റ് ഉണ്ട്. വിറ്റാമിൻ B12 ഏതാണ്ട് മൃഗജന്യ ഭക്ഷണങ്ങളിൽ മാത്രമാണ്; സസ്യാഹാരികൾക്ക് പാൽ, തൈര്, പനീർ എന്നിവയാണ് പ്രധാന സ്രോതസ്സുകൾ, "
                   "വീഗൻ ആയവർക്ക് സാധാരണയായി ഫോർട്ടിഫൈഡ് ഭക്ഷണങ്ങളോ ഡോക്ടർ നിർദ്ദേശിക്കുന്ന സപ്ലിമെന്റോ വേണ്ടിവരും.\n\n"
                   "ഗർഭധാരണത്തിന് മുമ്പും ഗർഭത്തിന്റെ തുടക്കത്തിലും ഫോളേറ്റ് വളരെ പ്രധാനമാണ്."),
        },
        "status": "published",
        "translation_review_status": {"en": "draft", "ta": "machine_draft", "hi": "machine_draft", "te": "machine_draft", "ml": "machine_draft"},
        "references_list": ["World Health Organization. Serum and red blood cell folate concentrations for assessing folate status in populations. 2015."],
    },
    {
        "slug": "vitamin-d-basics",
        "category": "clinical_basics",
        "keywords": ["vitamin d", "vit d", "sunlight", "sun", "bone", "calcium", "d3", "cholecalciferol", "rickets", "25-oh"],
        "title": {"en": "Vitamin D: sunlight, food and tablets", "ta": "வைட்டமின் D: சூரிய ஒளி, உணவு, மாத்திரைகள்",
                  "hi": "विटामिन D: धूप, भोजन और गोलियाँ", "te": "విటమిన్ D: సూర్యరశ్మి, ఆహారం, మాత్రలు",
                  "ml": "വിറ്റാമിൻ D: സൂര്യപ്രകാശം, ഭക്ഷണം, ഗുളികകൾ"},
        "body": {
            "en": ("Vitamin D helps the body absorb calcium and keeps bones and muscles strong. The skin makes it in sunlight; few everyday "
                   "Indian foods contain much of it. ICMR-NIN 2020 recommends 600 IU (15 micrograms) a day from the age of 1 year.\n\n"
                   "A blood test called 25-hydroxy vitamin D shows your level. Below 12 ng/mL is deficient and 20 ng/mL or more is adequate.\n\n"
                   "Fortified food helps maintain daily intake. Deficiency is treated with medicine prescribed by a doctor. High-dose sachets "
                   "and capsules are medicines, never food ingredients, and too much vitamin D can raise blood calcium. People with kidney "
                   "disease, kidney stones or high calcium should ask a doctor first."),
            "ta": ("வைட்டமின் D உடல் கால்சியத்தை உறிஞ்ச உதவி, எலும்புகளையும் தசைகளையும் வலுவாக வைக்கிறது. சூரிய ஒளியில் தோல் இதை உருவாக்குகிறது; "
                   "அன்றாட இந்திய உணவுகளில் இது குறைவு. 1 வயது முதல் தினமும் 600 IU (15 மைக்ரோகிராம்) என ICMR-NIN 2020 பரிந்துரைக்கிறது.\n\n"
                   "25-ஹைட்ராக்ஸி வைட்டமின் D இரத்தப் பரிசோதனை உங்கள் அளவைக் காட்டும். 12 ng/mL-க்குக் கீழ் குறைபாடு; 20 ng/mL அல்லது மேல் போதுமானது.\n\n"
                   "செறிவூட்டிய உணவு தினசரி அளவைப் பராமரிக்க உதவும். குறைபாட்டிற்கு மருத்துவர் பரிந்துரைக்கும் மருந்து தேவை. சிறுநீரக நோய், சிறுநீரகக் கல் "
                   "அல்லது அதிக கால்சியம் உள்ளவர்கள் முதலில் மருத்துவரைக் கேட்க வேண்டும்."),
            "hi": ("विटामिन D शरीर को कैल्शियम सोखने में मदद करता है और हड्डियों व मांसपेशियों को मज़बूत रखता है। त्वचा इसे धूप में बनाती है; रोज़ के भारतीय "
                   "भोजन में यह कम होता है। ICMR-NIN 2020 के अनुसार 1 वर्ष की उम्र से रोज़ 600 IU (15 माइक्रोग्राम) चाहिए।\n\n"
                   "25-हाइड्रॉक्सी विटामिन D की रक्त जाँच आपका स्तर बताती है। 12 ng/mL से कम कमी है और 20 ng/mL या ज़्यादा पर्याप्त है।\n\n"
                   "फोर्टिफ़ाइड भोजन रोज़ की मात्रा बनाए रखने में मदद करता है। कमी का इलाज डॉक्टर की लिखी दवा से होता है। गुर्दे की बीमारी, पथरी या ज़्यादा "
                   "कैल्शियम वाले लोग पहले डॉक्टर से पूछें।"),
            "te": ("విటమిన్ D శరీరం కాల్షియంను గ్రహించడానికి సహాయపడి, ఎముకలు, కండరాలను బలంగా ఉంచుతుంది. చర్మం సూర్యరశ్మిలో దీన్ని తయారు చేస్తుంది; "
                   "రోజువారీ భారతీయ ఆహారాల్లో ఇది తక్కువ. 1 సంవత్సరం వయసు నుండి రోజుకు 600 IU (15 మైక్రోగ్రాములు) అని ICMR-NIN 2020 సిఫార్సు చేస్తుంది.\n\n"
                   "25-హైడ్రాక్సీ విటమిన్ D రక్త పరీక్ష మీ స్థాయిని చూపిస్తుంది. 12 ng/mL కంటే తక్కువ లోపం; 20 ng/mL లేదా ఎక్కువ సరిపోతుంది.\n\n"
                   "ఫోర్టిఫైడ్ ఆహారం రోజువారీ పరిమాణాన్ని కొనసాగించడానికి సహాయపడుతుంది. లోపానికి డాక్టర్ సూచించిన మందు అవసరం. కిడ్నీ వ్యాధి, రాళ్లు లేదా "
                   "అధిక కాల్షియం ఉన్నవారు ముందు డాక్టర్‌ను అడగాలి."),
            "ml": ("വിറ്റാമിൻ D ശരീരത്തെ കാൽസ്യം ആഗിരണം ചെയ്യാൻ സഹായിക്കുകയും എല്ലുകളും പേശികളും ബലമുള്ളതാക്കുകയും ചെയ്യുന്നു. സൂര്യപ്രകാശത്തിൽ ചർമ്മം ഇത് "
                   "ഉണ്ടാക്കുന്നു; ദൈനംദിന ഇന്ത്യൻ ഭക്ഷണങ്ങളിൽ ഇത് കുറവാണ്. 1 വയസ്സ് മുതൽ ദിവസം 600 IU (15 മൈക്രോഗ്രാം) ICMR-NIN 2020 ശുപാർശ ചെയ്യുന്നു.\n\n"
                   "25-ഹൈഡ്രോക്സി വിറ്റാമിൻ D രക്തപരിശോധന നിങ്ങളുടെ നില കാണിക്കും. 12 ng/mL-ൽ താഴെ കുറവാണ്; 20 ng/mL അല്ലെങ്കിൽ കൂടുതൽ മതിയായതാണ്.\n\n"
                   "ഫോർട്ടിഫൈഡ് ഭക്ഷണം ദൈനംദിന അളവ് നിലനിർത്താൻ സഹായിക്കും. കുറവിന് ഡോക്ടർ നിർദ്ദേശിക്കുന്ന മരുന്ന് വേണം. വൃക്കരോഗം, കല്ല്, ഉയർന്ന കാൽസ്യം "
                   "എന്നിവയുള്ളവർ ആദ്യം ഡോക്ടറോട് ചോദിക്കണം."),
        },
        "status": "published",
        "translation_review_status": {"en": "draft", "ta": "machine_draft", "hi": "machine_draft", "te": "machine_draft", "ml": "machine_draft"},
        "references_list": ["ICMR-NIN. Nutrient Requirements for Indians: RDA and EAR. 2020.",
                            "Indian Academy of Pediatrics. Revised guidelines on prevention and treatment of vitamin D deficiency and rickets. 2021.",
                            "National Academies (IOM). Dietary Reference Intakes for Calcium and Vitamin D. 2011."],
    },
]
