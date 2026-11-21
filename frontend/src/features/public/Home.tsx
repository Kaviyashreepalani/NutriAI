import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { api } from '../../lib/api';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { PrototypeBadge } from '../../components/safety/PrototypeBadge';
import { MedicalDisclaimer } from '../../components/safety/MedicalDisclaimer';
import {
  HeartPulse,
  Sparkles,
  ArrowRight,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  Send,
  Coffee,
  Cookie,
  Flame,
  Scale,
  Users,
  Compass,
  FileCheck2,
  Lock,
  ChevronRight,
  Layers,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';

export const Home: React.FC = () => {
  const { t } = useTranslation();
  const [stats, setStats] = useState<any[]>([]);
  const [statsLoading, setStatsLoading] = useState(true);
  const [contactForm, setContactForm] = useState({ name: '', email: '', message: '' });
  const [contactSuccess, setContactSuccess] = useState(false);
  const [contactError, setContactError] = useState('');

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await api.get('/public/statistics');
        if (Array.isArray(res.data) && res.data.length > 0) {
          setStats(res.data);
        }
      } catch (err) {
        console.warn('Using benchmark epidemiological figures');
      } finally {
        setStatsLoading(false);
      }
    };
    fetchStats();
  }, []);

  const handleContactSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!contactForm.email || !contactForm.message) return;
    try {
      await api.post('/public/contact', contactForm);
      setContactSuccess(true);
      setContactForm({ name: '', email: '', message: '' });
    } catch (err) {
      setContactError('Unable to send feedback. Please try again.');
    }
  };

  const nationalAnaemiaData = [
    { group: 'Adolescent Girls (15–19)', prevalence: 59.1, source: 'NFHS-5' },
    { group: 'Women (15–49)', prevalence: 57.0, source: 'NFHS-5' },
    { group: 'Rural Women', prevalence: 58.5, source: 'NFHS-5' },
    { group: 'Pregnant Women', prevalence: 52.2, source: 'NFHS-5' },
  ];

  const productFormats = [
    {
      title: 'Nutrition Energy Bar',
      badge: 'Ready-to-eat 40g snack',
      desc: 'Formulated with sprouted ragi, garden cress seeds, pumpkin seeds, and amla for 6.2 mg bioavailable iron paired with ascorbic acid.',
      icon: Cookie,
      target: 'Adolescent Girls & Working Women',
    },
    {
      title: 'Traditional Nutrition Bite / Ladoo',
      badge: 'Heritage 30g bite',
      desc: 'Roasted pearl millet (bajra), black sesame, organic jaggery, and dry ginger powder naturally pairing non-haem iron with natural binders.',
      icon: Flame,
      target: 'Daily Family Snack & Mothers',
    },
    {
      title: 'Multigrain Breakfast Mix',
      badge: '50g hot water / milk mix',
      desc: 'Sprouted ragi, roasted Bengal gram, and moringa leaf extract with low phytate ratios for optimal gut absorption.',
      icon: Coffee,
      target: 'Breakfast Porridge / Malt Drink',
    },
    {
      title: 'Sprouted Porridge / Kanji Mix',
      badge: '45g gentle gruel mix',
      desc: 'Dephytinized cereal-pulse blend designed for high mineral bio-accessibility and easy digestion.',
      icon: Layers,
      target: 'Gentle Recovery & Maternal Care',
    },
  ];

  return (
    <div className="space-y-16 md:space-y-24 py-4 sm:py-8 text-charcoal-900">
      {/* ================= HERO SECTION ================= */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-b from-primary-50/70 via-background-subtle to-white border border-primary-100/60 p-6 sm:p-10 lg:p-16">
        <div className="max-w-3xl mx-auto text-center space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white border border-primary-200/80 shadow-xs">
            <span className="w-2 h-2 rounded-full bg-primary-600 animate-pulse" />
            <span className="text-xs font-semibold text-primary-900 tracking-wide uppercase">
              ICMR-NIN & INDB 2024 Research Standard
            </span>
          </div>

          <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold text-charcoal-900 tracking-tight leading-tight">
            Personalized nutrition. <br />
            <span className="text-primary-600">Thoughtfully formulated.</span>
          </h1>

          <p className="text-base sm:text-lg text-charcoal-600 leading-relaxed max-w-2xl mx-auto">
            Discover food formulations designed around your nutritional needs, dietary preferences and budget — optimized using verified Indian food composition data for anaemia prevention.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
            <Link to="/app/generate" className="w-full sm:w-auto">
              <Button size="lg" className="w-full sm:w-auto gap-2 bg-primary-600 hover:bg-primary-700 shadow-soft font-semibold">
                <span>Create My Food Plan</span>
                <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
            <a href="#how-it-works" className="w-full sm:w-auto">
              <Button variant="outline" size="lg" className="w-full sm:w-auto font-medium text-charcoal-700 border-slate-300">
                Explore How It Works
              </Button>
            </a>
          </div>

          <div className="pt-4 flex flex-wrap items-center justify-center gap-6 text-xs text-charcoal-500 font-medium">
            <div className="flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-primary-600" />
              <span>766 Verified Indian Foods</span>
            </div>
            <div className="flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-primary-600" />
              <span>Deterministic SciPy Linear Solver</span>
            </div>
            <div className="flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-primary-600" />
              <span>Zero Fabrication Guarantee</span>
            </div>
          </div>
        </div>
      </section>

      {/* ================= 4-STEP CLEAR PROCESS ================= */}
      <section id="how-it-works" className="space-y-8 max-w-5xl mx-auto px-4">
        <div className="text-center space-y-2 max-w-2xl mx-auto">
          <span className="text-xs font-bold text-primary-700 uppercase tracking-widest">
            Simple 4-Step Process
          </span>
          <h2 className="text-2xl sm:text-3xl font-bold text-charcoal-900 tracking-tight">
            How NutriAI Formulates Your Food
          </h2>
          <p className="text-sm text-charcoal-600">
            From dietary preferences to exact ingredient grammage in seconds.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 sm:gap-6">
          {[
            {
              step: '01',
              title: 'Share Preferences',
              desc: 'Select your life stage, dietary pattern (vegetarian/vegan), budget, and any food allergies.',
              icon: Users,
            },
            {
              step: '02',
              title: 'Optional Health Data',
              desc: 'Optionally provide your recent Haemoglobin/Ferritin numbers or upload a lab report.',
              icon: FileCheck2,
            },
            {
              step: '03',
              title: 'Pick Product Format',
              desc: 'Choose your desired format: Nutrition Bar, Nutrition Bite/Ladoo, Breakfast Mix, or Porridge Mix.',
              icon: Compass,
            },
            {
              step: '04',
              title: 'View Formulation',
              desc: 'Review exact ingredient quantities, estimated micronutrient density, and preparation guidance.',
              icon: Sparkles,
            },
          ].map((item, idx) => {
            const Icon = item.icon;
            return (
              <Card key={idx} className="p-6 relative space-y-3 bg-white hover:border-primary-200 transition-all">
                <div className="flex items-center justify-between">
                  <div className="w-10 h-10 rounded-xl bg-primary-50 text-primary-700 flex items-center justify-center font-bold">
                    <Icon className="w-5 h-5" />
                  </div>
                  <span className="text-xs font-black text-slate-300">{item.step}</span>
                </div>
                <h3 className="text-base font-bold text-charcoal-900">{item.title}</h3>
                <p className="text-xs text-charcoal-600 leading-relaxed">{item.desc}</p>
              </Card>
            );
          })}
        </div>
      </section>

      {/* ================= WHAT, WHO & WHY (CONCISE TRUST SECTIONS) ================= */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-5xl mx-auto px-4">
        {/* What NutriAI Does */}
        <Card className="p-6 sm:p-8 space-y-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
              <HeartPulse className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-charcoal-900">What NutriAI Does</h3>
              <p className="text-xs text-charcoal-500">Decision support & scientific formulation</p>
            </div>
          </div>
          <p className="text-sm text-charcoal-700 leading-relaxed">
            NutriAI is an intelligent food-formulation engine that computes optimized, culturally familiar Indian food blends to support dietary iron and micronutrient intake. It does not replace medical therapies; instead, it prevents nutritional gaps through accessible daily foods.
          </p>
        </Card>

        {/* Who It Is Intended For */}
        <Card className="p-6 sm:p-8 space-y-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-teal-50 text-teal-700 flex items-center justify-center">
              <Users className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-charcoal-900">Who It Is Intended For</h3>
              <p className="text-xs text-charcoal-500">Demographic & dietary focus</p>
            </div>
          </div>
          <p className="text-sm text-charcoal-700 leading-relaxed">
            Designed primarily for adolescent girls (10–19 years) and women of reproductive age (15–49 years), especially those consuming habitual plant-based diets with high phytate-to-iron ratios where bioavailability is traditionally constrained to 8%.
          </p>
        </Card>

        {/* Why Ingredient Pairing Matters */}
        <Card className="p-6 sm:p-8 space-y-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-700 flex items-center justify-center">
              <Scale className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-charcoal-900">Why Ingredient Selection Matters</h3>
              <p className="text-xs text-charcoal-500">Biochemical synergy & phytate deactivation</p>
            </div>
          </div>
          <p className="text-sm text-charcoal-700 leading-relaxed">
            Non-haem iron in plant foods is strongly inhibited by cereal phytates. NutriAI pairs iron-dense ingredients (seeds, millets) with natural ascorbic acid (amla, citrus) and dephytinized grains, increasing non-haem iron absorption 2 to 4-fold.
          </p>
        </Card>

        {/* How Formulations Are Reviewed */}
        <Card className="p-6 sm:p-8 space-y-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-purple-50 text-purple-700 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-charcoal-900">How Recommendations Are Governed</h3>
              <p className="text-xs text-charcoal-500">Clinical guidelines & safety ceilings</p>
            </div>
          </div>
          <p className="text-sm text-charcoal-700 leading-relaxed">
            Every formulation is bounded by ICMR-NIN 2020 Upper Tolerable Limits (TUL) and FSSAI HFSS ceilings for added sugars and saturated fats. Formulations never exceed physiological safety thresholds.
          </p>
        </Card>
      </section>

      {/* ================= PRODUCT FORMAT OPTIONS ================= */}
      <section className="space-y-8 max-w-5xl mx-auto px-4">
        <div className="text-center space-y-2 max-w-2xl mx-auto">
          <span className="text-xs font-bold text-primary-700 uppercase tracking-widest">
            Prototype Formats
          </span>
          <h2 className="text-2xl sm:text-3xl font-bold text-charcoal-900 tracking-tight">
            Supported Food Delivery Formats
          </h2>
          <p className="text-sm text-charcoal-600">
            Formulations crafted using regionally available, non-perishable ingredients.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {productFormats.map((p, idx) => {
            const Icon = p.icon;
            return (
              <Card key={idx} className="p-5 flex flex-col justify-between space-y-4 hover:border-primary-300 transition-all">
                <div className="space-y-3">
                  <div className="w-10 h-10 rounded-xl bg-primary-50 text-primary-700 flex items-center justify-center">
                    <Icon className="w-5 h-5" />
                  </div>
                  <div>
                    <span className="text-[10px] font-semibold text-primary-800 uppercase tracking-wider block">
                      {p.badge}
                    </span>
                    <h3 className="text-base font-bold text-charcoal-900 mt-1">{p.title}</h3>
                  </div>
                  <p className="text-xs text-charcoal-600 leading-relaxed">{p.desc}</p>
                </div>
                <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[11px] font-semibold text-primary-700">
                  <span>{p.target}</span>
                </div>
              </Card>
            );
          })}
        </div>
      </section>

      {/* ================= EPIDEMIOLOGICAL DATA (NFHS-5) ================= */}
      <section className="max-w-5xl mx-auto px-4">
        <Card className="p-6 sm:p-8 bg-gradient-to-r from-emerald-900 to-primary-950 text-white rounded-3xl space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <span className="text-xs font-bold text-emerald-300 uppercase tracking-widest">
                National Family Health Survey (NFHS-5)
              </span>
              <h3 className="text-xl sm:text-2xl font-bold text-white">
                Anaemia Prevalence in Indian Women
              </h3>
            </div>
            <span className="text-xs text-emerald-200/80 bg-white/10 px-3 py-1 rounded-full border border-white/10">
              Sample: 699,682 Women Surveyed
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-2">
            {nationalAnaemiaData.map((d, idx) => (
              <div key={idx} className="p-4 rounded-xl bg-white/5 border border-white/10 text-center space-y-1">
                <div className="text-2xl sm:text-3xl font-extrabold text-emerald-300">
                  {d.prevalence}%
                </div>
                <div className="text-xs text-emerald-100/90 font-medium">{d.group}</div>
                <div className="text-[10px] text-emerald-300/60 font-semibold">{d.source} Verified</div>
              </div>
            ))}
          </div>
        </Card>
      </section>

      {/* ================= MEDICAL DISCLAIMER & SAFETY ================= */}
      <section className="max-w-4xl mx-auto px-4">
        <MedicalDisclaimer />
      </section>
    </div>
  );
};
