import React from 'react';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { api, apiError } from '../../lib/api';
import { cn, fmt } from '../../lib/format';
import { ButtonLink } from '../../components/ui/Button';
import { Alert, PageLoader } from '../../components/ui/Feedback';
import type { VitaminDFacts } from '../../lib/types';

const Section: React.FC<{ title: string; lead?: string; children: React.ReactNode; className?: string }> = ({ title, lead, children, className }) => (
  <section className={className}>
    <div className="page px-4 py-14 sm:px-6">
      <h2 className="max-w-2xl text-2xl font-bold sm:text-3xl">{title}</h2>
      {lead && <p className="mt-3 max-w-2xl text-ink-soft">{lead}</p>}
      <div className="mt-8">{children}</div>
    </div>
  </section>
);

export const VitaminDPage: React.FC = () => {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ['vitamin-d-facts'], queryFn: async () => (await api.get<VitaminDFacts>('/public/vitamin-d')).data, staleTime: Infinity });

  return (
    <>
      <section className="border-b border-line bg-white">
        <div className="page px-4 py-12 sm:px-6 lg:py-16">
          <h1 className="max-w-3xl text-4xl font-bold leading-[1.08] sm:text-5xl">{t('vitd.page.title')}</h1>
          <p className="mt-5 max-w-2xl text-lg text-ink-soft">{t('vitd.page.lead')}</p>
          <ButtonLink to="/app/vitamin-d" size="lg" className="mt-8">{t('vitd.page.cta')}</ButtonLink>
        </div>
      </section>

      {q.isLoading && <div className="page px-4 py-14 sm:px-6"><PageLoader /></div>}
      {q.isError && <div className="page px-4 py-14 sm:px-6"><Alert tone="danger">{t(apiError(q.error).message)}</Alert></div>}
      {q.data && (
        <>
          <Section title={t('vitd.page.prev_title')} lead={t('vitd.page.prev_body')}>
            <ul className="max-w-3xl space-y-4">
              {q.data.prevalence.items.map((p) => (
                <li key={p.key} className="grid items-center gap-x-4 gap-y-1 sm:grid-cols-[13rem_1fr]">
                  <span className="text-sm text-ink-soft">{t(`vitd.prev.${p.key}`)}</span>
                  <span className="flex items-center gap-3">
                    <span className={cn('h-6 origin-left animate-grow rounded-md', p.key === 'girls_10_19' ? 'bg-millet-500' : 'bg-leaf-200')} style={{ width: `${p.value * 2}%` }} aria-hidden />
                    <span className="font-semibold tabular">{fmt.num(p.value)}%</span>
                  </span>
                </li>
              ))}
            </ul>
            <p className="mt-6 text-xs text-ink-muted">{t('vitd.page.source', { source: q.data.prevalence.source })}</p>
          </Section>

          <Section title={t('vitd.page.need_title')} lead={t('vitd.page.need_body')} className="border-y border-line bg-white">
            <div className="max-w-3xl overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="border-b border-line-strong text-left text-ink-muted">
                  <tr>
                    <th className="py-2.5 pr-3 font-medium">{t('vitd.col.group')}</th>
                    <th className="py-2.5 pr-3 text-right font-medium">{t('vitd.col.ear')}</th>
                    <th className="py-2.5 pr-3 text-right font-medium">{t('vitd.col.rda')}</th>
                    <th className="py-2.5 text-right font-medium">{t('vitd.col.tul')}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {q.data.requirements.map((r) => (
                    <tr key={r.group}>
                      <th scope="row" className="py-3 pr-3 text-left font-medium">{t(`vitd.group.${r.group}`)}</th>
                      <td className="py-3 pr-3 text-right tabular text-ink-soft">{fmt.num(r.ear_iu, 0)}</td>
                      <td className="py-3 pr-3 text-right font-semibold tabular">{fmt.num(r.rda_iu, 0)}</td>
                      <td className="py-3 text-right tabular text-ink-soft">{fmt.num(r.tul_iu, 0)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-6 text-xs text-ink-muted">{t('vitd.page.source', { source: q.data.requirements_source })}</p>
          </Section>

          <Section title={t('vitd.page.test_title')}>
            <dl className="grid max-w-3xl overflow-hidden rounded-2xl border border-line sm:grid-cols-4">
              {([
                ['deficient', t('vitd.range.below', { a: q.data.cutoffs.deficient }), 'bg-danger-50 text-danger-700'],
                ['insufficient', t('vitd.range.between', { a: q.data.cutoffs.deficient, b: q.data.cutoffs.sufficient }), 'bg-caution-50 text-caution-700'],
                ['sufficient', t('vitd.range.between', { a: q.data.cutoffs.sufficient, b: q.data.cutoffs.high }), 'bg-leaf-50 text-leaf-800'],
                ['high', t('vitd.range.above', { a: q.data.cutoffs.high }), 'bg-danger-50 text-danger-700'],
              ] as const).map(([k, range, tone]) => (
                <div key={k} className={cn('p-4', tone)}>
                  <dt className="font-semibold">{t(`vitd.status.${k}`)}</dt>
                  <dd className="mt-1 text-sm tabular">{range}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-6 text-xs text-ink-muted">{t('vitd.page.source', { source: q.data.cutoffs.source })}</p>
          </Section>
        </>
      )}

      <Section title={t('vitd.page.tabs_title')} className="border-t border-line bg-white">
        <div className="grid gap-8 md:grid-cols-2">
          <div className="border-t-2 border-millet-500 pt-4">
            <h3 className="text-lg font-semibold">{t('vitd.page.tablets_h')}</h3>
            <p className="mt-2 leading-7 text-ink-soft">{t('vitd.page.tablets')}</p>
          </div>
          <div className="border-t-2 border-leaf-700 pt-4">
            <h3 className="text-lg font-semibold">{t('vitd.page.food_h')}</h3>
            <p className="mt-2 leading-7 text-ink-soft">{t('vitd.page.food')}</p>
          </div>
        </div>
      </Section>

    </>
  );
};
