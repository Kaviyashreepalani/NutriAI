/** A real recipe produced by NutriAI's optimiser (seeded catalog bar: vegetarian woman, 25 y, no lab values, Rs 30 budget).
 *  Regenerate with `python -m app.seed.load` if the ingredient data changes. */
export const SAMPLE_RECIPE = {
  serving: 35,
  iron: 4.35,
  vitC: 27.5,
  ratio: 2.0,
  absorbable: 0.51,
  absorptionPct: 11.7,
  cost: 9.73,
  ironMin: 4.35,
  ironMax: 8.7,
  parts: [
    { name: 'Roasted Bengal Gram (Chana Dalia)', local_names: { hi: 'भुना चना', ta: 'பொட்டுக்கடலை', te: 'పుట్నాల పప్పు', ml: 'പൊട്ടുകടല' }, category: 'pulse_legume', grams_per_serving: 9.8 },
    { name: 'Skimmed Milk Powder', local_names: { hi: 'दूध पाउडर', ta: 'பால் பவுடர்', te: 'పాల పొడి', ml: 'പാൽപ്പൊടി' }, category: 'dairy', grams_per_serving: 5.5 },
    { name: 'Soybean Flour', local_names: { hi: 'सोयाबीन आटा', ta: 'சோயா மாவு', te: 'సోయా పిండి', ml: 'സോയാബീൻ പൊടി' }, category: 'pulse_legume', grams_per_serving: 5.2 },
    { name: 'Pearl Millet (Bajra)', local_names: { hi: 'बाजरा', ta: 'கம்பு', te: 'సజ్జలు', ml: 'കമ്പം' }, category: 'cereal_millet', grams_per_serving: 4.3 },
    { name: 'Amla Powder', local_names: { hi: 'आंवला पाउडर', ta: 'நெல்லிக்காய் பொடி', te: 'ఉసిరికాయ పొడి', ml: 'നെല്ലിക്ക പൊടി' }, category: 'fruit_veggie', grams_per_serving: 4.2 },
    { name: 'Guava Powder', local_names: { hi: 'अमरूद पाउडर', ta: 'கொய்யா பொடி', te: 'జామపండు పొడి', ml: 'പേരയ്ക്ക പൊടി' }, category: 'fruit_veggie', grams_per_serving: 3.5 },
    { name: 'Garden Cress Seeds (Halim)', local_names: { hi: 'हलीम', ta: 'ஆளி விதை', te: 'ఆదిత్య గింజలు', ml: 'ആശാളി' }, category: 'oilseed_nut', grams_per_serving: 2.5 },
  ],
};
