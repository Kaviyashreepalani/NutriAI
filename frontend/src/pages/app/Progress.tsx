import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Check, Flame, LineChart as LineIcon } from 'lucide-react';
import { api } from '../../lib/api';
import { cn, fmt, tx } from '../../lib/format';
import type { ProgressData } from '../../lib/types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Alert, EmptyState, Meter, PageLoader } from '../../components/ui/Feedback';
import { Checkbox, Input } from '../../components/ui/Form';
import { useToast } from '../../components/ui/Toast';

export const ProgressPage: React.FC = () => {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const toast = useToast();
  const { data, isLoading } = useQuery({ queryKey: ['progress'], queryFn: async () => (await api.get<ProgressData>('/progress')).data });
  const setData = (d: ProgressData) => { qc.setQueryData(['progress'], d); qc.invalidateQueries({ queryKey: ['dashboard'] }); };
  const log = useMutation({ mutationFn: async (day?: string) => (await api.post<ProgressData>('/progress/log', day ? { logged_on: day } : {})).data, onSuccess: setData });
  const stop = useMutation({ mutationFn: async (id: string) => (await api.post<ProgressData>(`/progress/plans/${id}/stop`)).data, onSuccess: setData });
  const [reminder, setReminder] = useState<{ time: string; on: boolean } | null>(null);
  const saveReminder = useMutation({ mutationFn: async () => api.put('/progress/reminder', { reminder_time: reminder!.time, is_enabled: reminder!.on }), onSuccess: () => toast(t('progress.reminder_saved')) });

  if (isLoading || !data) return <PageLoader />;
  const p = data.plan;
  const rem = reminder ?? { time: data.reminder?.reminder_time ?? '09:00', on: data.reminder?.is_enabled ?? true };
  const today = new Date().toISOString().slice(0, 10);
  const weekAgo = new Date(Date.now() - 7 * 864e5).toISOString().slice(0, 10);
  const hbPoints = data.lab_trend.filter((x) => x.hb != null);

  return (
    <div>
      <PageHeader title={t('progress.title')} description={t('progress.subtitle')} />
      {!p ? (
        <EmptyState icon={LineIcon} title={t('progress.empty_title')} action={<ButtonLink to="/app/products">{t('progress.choose_product')}</ButtonLink>}>{t('progress.empty_body')}</EmptyState>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1.3fr_1fr]">
          <Card>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-sm text-ink-muted">{t('progress.current_plan')}</p>
                <Link to={`/app/products`} className="font-display text-xl font-semibold hover:underline">{tx(p.product_name)}</Link>
                <p className="mt-1 text-xs text-ink-muted">{fmt.date(p.start_date)} – {fmt.date(p.end_date)}</p>
              </div>
              <Button onClick={() => log.mutate(undefined)} loading={log.isPending && !log.variables} variant={p.today_logged ? 'secondary' : 'primary'} icon={p.today_logged ? <Check className="h-4 w-4" /> : undefined}>
                {p.today_logged ? t('progress.logged_today') : t('progress.log_today')}
              </Button>
            </div>
            <dl className="mt-6 grid grid-cols-3 gap-4">
              <div><dt className="text-xs text-ink-muted">{t('progress.adherence')}</dt><dd className="font-display text-2xl font-semibold tabular">{p.adherence_pct}%</dd></div>
              <div><dt className="text-xs text-ink-muted">{t('progress.streak_label')}</dt><dd className="flex items-center gap-1 font-display text-2xl font-semibold tabular"><Flame className="h-5 w-5 text-millet-500" aria-hidden />{p.streak_days}</dd></div>
              <div><dt className="text-xs text-ink-muted">{t('progress.servings')}</dt><dd className="font-display text-2xl font-semibold tabular">{p.servings_consumed}<span className="text-sm font-normal text-ink-muted">/{p.total_servings}</span></dd></div>
            </dl>
            <Meter className="mt-4" value={p.servings_consumed} max={p.total_servings} label={t('progress.servings')} />

            <SectionTitle className="mt-8" title={t('progress.last_4_weeks')} hint={t('progress.tap_hint')} />
            <div className="grid grid-cols-7 gap-1.5">
              {data.calendar.map((d) => {
                const canLog = d.in_plan && d.date <= today && d.date >= weekAgo;
                return (
                  <button key={d.date} disabled={!canLog || log.isPending} onClick={() => log.mutate(d.date)}
                    title={fmt.date(d.date)} aria-label={`${fmt.date(d.date)}: ${d.logged ? t('progress.logged') : t('progress.not_logged')}`}
                    className={cn('flex aspect-square flex-col items-center justify-center rounded-lg text-xs tabular transition-colors',
                      d.logged ? 'bg-leaf-700 text-white' : d.in_plan ? 'bg-paper text-ink-soft' : 'bg-white text-ink-faint',
                      canLog && !d.logged && 'border border-dashed border-leaf-200 hover:border-leaf-500',
                      d.date === today && 'ring-2 ring-leaf-500 ring-offset-1')}>
                    <span className="text-[10px] opacity-70">{fmt.weekday(d.date)}</span>{new Date(d.date).getDate()}
                  </button>
                );
              })}
            </div>
            <div className="mt-6 flex justify-end"><Button variant="quiet" size="sm" loading={stop.isPending} onClick={() => stop.mutate(p.id)}>{t('progress.stop')}</Button></div>
          </Card>

          <div className="space-y-6">
            <Card>
              <SectionTitle title={t('progress.hb_title')} hint={t('progress.hb_hint')} />
              {hbPoints.length >= 2 ? (
                <div className="h-56">
                  <ResponsiveContainer>
                    <LineChart data={hbPoints.map((x) => ({ ...x, label: fmt.shortDate(x.date) }))} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
                      <CartesianGrid stroke="#E3E6EB" vertical={false} />
                      <XAxis dataKey="label" tick={{ fontSize: 12, fill: '#717889' }} axisLine={false} tickLine={false} />
                      <YAxis domain={['dataMin - 1', 'dataMax + 1']} tick={{ fontSize: 12, fill: '#717889' }} axisLine={false} tickLine={false} />
                      <ReferenceLine y={12} stroke="#A3A9B6" strokeDasharray="4 4" />
                      <Tooltip formatter={(v: number) => [`${v} g/dL`, 'Hb']} />
                      <Line type="monotone" dataKey="hb" stroke="#BE185D" strokeWidth={2.5} dot={{ r: 4, fill: '#BE185D' }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : hbPoints.length === 1 ? (
                <p className="text-sm text-ink-soft">{t('progress.hb_one', { hb: fmt.num(hbPoints[0].hb), date: fmt.date(hbPoints[0].date) })}</p>
              ) : (
                <p className="text-sm text-ink-soft">{t('progress.hb_none')}</p>
              )}
              <Alert tone="neutral" className="mt-4">{t('progress.no_claims')}</Alert>
            </Card>
            <Card>
              <SectionTitle title={t('progress.reminder')} hint={t('progress.reminder_hint')} />
              <div className="flex flex-wrap items-end gap-3">
                <div className="w-36"><Input type="time" aria-label={t('progress.reminder_time')} value={rem.time} onChange={(e) => setReminder({ ...rem, time: e.target.value })} /></div>
                <Checkbox checked={rem.on} onChange={(v) => setReminder({ ...rem, on: v })}>{t('progress.reminder_on')}</Checkbox>
                <Button size="sm" variant="secondary" loading={saveReminder.isPending} onClick={() => { setReminder(rem); saveReminder.mutate(); }}>{t('common.save')}</Button>
              </div>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
};
