import React from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, ChevronRight, Circle, Sparkles, Flame, Sun } from 'lucide-react';
import { api } from '../../lib/api';
import { fmt, tx } from '../../lib/format';
import type { Assessment, FormulationCard, ProgressData, Recommendation, SessionUser } from '../../lib/types';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Alert, Meter, PageLoader } from '../../components/ui/Feedback';
import { SafetyBanner, SeverityBadge } from '../../components/domain/Safety';
import { CompositionBar } from '../../components/domain/CompositionBar';
import { PairingMeter } from '../../components/domain/PairingMeter';
import { StrategyBadge } from '../../components/domain/ProductCard';
import { SAMPLE_RECIPE as S } from '../public/sample';
import { useToast } from '../../components/ui/Toast';

interface DashboardData {
  user: SessionUser;
  latest_assessment: Assessment | null;
  latest_recommendation: { id: string; formulation: FormulationCard } | null;
  progress: ProgressData;
  counts: { reports: number; recommendations: number; orders: number };
  activity: { action: string; at: string; details: Record<string, any> }[];
}

/** The user's latest recipe as a chart. Before the first one, a clearly labelled example shows what to expect. */
const RecipePanel: React.FC<{ id?: string }> = ({ id }) => {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ['recommendation', id], queryFn: async () => (await api.get<Recommendation>(`/recommendations/${id}`)).data, enabled: !!id });
  if (id && !q.data) return <Card><PageLoader /></Card>;
  const f = q.data?.formulation;
  const bio = f?.bioavailability;
  return (
    <Card className="sm:p-7">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm text-ink-muted">{t(f ? 'dashboard.recipe_title' : 'dashboard.example_title')}</p>
          <h2 className="mt-0.5 text-xl font-semibold sm:text-2xl">{f ? <Link to={`/app/products/${id}`} className="hover:underline">{tx(f.name)}</Link> : t('home.sample_name')}</h2>
        </div>
        <div className="shrink-0 text-right text-sm text-ink-muted">
          <p className="tabular">{fmt.num(f?.serving_size_g ?? S.serving, 0)} g · {fmt.inr(f?.cost_per_serving_inr ?? S.cost, 1)}</p>
          {f && <div className="mt-1.5"><StrategyBadge strategy={f.strategy} /></div>}
        </div>
      </div>
      <div className="mt-6"><CompositionBar parts={f?.ingredients ?? S.parts} serving={f?.serving_size_g ?? S.serving} /></div>
      <div className="mt-6 border-t border-line pt-6">
        {f ? <PairingMeter iron={f.iron_mg} ironMin={f.targets?.iron_min_mg} ironMax={f.targets?.iron_max_mg} vitC={f.vit_c_mg} ratio={bio?.vit_c_iron_molar_ratio} absorbable={bio?.absorbable_iron_mg} absorptionPct={bio?.estimated_absorption_pct} />
          : <PairingMeter iron={S.iron} ironMin={S.ironMin} ironMax={S.ironMax} vitC={S.vitC} ratio={S.ratio} absorbable={S.absorbable} absorptionPct={S.absorptionPct} />}
      </div>
      {!f && <p className="mt-4 text-xs text-ink-muted">{t('home.sample_caption')}</p>}
    </Card>
  );
};

export const Dashboard: React.FC = () => {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const qc = useQueryClient();
  const toast = useToast();
  const { data, isLoading } = useQuery({ queryKey: ['dashboard'], queryFn: async () => (await api.get<DashboardData>('/dashboard')).data });
  const log = useMutation({
    mutationFn: async () => (await api.post('/progress/log', {})).data,
    onSuccess: (d: ProgressData) => {
      qc.invalidateQueries({ queryKey: ['dashboard'] });
      qc.invalidateQueries({ queryKey: ['progress'] });
      toast(d.plan?.today_logged ? t('progress.logged') : t('progress.unlogged'));
    },
  });

  if (isLoading || !data) return <PageLoader />;
  const a = data.latest_assessment;
  const rec = data.latest_recommendation;
  const plan = data.progress.plan;
  const hour = new Date().getHours();
  const greet = hour < 12 ? t('dashboard.morning') : hour < 17 ? t('dashboard.afternoon') : t('dashboard.evening');
  const firstName = data.user.full_name.split(' ')[0];

  const steps = [
    { done: data.user.profile_completion_pct >= 70, label: t('dashboard.onb_profile'), to: '/app/profile' },
    { done: data.counts.reports > 0 || !!a, label: t('dashboard.onb_report'), to: '/app/reports' },
    { done: data.counts.recommendations > 0, label: t('dashboard.onb_plan'), to: '/app/plan/new' },
    { done: !!plan, label: t('dashboard.onb_track'), to: rec ? `/app/products/${rec.id}` : '/app/plan/new' },
  ];
  const showOnboarding = params.get('welcome') === '1' || steps.some((s) => !s.done);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold sm:text-[1.9rem]">{greet}, {firstName}</h1>
          <p className="mt-1 text-ink-soft">{t('dashboard.subtitle')}</p>
        </div>
        {rec && <ButtonLink to="/app/plan/new" icon={<Sparkles className="h-4 w-4" />}>{t('dashboard.new_plan')}</ButtonLink>}
      </div>

      {data.user.requires_guardian_consent && !data.user.guardian_consent_granted && (
        <Alert tone="caution" title={t('dashboard.guardian_missing')}>{t('dashboard.guardian_missing_body')}</Alert>
      )}
      {a && <SafetyBanner assessment={a} />}

      {showOnboarding && (
        <Card>
          <SectionTitle title={t('dashboard.onb_title')} hint={t('dashboard.onb_hint', { done: steps.filter((s) => s.done).length, total: steps.length })} />
          <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {steps.map((s, i) => (
              <li key={i}>
                <Link to={s.to} className="flex items-center gap-3 rounded-xl border border-line px-3 py-3 text-sm hover:border-leaf-500">
                  {s.done ? <span className="flex h-6 w-6 items-center justify-center rounded-full bg-leaf-700 text-white"><Check className="h-3.5 w-3.5" /></span>
                    : <span className="flex h-6 w-6 items-center justify-center rounded-full border border-line-strong text-xs text-ink-muted">{i + 1}</span>}
                  <span className={s.done ? 'text-ink-muted line-through' : 'font-medium'}>{s.label}</span>
                </Link>
              </li>
            ))}
          </ol>
        </Card>
      )}

      <div className="grid items-start gap-6 lg:grid-cols-[1.75fr_1fr]">
        <RecipePanel id={rec?.id} />
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-1">
        <Card>
          <SectionTitle title={t('dashboard.health_title')} action={a && <Link to="/app/reports" className="text-sm font-medium text-leaf-700 hover:underline">{t('common.view_all')}</Link>} />
          {a ? (
            <div>
              <div className="flex items-baseline gap-2">
                <span className="font-display text-4xl font-semibold tabular text-haem-600">{a.labs_used.HB != null ? fmt.num(a.labs_used.HB) : '–'}</span>
                <span className="text-sm text-ink-muted">g/dL {t('labs.HB')}</span>
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-2"><SeverityBadge severity={a.anaemia_severity} /><span className="text-xs text-ink-muted">{fmt.date(a.created_at)}</span></div>
              {a.patterns.length > 0 && <p className="mt-3 text-sm text-ink-soft">{a.patterns.map((p) => t(`patterns.${p}`)).join(' · ')}</p>}
            </div>
          ) : (
            <div className="text-sm text-ink-soft">
              <p>{t('dashboard.no_assessment')}</p>
            </div>
          )}
        </Card>

        <Card>
          <SectionTitle title={t('dashboard.today_title')} action={plan && <Link to="/app/progress" className="text-sm font-medium text-leaf-700 hover:underline">{t('common.details')}</Link>} />
          {plan ? (
            <div>
              <p className="text-sm text-ink-soft">{tx(plan.product_name)}</p>
              <Button className="mt-3 w-full" variant={plan.today_logged ? 'secondary' : 'primary'} loading={log.isPending} onClick={() => log.mutate()}
                icon={plan.today_logged ? <Check className="h-4 w-4" /> : <Circle className="h-4 w-4" />}>
                {plan.today_logged ? t('progress.logged_today') : t('progress.log_today')}
              </Button>
              <div className="mt-4 flex items-center justify-between text-sm">
                <span className="flex items-center gap-1.5 text-ink-soft"><Flame className="h-4 w-4 text-millet-500" aria-hidden />{t('progress.streak', { count: plan.streak_days })}</span>
                <span className="text-ink-muted">{t('progress.adherence_pct', { pct: plan.adherence_pct })}</span>
              </div>
              <Meter className="mt-2" value={plan.adherence_pct} label={t('progress.adherence')} />
            </div>
          ) : (
            <p className="text-sm text-ink-soft">{t('dashboard.no_plan')}</p>
          )}
        </Card>
        </div>
      </div>

      <Link to="/app/vitamin-d" className="group flex items-center gap-4 rounded-2xl border border-millet-100 bg-millet-50 p-5 hover:border-millet-500 sm:p-6">
        <Sun className="h-7 w-7 shrink-0 text-millet-500" aria-hidden />
        <span className="flex-1">
          <span className="block font-semibold">{t('nav.vitamin_d')}{a?.labs_used.VITD != null && <span className="ml-2 tabular text-millet-600">{fmt.num(a.labs_used.VITD)} ng/mL</span>}</span>
          <span className="mt-0.5 block text-sm text-ink-soft">{t('vitd.home.body')}</span>
        </span>
        <ChevronRight className="h-5 w-5 shrink-0 text-millet-600 transition-transform group-hover:translate-x-0.5" aria-hidden />
      </Link>

      {data.activity.length > 0 && (
        <Card>
          <SectionTitle title={t('dashboard.activity')} />
          <ul className="divide-y divide-line text-sm">
            {data.activity.map((ev, i) => (
              <li key={i} className="flex items-center justify-between gap-4 py-2.5">
                <span className="text-ink-soft">{t(`activity.${ev.action}`, { ...ev.details, defaultValue: ev.action })}</span>
                <span className="shrink-0 text-xs text-ink-muted">{fmt.date(ev.at)}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
};
