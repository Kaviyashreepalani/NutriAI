import React from 'react';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { ShieldCheck, Calculator, Ban, Stethoscope } from 'lucide-react';
import { ButtonLink } from '../../components/ui/Button';
import { CompositionBar } from '../../components/domain/CompositionBar';
import { PairingMeter } from '../../components/domain/PairingMeter';
import { api } from '../../lib/api';
import { fmt, tx } from '../../lib/format';
import type { FormatOption } from '../../lib/types';
import { SAMPLE_RECIPE as S } from './sample';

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
      <section className="border-b border-line bg-white">
        <div className="page grid items-center gap-10 px-4 py-12 sm:px-6 lg:grid-cols-[1fr_1.1fr] lg:py-20">
          <div>
            <h1 className="text-4xl font-bold leading-[1.08] sm:text-5xl">{t('home.title')}</h1>
            <p className="mt-5 max-w-xl text-lg text-ink-soft">{t('home.subtitle')}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink to="/register" size="lg">{t('home.cta_primary')}</ButtonLink>
              <ButtonLink to="/how-it-works" size="lg" variant="secondary">{t('home.cta_secondary')}</ButtonLink>
            </div>
            <p className="mt-6 flex items-center gap-2 text-sm text-ink-muted"><ShieldCheck className="h-4 w-4" aria-hidden />{t('home.trust_line')}</p>
          </div>

          <div className="rounded-2xl border border-line bg-paper p-5 shadow-lift sm:p-7">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-sm text-ink-muted">{t('home.sample_label')}</p>
                <h2 className="mt-0.5 text-xl font-semibold">{t('home.sample_name')}</h2>
              </div>
              <p className="text-right text-sm text-ink-muted">{fmt.num(S.serving, 0)} g<br />{fmt.inr(S.cost, 1)}</p>
            </div>
            <div className="mt-5 rounded-xl bg-white p-4">
              <CompositionBar parts={S.parts} serving={S.serving} />
            </div>
            <div className="mt-4 rounded-xl bg-white p-4">
              <PairingMeter iron={S.iron} ironMin={S.ironMin} ironMax={S.ironMax} vitC={S.vitC} ratio={S.ratio} absorbable={S.absorbable} absorptionPct={S.absorptionPct} />
            </div>
            <p className="mt-3 text-xs text-ink-muted">{t('home.sample_caption')}</p>
          </div>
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
          <dl className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {stats.data.slice(0, 4).map((s) => (
              <div key={s.id}>
                <dt className="text-sm text-ink-soft">{s.population_group}</dt>
                <dd className="mt-1 font-display text-4xl font-semibold text-haem-600 tabular">{fmt.num(s.value)}%</dd>
                <dd className="mt-1 text-xs text-ink-muted">{s.survey_name.split(' (')[0]} · {s.survey_year}</dd>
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

      <section className="bg-leaf-800">
        <div className="page flex flex-col items-start gap-6 px-4 py-14 sm:px-6 md:flex-row md:items-center md:justify-between">
          <div>
            <h2 className="text-2xl font-bold text-white sm:text-3xl">{t('home.final_title')}</h2>
            <p className="mt-2 text-leaf-100">{t('home.final_body')}</p>
          </div>
          <ButtonLink to="/register" size="lg" className="bg-white text-leaf-800 hover:bg-leaf-50">{t('home.cta_primary')}</ButtonLink>
        </div>
      </section>
    </>
  );
};
