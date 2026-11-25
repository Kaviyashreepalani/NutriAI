import React, { useState } from 'react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { MedicalDisclaimer } from '../../components/safety/MedicalDisclaimer';
import { PrototypeBadge } from '../../components/safety/PrototypeBadge';
import {
  BookOpen,
  HeartPulse,
  AlertCircle,
  Sparkles,
  CheckCircle2,
  XCircle,
  HelpCircle,
  ChevronRight,
  ShieldAlert,
  ArrowRight,
  Scale,
  Apple,
  Coffee,
  Flame,
} from 'lucide-react';
import { Link } from 'react-router-dom';

export const DetailsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'what' | 'symptoms' | 'diet' | 'targets' | 'foods' | 'safety'>('what');

  const topIronFoods = [
    { name: 'Garden Cress Seeds (Halim / Aliv)', iron: '100.0 mg', vitC: '8.0 mg', group: 'Seeds', tip: 'Exceptional non-haem iron density; consume in small daily portions (5g).' },
    { name: 'Pumpkin Seeds (Kaddu ke beej)', iron: '27.0 mg', vitC: '1.9 mg', group: 'Nuts & Seeds', tip: 'Rich in zinc and magnesium alongside bioavailable iron.' },
    { name: 'Dehydrated Drumstick / Moringa Leaves', iron: '28.2 mg', vitC: '220.0 mg', group: 'Leafy Green', tip: 'Natural dual carrier of high iron and ascorbic acid.' },
    { name: 'Dry Ginger Powder (Sonth)', iron: '19.8 mg', vitC: '0.7 mg', group: 'Condiments', tip: 'Supports digestive enzyme activity.' },
    { name: 'Black Sesame Seeds (Kala Til)', iron: '16.2 mg', vitC: '0.0 mg', group: 'Oilseeds', tip: 'Traditional Ayurvedic staple paired with jaggery in winter.' },
    { name: 'Pearl Millet (Bajra)', iron: '8.0 mg', vitC: '0.0 mg', group: 'Millets', tip: 'High non-haem iron grain base; best sprouted or fermented.' },
    { name: 'Finger Millet (Ragi)', iron: '3.9 mg', vitC: '0.0 mg', group: 'Millets', tip: 'Sprouting activates endogenous phytase, doubling bioavailability.' },
    { name: 'Dehydrated Amla Powder', iron: '1.2 mg', vitC: '600.0 mg', group: 'Fruits', tip: 'Potent natural ascorbic acid source to pair with iron meals.' },
  ];

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Top Banner & Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-bold text-primary-700 bg-primary-50 px-2.5 py-0.5 rounded-full border border-primary-200">
              Nutritional Reference Guide
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900 tracking-tight flex items-center gap-2.5">
            <BookOpen className="w-7 h-7 text-primary-600" />
            Learn About Anaemia & Nutrition
          </h1>
          <p className="text-sm text-charcoal-600 mt-1">
            Authoritative clinical insights, absorption science, and ICMR-NIN dietary guidelines.
          </p>
        </div>
        <PrototypeBadge />
      </div>

      <MedicalDisclaimer />

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: 'what', label: '1. What is Anaemia?' },
          { id: 'symptoms', label: '2. Signs & Symptoms' },
          { id: 'diet', label: '3. Absorption Science' },
          { id: 'targets', label: '4. ICMR Targets' },
          { id: 'foods', label: '5. High-Iron Indian Foods' },
          { id: 'safety', label: '6. Clinical Boundaries' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as any)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
              activeTab === tab.id
                ? 'bg-primary-600 text-white shadow-soft'
                : 'bg-white text-charcoal-700 border border-slate-200 hover:bg-slate-50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: What is Anaemia */}
      {activeTab === 'what' && (
        <div className="space-y-5 animate-fade-in">
          <Card className="p-6 sm:p-8 space-y-4">
            <h3 className="text-lg font-bold text-charcoal-900 flex items-center gap-2">
              <HeartPulse className="w-5 h-5 text-red-600" />
              Understanding Nutritional Anaemia
            </h3>
            <p className="text-sm text-charcoal-700 leading-relaxed">
              Anaemia is defined by the World Health Organization (WHO) as a condition in which the concentration of haemoglobin or red blood cells in the circulation is insufficient to meet physiological needs. In India, nutritional iron deficiency accounts for more than 70% of all anaemia cases, often compounded by folate and Vitamin B12 deficiencies.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-center space-y-1">
                <span className="text-[10px] font-bold text-charcoal-400 uppercase">Non-Pregnant Women</span>
                <div className="text-xl font-black text-charcoal-900">&ge; 12.0 g/dL</div>
                <span className="text-[11px] text-emerald-700 font-medium">Normal Hb Threshold</span>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-center space-y-1">
                <span className="text-[10px] font-bold text-charcoal-400 uppercase">Pregnant Women</span>
                <div className="text-xl font-black text-charcoal-900">&ge; 11.0 g/dL</div>
                <span className="text-[11px] text-emerald-700 font-medium">Normal Hb Threshold</span>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-center space-y-1">
                <span className="text-[10px] font-bold text-charcoal-400 uppercase">Severe Cut-off</span>
                <div className="text-xl font-black text-red-600">&lt; 8.0 g/dL</div>
                <span className="text-[11px] text-red-700 font-medium">Urgent Medical Care Required</span>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Tab 2: Signs & Symptoms */}
      {activeTab === 'symptoms' && (
        <div className="space-y-5 animate-fade-in">
          <Card className="p-6 sm:p-8 space-y-4">
            <h3 className="text-lg font-bold text-charcoal-900">Recognizing Common Symptoms</h3>
            <p className="text-sm text-charcoal-600 leading-relaxed">
              Mild to moderate anaemia develops gradually. Individuals frequently adapt to lower oxygen levels and mistake symptoms for ordinary tiredness.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
              {[
                { title: 'Persistent Fatigue & Low Energy', desc: 'Feeling exhausted even after a full night of sleep due to reduced tissue oxygenation.' },
                { title: 'Pale Skin, Conjunctiva, & Nail Beds', desc: 'Loss of healthy pink colouration under eyelids, inside the mouth, and on fingernails.' },
                { title: 'Shortness of Breath & Palpitations', desc: 'Heart pumps faster to compensate for lower oxygen-carrying capacity during minor physical exertion.' },
                { title: 'Cold Hands & Feet', desc: 'Reduced peripheral blood circulation as the body prioritizes vital organs.' },
                { title: 'Brittle Nails & Hair Thinning', desc: 'Koilonychia (spoon-shaped nails) and hair loss associated with prolonged iron store depletion.' },
                { title: 'Dizziness & Headaches', desc: 'Sub-optimal brain oxygen delivery triggering tension headaches and lightheadedness.' },
              ].map((s, idx) => (
                <div key={idx} className="p-4 rounded-xl border border-slate-200 bg-white space-y-1">
                  <h4 className="text-xs font-bold text-charcoal-900">{s.title}</h4>
                  <p className="text-xs text-charcoal-600 leading-relaxed">{s.desc}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {/* Tab 3: Absorption Science */}
      {activeTab === 'diet' && (
        <div className="space-y-5 animate-fade-in">
          <Card className="p-6 sm:p-8 space-y-4">
            <h3 className="text-lg font-bold text-charcoal-900 flex items-center gap-2">
              <Scale className="w-5 h-5 text-primary-600" />
              The Bioavailability Challenge in Indian Diets
            </h3>
            <p className="text-sm text-charcoal-700 leading-relaxed">
              According to ICMR-NIN (2020), habitual Indian vegetarian diets contain adequate total iron (15–25 mg/day), but bioavailability is limited to only <strong>8.0%</strong> because of high dietary phytates from unrefined grains and low regular intake of ascorbic acid.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              <div className="p-5 rounded-xl bg-emerald-50/70 border border-emerald-200 space-y-2">
                <span className="text-xs font-bold text-emerald-900 uppercase tracking-wider flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  Powerful Enhancers (Promote Absorption)
                </span>
                <ul className="text-xs text-emerald-800 space-y-1.5 list-disc list-inside">
                  <li><strong>Ascorbic Acid (Vitamin C):</strong> Reduces ferric (Fe³⁺) to soluble ferrous (Fe²⁺) iron (Hallberg 1989).</li>
                  <li><strong>Germination & Sprouting:</strong> Activates endogenous phytases, hydrolyzing phytate by up to 80% (Egli 2002).</li>
                  <li><strong>Lactic Fermentation:</strong> Traditional dosa/idli fermentation lowers pH and enhances mineral solubility.</li>
                </ul>
              </div>

              <div className="p-5 rounded-xl bg-red-50/70 border border-red-200 space-y-2">
                <span className="text-xs font-bold text-red-900 uppercase tracking-wider flex items-center gap-1.5">
                  <XCircle className="w-4 h-4 text-red-600" />
                  Major Inhibitors (Block Absorption)
                </span>
                <ul className="text-xs text-red-800 space-y-1.5 list-disc list-inside">
                  <li><strong>Tannins & Polyphenols:</strong> Drinking tea or coffee with meals binds non-haem iron insolubly, cutting absorption by 60%.</li>
                  <li><strong>Cereal Phytates:</strong> Unprocessed bran and raw legumes tightly bind iron in the gastrointestinal tract.</li>
                  <li><strong>Calcium Excess:</strong> High calcium doses (&gt; 300 mg) taken simultaneously with iron compete for transport channels.</li>
                </ul>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Tab 4: ICMR Targets */}
      {activeTab === 'targets' && (
        <div className="space-y-5 animate-fade-in">
          <Card className="p-6 sm:p-8 space-y-4">
            <h3 className="text-lg font-bold text-charcoal-900">ICMR-NIN RDA 2020 Daily Nutrient Targets</h3>
            <p className="text-sm text-charcoal-600">
              Official Recommended Dietary Allowances for female demographic groups (National Institute of Nutrition, Hyderabad).
            </p>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-charcoal-700">
                <thead className="bg-slate-50 text-charcoal-900 uppercase font-bold text-[10px] tracking-wider border-b border-slate-200">
                  <tr>
                    <th className="py-2.5 px-3">Life Stage</th>
                    <th className="py-2.5 px-3">Iron (mg/day)</th>
                    <th className="py-2.5 px-3">Folate (mcg/day)</th>
                    <th className="py-2.5 px-3">Vit B12 (mcg/day)</th>
                    <th className="py-2.5 px-3">Vit C (mg/day)</th>
                    <th className="py-2.5 px-3">Protein (g/day)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  <tr>
                    <td className="py-2.5 px-3 font-semibold text-charcoal-900">Adolescent Girls (10–12 yrs)</td>
                    <td className="py-2.5 px-3 font-bold text-primary-700">28.0 mg</td>
                    <td className="py-2.5 px-3">225 mcg</td>
                    <td className="py-2.5 px-3">2.2 mcg</td>
                    <td className="py-2.5 px-3">65.0 mg</td>
                    <td className="py-2.5 px-3">32.2 g</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 px-3 font-semibold text-charcoal-900">Adolescent Girls (13–15 yrs)</td>
                    <td className="py-2.5 px-3 font-bold text-primary-700">30.0 mg</td>
                    <td className="py-2.5 px-3">245 mcg</td>
                    <td className="py-2.5 px-3">2.2 mcg</td>
                    <td className="py-2.5 px-3">70.0 mg</td>
                    <td className="py-2.5 px-3">43.2 g</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 px-3 font-semibold text-charcoal-900">Adolescent Girls (16–18 yrs)</td>
                    <td className="py-2.5 px-3 font-bold text-primary-700">32.0 mg</td>
                    <td className="py-2.5 px-3">270 mcg</td>
                    <td className="py-2.5 px-3">2.2 mcg</td>
                    <td className="py-2.5 px-3">70.0 mg</td>
                    <td className="py-2.5 px-3">46.2 g</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 px-3 font-semibold text-charcoal-900">Adult Women (19–35 yrs)</td>
                    <td className="py-2.5 px-3 font-bold text-primary-700">29.0 mg</td>
                    <td className="py-2.5 px-3">220 mcg</td>
                    <td className="py-2.5 px-3">2.2 mcg</td>
                    <td className="py-2.5 px-3">65.0 mg</td>
                    <td className="py-2.5 px-3">46.0 g</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 px-3 font-semibold text-charcoal-900">Pregnant Women</td>
                    <td className="py-2.5 px-3 font-bold text-primary-700">27.0 mg*</td>
                    <td className="py-2.5 px-3">570 mcg</td>
                    <td className="py-2.5 px-3">2.4 mcg</td>
                    <td className="py-2.5 px-3">80.0 mg</td>
                    <td className="py-2.5 px-3">65.0 g</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p className="text-[11px] text-charcoal-400 italic">
              *Antenatal iron supplementation is clinically advised alongside dietary food support during pregnancy.
            </p>
          </Card>
        </div>
      )}

      {/* Tab 5: High-Iron Indian Foods */}
      {activeTab === 'foods' && (
        <div className="space-y-5 animate-fade-in">
          <Card className="p-6 sm:p-8 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-bold text-charcoal-900">High-Iron Indian Foods (IFCT 2017)</h3>
                <p className="text-xs text-charcoal-500">Verified laboratory assays per 100g raw edible portion</p>
              </div>
              <span className="text-xs font-bold text-primary-700 bg-primary-50 px-2.5 py-1 rounded-lg">
                766 Foods Database
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {topIronFoods.map((f, idx) => (
                <div key={idx} className="p-4 rounded-xl border border-slate-200 bg-white space-y-1.5 hover:border-primary-300 transition-colors">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-bold text-charcoal-900">{f.name}</h4>
                    <span className="text-xs font-extrabold text-primary-700">{f.iron}</span>
                  </div>
                  <div className="flex items-center gap-3 text-[10px] text-charcoal-400">
                    <span>Group: {f.group}</span>
                    <span>Vit C: {f.vitC}</span>
                  </div>
                  <p className="text-[11px] text-charcoal-600 leading-snug">{f.tip}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {/* Tab 6: Clinical Safety & Medical Boundaries */}
      {activeTab === 'safety' && (
        <div className="space-y-5 animate-fade-in">
          <Card className="p-6 sm:p-8 space-y-4 border-amber-200 bg-amber-50/20">
            <h3 className="text-lg font-bold text-charcoal-900 flex items-center gap-2 text-amber-900">
              <ShieldAlert className="w-5 h-5 text-amber-700" />
              When to See a Healthcare Professional
            </h3>
            <p className="text-sm text-charcoal-700 leading-relaxed">
              NutriAI food formulations are preventative dietary solutions. They are not pharmaceutical drugs and cannot cure acute blood loss, underlying gastrointestinal bleeding, or severe haemolytic disorders.
            </p>

            <div className="p-4 rounded-xl bg-white border border-amber-200 space-y-2 text-xs text-charcoal-700">
              <span className="font-bold text-amber-900 block">Consult a physician immediately if you experience:</span>
              <ul className="space-y-1 list-disc list-inside text-charcoal-600">
                <li>Haemoglobin drops below <strong>8.0 g/dL</strong> (severe anaemia requiring clinical evaluation).</li>
                <li>Chest pain, irregular rapid heartbeats, or severe shortness of breath at rest.</li>
                <li>Black tarry stools or unexplained gastrointestinal bleeding.</li>
                <li>Sudden severe fatigue during pregnancy.</li>
              </ul>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};
