import React from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, Circle, Sparkles, FileHeart, Flame } from 'lucide-react';
import { api } from '../../lib/api';
import { fmt, tx } from '../../lib/format';
import type { Assessment, FormulationCard, ProgressData, SessionUser } from '../../lib/types';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Alert, Meter, PageLoader } from '../../components/ui/Feedback';
import { SafetyBanner, SeverityBadge } from '../../components/domain/Safety';
import { StrategyBadge } from '../../components/domain/ProductCard';
import { useToast } from '../../components/ui/Toast';

interface DashboardData {
  user: SessionUser;
  latest_assessment: Assessment | null;
  latest_recommendation: { id: string; formulation: FormulationCard } | null;
  progress: ProgressData;
  counts: { reports: number; recommendations: number; orders: number };
  activity: { action: string; at: string; details: Record<string, any> }[];
}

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
        <ButtonLink to="/app/plan/new" icon={<Sparkles className="h-4 w-4" />}>{t('dashboard.new_plan')}</ButtonLink>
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

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <SectionTitle title={t('dashboard.health_title')} action={<Link to="/app/reports" className="text-sm font-medium text-leaf-700 hover:underline">{t('common.view_all')}</Link>} />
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
              <ButtonLink to="/app/reports" variant="secondary" size="sm" className="mt-4" icon={<FileHeart className="h-4 w-4" />}>{t('reports.upload')}</ButtonLink>
            </div>
          )}
        </Card>

        <Card>
          <SectionTitle title={t('dashboard.product_title')} action={rec && <Link to="/app/products" className="text-sm font-medium text-leaf-700 hover:underline">{t('common.view_all')}</Link>} />
          {rec ? (
            <Link to={`/app/products/${rec.id}`} className="block">
              <div className="flex items-start justify-between gap-2">
                <h3 className="font-display text-lg font-semibold leading-snug">{tx(rec.formulation.name)}</h3>
                <StrategyBadge strategy={rec.formulation.strategy} />
              </div>
              <p className="mt-1 text-xs text-ink-muted">{tx(rec.formulation.format.name)} · {fmt.num(rec.formulation.serving_size_g, 0)} g · {fmt.inr(rec.formulation.cost_per_serving_inr, 1)}</p>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div><p className="text-xs text-ink-muted">{t('pairing.iron')}</p><p className="font-semibold text-haem-600 tabular">{fmt.num(rec.formulation.iron_mg)} mg</p></div>
                <div><p className="text-xs text-ink-muted">{t('pairing.vitc')}</p><p className="font-semibold text-amla-600 tabular">{fmt.num(rec.formulation.vit_c_mg, 0)} mg</p></div>
              </div>
            </Link>
          ) : (
            <div className="text-sm text-ink-soft">
              <p>{t('dashboard.no_product')}</p>
              <ButtonLink to="/app/plan/new" variant="secondary" size="sm" className="mt-4">{t('dashboard.new_plan')}</ButtonLink>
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
