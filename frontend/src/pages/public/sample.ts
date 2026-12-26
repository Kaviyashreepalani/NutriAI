/** A real recipe produced by NutriAI's optimiser: the "balanced" bar for a vegetarian woman of 25 with no lab values and a
 *  Rs 30 budget. Regenerate it when ingredient data or rules change (the catalogue bar created by `python -m app.seed.load`). */
export const SAMPLE_RECIPE = {
  serving: 35,
  iron: 3.19,
  vitC: 25.1,
  ratio: 2.5,
  absorbable: 0.15,
  absorptionPct: 4.6,
  cost: 10.21,
  ironMin: 3.19,
  ironMax: 8.7,
  parts: [
    { name: "White Sesame Seeds (Til)", local_names: {"hi": "सफेद तिल", "ta": "வெள்ளை எள்", "te": "తెల్ల నువ్వులు", "ml": "വെള്ള എള്ള്"}, category: 'oilseed_nut', grams_per_serving: 7.0 },
    { name: "Skimmed Milk Powder", local_names: {"hi": "मलाई रहित दूध पाउडर", "ta": "பால் பவுடர்", "te": "పాల పొడి", "ml": "പാൽപ്പൊടി"}, category: 'dairy', grams_per_serving: 5.5 },
    { name: "Soybean Flour (Defatted)", local_names: {"hi": "सोयाबीन आटा", "ta": "சோயா மாவு", "te": "సోయా పిండి", "ml": "സോയാബീൻ പൊടി"}, category: 'pulse_legume', grams_per_serving: 5.2 },
    { name: "Indian Gooseberry Powder (Amla)", local_names: {"hi": "आंवला पाउडर", "ta": "நெல்லிக்காய் பொடி", "te": "ఉసిరికాయ పొడి", "ml": "നെല്ലിക്ക പൊടി"}, category: 'fruit_veggie', grams_per_serving: 4.2 },
    { name: "Horse Gram (Kulthi / Kollu)", local_names: {"hi": "कुलथी", "ta": "கொள்ளு", "te": "ఉలవలు", "ml": "മുതിര"}, category: 'pulse_legume', grams_per_serving: 3.5 },
    { name: "Garden Cress Seeds (Halim / Aliv)", local_names: {"hi": "हलीम (आलिव)", "ta": "ஆளி விதை (சந்திரி)", "te": "ఆదిత్య గింజలు", "ml": "ആശളി"}, category: 'oilseed_nut', grams_per_serving: 2.8 },
    { name: "Organic Jaggery Powder (Gud)", local_names: {"hi": "गुड़", "ta": "நாட்டு சர்க்கரை / வெல்லம்", "te": "బెల్లం", "ml": "ശർക്കര"}, category: 'sweetener_spice', grams_per_serving: 2.8 },
    { name: "Black Sesame Seeds", local_names: {"hi": "काला तिल", "ta": "கருப்பு எள்", "te": "నల్ల నువ్వులు", "ml": "കറുത്ത എള്ള്"}, category: 'oilseed_nut', grams_per_serving: 2.2 },
    { name: "Guava Fruit Powder", local_names: {"hi": "अमरूद पाउडर", "ta": "கொய்யா பழ பொடி", "te": "జామపండు పొడి", "ml": "പേരയ്ക്ക പൊടി"}, category: 'fruit_veggie', grams_per_serving: 1.8 },
  ],
};
