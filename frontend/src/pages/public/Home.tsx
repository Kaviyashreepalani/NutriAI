import React from 'react';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { Droplet, ShieldCheck, Calculator, Ban, Stethoscope, Sun } from 'lucide-react';
import { ButtonLink } from '../../components/ui/Button';
import { Thali } from '../../components/domain/Thali';
import { api } from '../../lib/api';
import { fmt, tx } from '../../lib/format';
import type { FormatOption } from '../../lib/types';

/** Survey groups arrive as English text; these are shown in the user's language. */
const STAT_LABEL: Record<string, string> = {
  'Adolescent Girls (15–19)': 'home.stat.girls', 'Women (15–49)': 'home.stat.women', 'Pregnant Women (15–49)': 'home.stat.pregnant',
};

interface Stat { id: string; value: number; population_group: string; survey_name: string; survey_year: string; metric_name: string }

export const Home: React.FC = () => {
  const { t } = useTranslation();
  const stats = useQuery({ queryKey: ['public-stats'], queryFn: async () => (await api.get<Stat[]>('/public/statistics')).data });
  const formats = useQuery({ queryKey: ['formats'], queryFn: async () => (await api.get<FormatOption[]>('/public/formats')).data });

  const steps = [
    { title: t('home.step1_title'), body: t('home.step1_body') },
    { title: t('home.step2_title'), body: t('home.step2_body') },
    { title: t('home.step3_title'), body: t('home.step3_body') },
    { title: t('home.step4_title'), body: t('home.step4_body') },
  ];
  const principles = [
    { icon: Calculator, title: t('home.p1_title'), body: t('home.p1_body') },
    { icon: Ban, title: t('home.p2_title'), body: t('home.p2_body') },
    { icon: Stethoscope, title: t('home.p3_title'), body: t('home.p3_body') },
  ];

  return (
    <>
      <section className="overflow-hidden bg-leaf-900 text-white">
        <div className="page grid items-center gap-12 px-4 py-14 sm:px-6 md:grid-cols-[1.1fr_0.9fr] lg:py-20">
          <div>
            <h1 className="text-[2.25rem] font-bold leading-[1.08] !text-white sm:text-5xl lg:text-6xl">{t('home.title')}</h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-leaf-100">{t('home.subtitle')}</p>
            <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-4">
              <ButtonLink to="/register" size="lg" className="!bg-white !text-leaf-900 hover:!bg-leaf-100">{t('home.cta_primary')}</ButtonLink>
              <Link to="/how-it-works" className="font-semibold text-white underline decoration-leaf-200/50 underline-offset-8 hover:decoration-white">{t('home.cta_secondary')}</Link>
            </div>
            <p className="mt-9 flex items-start gap-2 text-sm text-leaf-200"><ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />{t('home.trust_line')}</p>
          </div>
          <Thali className="mx-auto w-full max-w-[20rem] md:-mr-10 md:max-w-none lg:-mr-16" />
        </div>
      </section>

      <section className="page px-4 py-16 sm:px-6">
        <h2 className="text-2xl font-bold sm:text-3xl">{t('home.steps_title')}</h2>
        <ol className="mt-8 grid gap-6 md:grid-cols-4">
          {steps.map((s, i) => (
            <li key={i} className="border-t-2 border-leaf-700 pt-4">
              <span className="font-display text-sm font-semibold text-leaf-700">{t('home.step_n', { n: i + 1 })}</span>
              <h3 className="mt-1 text-lg font-semibold">{s.title}</h3>
              <p className="mt-2 text-sm leading-6 text-ink-soft">{s.body}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="page px-4 pb-16 sm:px-6">
        <div className="flex flex-col gap-6 rounded-2xl border border-millet-100 bg-millet-50 p-6 sm:p-8 md:flex-row md:items-center">
          <Sun className="h-10 w-10 shrink-0 text-millet-500" aria-hidden />
          <div className="flex-1">
            <h2 className="text-xl font-bold sm:text-2xl">{t('vitd.home.title')}</h2>
            <p className="mt-2 max-w-2xl text-ink-soft">{t('vitd.home.body')}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <ButtonLink to="/vitamin-d" variant="secondary">{t('vitd.home.link')}</ButtonLink>
          </div>
        </div>
      </section>

      <section className="border-y border-line bg-white">
        <div className="page grid gap-10 px-4 py-16 sm:px-6 lg:grid-cols-[0.9fr_1.1fr]">
          <div>
            <h2 className="text-2xl font-bold sm:text-3xl">{t('home.principles_title')}</h2>
            <p className="mt-3 text-ink-soft">{t('home.principles_body')}</p>
          </div>
          <ul className="space-y-6">
            {principles.map((p) => (
              <li key={p.title} className="flex gap-4">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-leaf-50 text-leaf-700"><p.icon className="h-5 w-5" aria-hidden /></span>
                <div>
                  <h3 className="font-semibold">{p.title}</h3>
                  <p className="mt-1 text-sm leading-6 text-ink-soft">{p.body}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {!!stats.data?.length && (
        <section className="page px-4 py-16 sm:px-6">
          <h2 className="max-w-2xl text-2xl font-bold sm:text-3xl">{t('home.stats_title')}</h2>
          <dl className="mt-8 grid gap-6 sm:grid-cols-3">
            {stats.data.slice(0, 3).map((s) => (
              <div key={s.id}>
                <dt className="text-sm text-ink-soft">{STAT_LABEL[s.population_group] ? t(STAT_LABEL[s.population_group]) : s.population_group}</dt>
                <dd className="mt-1 font-display text-5xl font-semibold text-haem-600 tabular">{fmt.num(s.value)}%</dd>
                <dd className="mt-3 flex gap-1" aria-hidden>{Array.from({ length: 10 }, (_, i) => <Droplet key={i} className={i < Math.round(s.value / 10) ? 'h-5 w-5 fill-haem-500 text-haem-500' : 'h-5 w-5 text-line-strong'} />)}</dd>
                <dd className="mt-3 text-xs text-ink-muted">{s.survey_name.split(' (')[0]} · {s.survey_year}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-6 text-xs text-ink-muted">{t('home.stats_source')}</p>
        </section>
      )}

      {!!formats.data?.length && (
        <section className="border-t border-line bg-white">
          <div className="page px-4 py-16 sm:px-6">
            <h2 className="text-2xl font-bold sm:text-3xl">{t('home.formats_title')}</h2>
            <p className="mt-2 max-w-2xl text-ink-soft">{t('home.formats_body')}</p>
            <ul className="mt-8 grid gap-x-8 gap-y-6 sm:grid-cols-2 lg:grid-cols-3">
              {formats.data.map((f) => (
                <li key={f.slug} className="border-l-2 border-millet-500 pl-4">
                  <h3 className="font-semibold">{tx(f.name)}</h3>
                  <p className="mt-1 text-sm text-ink-soft">{tx(f.description)}</p>
                  <p className="mt-1 text-xs text-ink-muted">{t('home.serving', { g: f.serving_size_g })}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

    </>
  );
};
