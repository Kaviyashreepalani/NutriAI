import React from 'react';
import { useTranslation } from 'react-i18next';
import { cn, fmt, ingredientName, tx } from '../../lib/format';
import type { Localized } from '../../lib/types';
import { Meter } from '../ui/Feedback';
import { CompositionBar, type Part } from './CompositionBar';
import { SeverityBadge } from './Safety';
import { colorFor } from './composition';

interface Food { name: string; local_names: Localized; category: string; source_ref: string | null; values: Record<string, number> }
export type ChatCard =
  | { type: 'foods'; items: Food[]; units: Record<string, string> }
  | { type: 'top_foods'; nutrient: string; unit: string; items: Food[] }
  | { type: 'needs'; source: string; rows: { key: string; value: number; unit: string }[] }
  | { type: 'results'; date: string; severity: string; labs: { code: string; value: number; unit: string | null }[] }
  | { type: 'recipe'; id: string; name: Localized; serving_g: number; cost_per_serving_inr: number; iron_mg: number; vit_c_mg: number; ingredients: Part[] }
  | { type: 'progress'; product_name: Localized; streak_days: number; adherence_pct: number; servings_consumed: number; total_servings: number };

const Shell: React.FC<{ title: React.ReactNode; note?: React.ReactNode; children: React.ReactNode }> = ({ title, note, children }) => (
  <section className="mt-3 rounded-xl border border-line bg-white p-4 text-sm">
    <h3 className="mb-3 font-semibold">{title}</h3>
    {children}
    {note && <p className="mt-3 text-xs text-ink-muted">{note}</p>}
  </section>
);
const Sources: React.FC<{ items: Food[] }> = ({ items }) => <>{[...new Set(items.map((i) => i.source_ref).filter(Boolean))].join(' · ')}</>;

/** Exact figures under an assistant answer. They come from the database, never from the AI. */
export const ChatCardView: React.FC<{ card: ChatCard }> = ({ card }) => {
  const { t } = useTranslation();
  switch (card.type) {
    case 'foods': {
      const keys = Object.keys(card.units).filter((k) => card.items.some((i) => i.values[k] != null));
      return (
        <Shell title={t('nutrients.per_100g')} note={<Sources items={card.items} />}>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead><tr className="border-b border-line-strong align-bottom">
                <th className="py-2 pr-3" />
                {card.items.map((i) => <th key={i.name} scope="col" className="min-w-[6rem] py-2 pl-3 text-right font-medium">{ingredientName(i)}</th>)}
              </tr></thead>
              <tbody className="divide-y divide-line">
                {keys.map((k) => {
                  const top = Math.max(...card.items.map((i) => i.values[k] ?? 0));
                  return (
                    <tr key={k}>
                      <th scope="row" className="py-2 pr-3 text-left font-normal text-ink-soft">{t(`nutrients.${k}`)}</th>
                      {card.items.map((i) => <td key={i.name} className={cn('whitespace-nowrap py-2 pl-3 text-right tabular', card.items.length > 1 && top > 0 && i.values[k] === top && 'font-semibold text-leaf-700')}>{fmt.num(i.values[k])} {card.units[k]}</td>)}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Shell>
      );
    }
    case 'top_foods': {
      const top = Math.max(1, ...card.items.map((i) => i.values[card.nutrient]));
      return (
        <Shell title={t('assistant.best_in', { nutrient: t(`nutrients.${card.nutrient}`) })} note={<Sources items={card.items} />}>
          <ul className="space-y-3">
            {card.items.map((i) => (
              <li key={i.name}>
                <div className="flex justify-between gap-3"><span>{ingredientName(i)}</span><span className="shrink-0 font-semibold tabular">{fmt.num(i.values[card.nutrient])} {card.unit}</span></div>
                <div className="mt-1.5 h-1.5 rounded-full bg-paper"><div className="h-full origin-left animate-grow rounded-full" style={{ width: `${(i.values[card.nutrient] / top) * 100}%`, backgroundColor: colorFor(i.category) }} /></div>
              </li>
            ))}
          </ul>
        </Shell>
      );
    }
    case 'needs':
      return (
        <Shell title={t('assistant.per_day')} note={card.source}>
          <dl className="divide-y divide-line">
            {card.rows.map((r) => <div key={r.key} className="flex justify-between py-2"><dt className="text-ink-soft">{r.key === 'vit_d' ? t('nav.vitamin_d') : t(`nutrients.${r.key}`)}</dt><dd className="font-semibold tabular">{fmt.num(r.value)} {r.unit}{r.key === 'vit_d' && ` (${fmt.num(r.value * 40, 0)} IU)`}</dd></div>)}
          </dl>
        </Shell>
      );
    case 'results':
      return (
        <Shell title={<span className="flex flex-wrap items-center gap-2">{t('dashboard.health_title')}<SeverityBadge severity={card.severity as any} /></span>} note={fmt.date(card.date)}>
          <dl className="grid grid-cols-2 gap-x-6 sm:grid-cols-3">
            {card.labs.map((l) => <div key={l.code} className="border-b border-line py-2"><dt className="text-xs text-ink-muted">{t(`labs.${l.code}`)}</dt><dd className="font-semibold tabular">{fmt.num(l.value)} <span className="font-normal text-ink-muted">{l.unit}</span></dd></div>)}
          </dl>
        </Shell>
      );
    case 'recipe':
      return (
        <Shell title={tx(card.name)} note={`${fmt.num(card.serving_g, 0)} g · ${fmt.inr(card.cost_per_serving_inr, 1)} · ${t('pairing.iron')} ${fmt.num(card.iron_mg)} mg · ${t('pairing.vitc')} ${fmt.num(card.vit_c_mg)} mg`}>
          <CompositionBar parts={card.ingredients} serving={card.serving_g} />
        </Shell>
      );
    case 'progress':
      return (
        <Shell title={tx(card.product_name)} note={t('assistant.servings', { done: card.servings_consumed, total: card.total_servings })}>
          <div className="mb-2 flex justify-between"><span>{t('progress.streak', { count: card.streak_days })}</span><span className="tabular">{t('progress.adherence_pct', { pct: card.adherence_pct })}</span></div>
          <Meter value={card.adherence_pct} label={t('progress.adherence')} />
        </Shell>
      );
    default:
      return null;
  }
};
