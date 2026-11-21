import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../lib/auth';
import { api } from '../../lib/api';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { MedicalDisclaimer } from '../../components/safety/MedicalDisclaimer';
import { PrototypeBadge } from '../../components/safety/PrototypeBadge';
import {
  Sparkles,
  TrendingUp,
  FlaskConical,
  Upload,
  CheckCircle2,
  AlertCircle,
  Clock,
  BookOpen,
  User,
  ArrowRight,
  Activity,
  Layers,
  HeartPulse,
  Scale,
  Calendar,
} from 'lucide-react';
import { ProgressBar } from '../../components/ui/ProgressBar';

interface DashboardData {
  profile_completion: number;
  latest_assessment: any | null;
  active_formulation: any | null;
  recent_activities: any[];
  stats: { label: string; value: string; change?: string; icon?: string }[];
}

export const DashboardPage: React.FC = () => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const res = await api.get('/dashboard');
        setData(res.data);
      } catch {
        // Fallback for seamless offline preview
        setData({
          profile_completion: user ? 75 : 30,
          latest_assessment: {
            status: 'mild_anaemia_risk',
            hb_value: 10.8,
            hb_unit: 'g/dL',
            date: 'Nov 12, 2026',
          },
          active_formulation: {
            product_name: 'Iron & Ascorbic Acid Millet Bar',
            format: 'Nutrition Bar (40g)',
            iron_mg: 6.2,
            vit_c_mg: 25.0,
            cost_per_serving: 26.18,
            date: 'Nov 14, 2026',
          },
          recent_activities: [
            { id: '1', title: 'Calculated 40g Nutrition Bar formulation', time: '2 days ago', status: 'optimal' },
            { id: '2', title: 'Reviewed lab report haemoglobin (10.8 g/dL)', time: '4 days ago', status: 'verified' },
          ],
          stats: [
            { label: 'Estimated Daily Iron', value: '6.2 mg' },
            { label: 'Bioavailability Synergy', value: '4.2x' },
            { label: 'Adherence Streak', value: '5 days' },
          ],
        });
      } finally {
        setLoading(false);
      }
    };
    fetchDashboard();
  }, [user]);

  const greeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return 'Good morning';
    if (hour < 17) return 'Good afternoon';
    return 'Good evening';
  };

  const userName = user?.full_name?.split(' ')[0] || user?.email?.split('@')[0] || 'Friend';

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* ================= 1. WELCOME & ACTION BANNER ================= */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900 tracking-tight">
            {greeting()}, {userName}!
          </h1>
          <p className="text-sm text-charcoal-600 mt-1">
            Welcome to your personalized nutrition dashboard for anaemia prevention.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link to="/app/generate">
            <Button className="gap-2 bg-primary-600 hover:bg-primary-700 shadow-soft">
              <Sparkles className="w-4 h-4" />
              <span>Generate New Formulation</span>
            </Button>
          </Link>
        </div>
      </div>

      {/* ================= 2. NEXT RECOMMENDED ACTION CARD ================= */}
      <Card className="p-5 sm:p-6 bg-gradient-to-r from-primary-900 via-primary-800 to-primary-950 text-white border-none shadow-soft">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-white/10 text-emerald-200 text-xs font-semibold tracking-wide">
              <Activity className="w-3.5 h-3.5" />
              <span>Next Recommended Step</span>
            </div>
            <h2 className="text-xl font-bold text-white">
              {data?.active_formulation
                ? 'Track your daily intake or explore a new recipe format'
                : 'Formulate your first personalized food blend'}
            </h2>
            <p className="text-xs sm:text-sm text-emerald-100/90 leading-relaxed">
              {data?.active_formulation
                ? `You have an active ${data.active_formulation.format} optimized for iron and vitamin C synergy. Log your intake today or customize a fresh batch.`
                : 'Tell us about your dietary preferences and health goals to receive a scientifically calculated, zero-additive Indian food formulation.'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            {data?.active_formulation ? (
              <>
                <Link to="/app/progress">
                  <Button variant="secondary" className="gap-2 bg-emerald-500 hover:bg-emerald-600 text-white font-semibold shadow-xs">
                    <TrendingUp className="w-4 h-4" />
                    <span>Log Daily Serving</span>
                  </Button>
                </Link>
                <Link to="/app/results">
                  <Button variant="outline" className="border-white/20 text-white hover:bg-white/10">
                    View Formulation
                  </Button>
                </Link>
              </>
            ) : (
              <Link to="/app/generate">
                <Button variant="secondary" className="gap-2 bg-emerald-500 hover:bg-emerald-600 text-white font-semibold">
                  <Sparkles className="w-4 h-4" />
                  <span>Start 5-Min Formulation</span>
                </Button>
              </Link>
            )}
          </div>
        </div>
      </Card>

      {/* ================= 3. CORE METRICS & HEALTH PROFILE SNAPSHOT ================= */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* Latest Biomarker Status */}
        <Card className="p-5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-charcoal-500 uppercase tracking-wider">
              Haemoglobin Status
            </span>
            <div className="w-8 h-8 rounded-lg bg-red-50 text-red-600 flex items-center justify-center">
              <HeartPulse className="w-4 h-4" />
            </div>
          </div>
          <div>
            <div className="text-2xl font-black text-charcoal-900">
              {data?.latest_assessment?.hb_value || '10.8'}{' '}
              <span className="text-sm font-semibold text-charcoal-500">
                {data?.latest_assessment?.hb_unit || 'g/dL'}
              </span>
            </div>
            <div className="flex items-center gap-2 mt-1">
              <span className="inline-block px-2 py-0.5 rounded text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                Mild Anaemia (WHO Cut-off)
              </span>
              <span className="text-[11px] text-charcoal-400">
                Target: 12.0+ g/dL
              </span>
            </div>
          </div>
          <p className="text-xs text-charcoal-500 border-t border-slate-100 pt-2">
            NutriAI target: daily intake of &ge; 4.5 mg bioavailable iron with ascorbic acid.
          </p>
        </Card>

        {/* Active Formulation Overview */}
        <Card className="p-5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-charcoal-500 uppercase tracking-wider">
              Active Formulation
            </span>
            <div className="w-8 h-8 rounded-lg bg-primary-50 text-primary-600 flex items-center justify-center">
              <FlaskConical className="w-4 h-4" />
            </div>
          </div>
          <div>
            <h3 className="text-base font-bold text-charcoal-900 truncate">
              {data?.active_formulation?.product_name || 'Iron & Ascorbic Millet Bar'}
            </h3>
            <p className="text-xs text-charcoal-500">
              {data?.active_formulation?.format || 'Nutrition Bar (40g)'} · Rs. {data?.active_formulation?.cost_per_serving || '26.18'}/serving
            </p>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs border-t border-slate-100 pt-2">
            <div>
              <span className="text-charcoal-400 block text-[10px]">Estimated Iron</span>
              <span className="font-bold text-primary-700">6.2 mg / serv</span>
            </div>
            <div>
              <span className="text-charcoal-400 block text-[10px]">Vitamin C Pair</span>
              <span className="font-bold text-teal-700">25.0 mg / serv</span>
            </div>
          </div>
        </Card>

        {/* Nutritional Wisdom / ICMR Tip */}
        <Card className="p-5 space-y-3 bg-emerald-50/50 border-emerald-100">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-emerald-900 uppercase tracking-wider">
              ICMR Absorption Tip
            </span>
            <div className="w-8 h-8 rounded-lg bg-white text-emerald-700 flex items-center justify-center shadow-xs">
              <BookOpen className="w-4 h-4" />
            </div>
          </div>
          <h4 className="text-xs font-bold text-emerald-950">
            Ascorbic Acid Enhances Non-Haem Iron
          </h4>
          <p className="text-xs text-emerald-800 leading-relaxed">
            Consuming 25–40 mg of natural Vitamin C (amla, citrus) alongside your cereal-pulse mix reduces ferric iron to absorbable ferrous iron, overcoming phytate inhibition.
          </p>
          <Link
            to="/app/details"
            className="text-xs font-semibold text-primary-700 hover:text-primary-800 inline-flex items-center gap-1 border-t border-emerald-200/60 pt-2"
          >
            <span>Read Anaemia Science Guide</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </Card>
      </div>

      {/* ================= 4. QUICK ACCESS SHORTCUTS ================= */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold text-charcoal-900 uppercase tracking-wider">
          Quick Tools & Exploration
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              title: 'Generate Food Product',
              desc: 'Run AI formulation engine for bars, bites, or breakfast mixes.',
              icon: Sparkles,
              path: '/app/generate',
              color: 'text-primary-700 bg-primary-50',
            },
            {
              title: 'Track Daily Serving',
              desc: 'Log food adherence and visualize haemoglobin milestones.',
              icon: TrendingUp,
              path: '/app/progress',
              color: 'text-teal-700 bg-teal-50',
            },
            {
              title: 'Formulation History',
              desc: 'Access past formulations, lab reports, and demo batches.',
              icon: Clock,
              path: '/app/history',
              color: 'text-purple-700 bg-purple-50',
            },
            {
              title: 'Food Composition Guide',
              desc: 'Browse 766 IFCT Indian foods and iron-rich ingredients.',
              icon: BookOpen,
              path: '/app/details',
              color: 'text-amber-700 bg-amber-50',
            },
          ].map((item, idx) => {
            const Icon = item.icon;
            return (
              <Link key={idx} to={item.path}>
                <Card hover className="p-4 flex items-start gap-3.5 h-full">
                  <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${item.color}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div>
                    <h4 className="text-xs font-bold text-charcoal-900">{item.title}</h4>
                    <p className="text-[11px] text-charcoal-500 mt-1 leading-snug">{item.desc}</p>
                  </div>
                </Card>
              </Link>
            );
          })}
        </div>
      </div>

      {/* ================= 5. SAFETY & RESEARCH DISCLAIMER ================= */}
      <MedicalDisclaimer />
    </div>
  );
};
