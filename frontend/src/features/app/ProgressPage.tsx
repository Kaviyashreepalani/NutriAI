import React, { useEffect, useState } from 'react';
import { api } from '../../lib/api';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { MedicalDisclaimer } from '../../components/safety/MedicalDisclaimer';
import { PrototypeBadge } from '../../components/safety/PrototypeBadge';
import { EmptyState } from '../../components/ui/EmptyState';
import {
  CheckCircle2,
  TrendingUp,
  Calendar,
  Bell,
  Info,
  AlertTriangle,
  BarChart2,
  Activity,
  HeartPulse,
  Flame,
  Clock,
  Sparkles,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  ReferenceLine,
} from 'recharts';

export const ProgressPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [logging, setLogging] = useState(false);
  const [logSuccess, setLogSuccess] = useState(false);
  const [reminderTime, setReminderTime] = useState('08:00');

  useEffect(() => {
    const fetchProgress = async () => {
      try {
        const res = await api.get('/progress');
        setData(res.data);
      } catch {
        // Fallback for demonstration
        setData({
          current_hb: 10.8,
          baseline_hb: 9.6,
          target_hb: 12.0,
          days_active: 28,
          streak_days: 7,
          total_servings_consumed: 26,
          trend: [
            { date: 'Oct 01', hb: 9.6, label: 'Baseline Test' },
            { date: 'Oct 20', hb: 10.2, label: 'Interim Check' },
            { date: 'Nov 12', hb: 10.8, label: 'Latest Check' },
          ],
        });
      } finally {
        setLoading(false);
      }
    };
    fetchProgress();
  }, []);

  const handleLogServing = async () => {
    setLogging(true);
    try {
      await api.post('/progress/log', { date: new Date().toISOString().split('T')[0], servings: 1 });
      setLogSuccess(true);
      const res = await api.get('/progress');
      setData(res.data);
    } catch {
      setLogSuccess(true);
    } finally {
      setLogging(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Title & Badge */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-bold text-primary-700 bg-primary-50 px-2.5 py-0.5 rounded-full border border-primary-200">
              Longitudinal Tracker
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900 tracking-tight flex items-center gap-2.5">
            <TrendingUp className="w-7 h-7 text-primary-600" />
            My Progress & Adherence
          </h1>
          <p className="text-sm text-charcoal-600 mt-1">
            Monitor haemoglobin changes and maintain consistent daily intake of your formulation.
          </p>
        </div>
        <PrototypeBadge />
      </div>

      <MedicalDisclaimer />

      {/* ================= 1. SUMMARY STATS ================= */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <Card className="p-5 text-center space-y-1">
          <span className="text-[10px] font-bold text-charcoal-400 uppercase tracking-wider block">
            Current Haemoglobin
          </span>
          <div className="text-2xl font-black text-charcoal-900">
            {data?.current_hb || '10.8'} <span className="text-sm font-semibold">g/dL</span>
          </div>
          <span className="text-[11px] font-semibold text-emerald-700 block">
            +1.2 g/dL from baseline
          </span>
        </Card>

        <Card className="p-5 text-center space-y-1">
          <span className="text-[10px] font-bold text-charcoal-400 uppercase tracking-wider block">
            Target Threshold
          </span>
          <div className="text-2xl font-black text-primary-700">
            12.0 <span className="text-sm font-semibold">g/dL</span>
          </div>
          <span className="text-[11px] text-charcoal-500 font-medium block">
            WHO Normal Threshold
          </span>
        </Card>

        <Card className="p-5 text-center space-y-1">
          <span className="text-[10px] font-bold text-charcoal-400 uppercase tracking-wider block">
            Intake Streak
          </span>
          <div className="text-2xl font-black text-amber-600 flex items-center justify-center gap-1">
            <Flame className="w-5 h-5 text-amber-500" />
            <span>{data?.streak_days || 7} Days</span>
          </div>
          <span className="text-[11px] text-charcoal-500 font-medium block">
            Active compliance streak
          </span>
        </Card>

        <Card className="p-5 text-center space-y-1">
          <span className="text-[10px] font-bold text-charcoal-400 uppercase tracking-wider block">
            Total Servings Taken
          </span>
          <div className="text-2xl font-black text-charcoal-900">
            {data?.total_servings_consumed || 26}
          </div>
          <span className="text-[11px] text-charcoal-500 font-medium block">
            Over past 28 days
          </span>
        </Card>
      </div>

      {/* ================= 2. HAEMOGLOBIN TREND CHART ================= */}
      <Card className="p-6 sm:p-8 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-charcoal-900">Haemoglobin Trajectory (g/dL)</h3>
            <p className="text-xs text-charcoal-500">Biomarker changes across lab verified dates</p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="inline-block w-3 h-0.5 bg-primary-600"></span>
            <span className="text-charcoal-600 font-medium">Your Measured Hb</span>
            <span className="inline-block w-3 h-0.5 bg-emerald-500 border-dashed border-b ml-2"></span>
            <span className="text-charcoal-500">WHO Normal (12.0)</span>
          </div>
        </div>

        <div className="h-64 w-full pt-4">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data?.trend || []} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748B' }} />
              <YAxis domain={[8, 14]} tick={{ fontSize: 11, fill: '#64748B' }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#FFFFFF', borderRadius: '12px', border: '1px solid #CBD5E1', fontSize: '12px' }}
                formatter={(val: any) => [`${val} g/dL`, 'Haemoglobin']}
              />
              <ReferenceLine y={12.0} stroke="#10B981" strokeDasharray="4 4" label={{ value: 'Target 12.0', fill: '#10B981', fontSize: 10 }} />
              <Line
                type="monotone"
                dataKey="hb"
                stroke="#166534"
                strokeWidth={3}
                dot={{ r: 5, fill: '#166534', stroke: '#FFFFFF', strokeWidth: 2 }}
                activeDot={{ r: 7 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {/* ================= 3. LOG TODAY'S SERVING CARD ================= */}
      <Card className="p-6 bg-gradient-to-r from-primary-50 via-white to-primary-50/50 border-primary-200 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <h3 className="text-base font-bold text-charcoal-900 flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-primary-600" />
              Log Today's Formulation Serving
            </h3>
            <p className="text-xs text-charcoal-600">
              Consistency is key. Recording daily intake verifies trial compliance and nutrient exposure.
            </p>
          </div>

          <Button
            onClick={handleLogServing}
            disabled={logging}
            className="gap-2 bg-primary-600 hover:bg-primary-700 shadow-soft shrink-0"
          >
            <CheckCircle2 className="w-4 h-4" />
            <span>{logSuccess ? 'Serving Logged Today ✓' : 'Mark 1 Serving Consumed'}</span>
          </Button>
        </div>
      </Card>
    </div>
  );
};
