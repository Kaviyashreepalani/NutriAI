import React from 'react';
import { useTranslation } from 'react-i18next';
import { fmt, ingredientName } from '../../lib/format';
import { colorFor } from './composition';

export interface Part { name: string; local_names?: Record<string, string>; grams_per_serving: number; category: string; iron_mg?: number; vit_c_mg?: number }

/** NutriAI's signature visual: the recipe as a single stacked bar of grams per ingredient. */
export const CompositionBar: React.FC<{ parts: Part[]; serving: number; compact?: boolean; showLegend?: boolean }> = ({ parts, serving, compact, showLegend = true }) => {
  const { t } = useTranslation();
  const sorted = [...parts].sort((a, b) => b.grams_per_serving - a.grams_per_serving);
  return (
    <figure aria-label={t('composition.aria', { grams: serving })}>
      <div className={compact ? 'flex h-3 w-full overflow-hidden rounded-full' : 'flex h-11 w-full overflow-hidden rounded-xl'}>
        {sorted.map((p, i) => (
          <div
            key={p.name}
            className="relative h-full origin-left animate-grow border-r border-white/70 last:border-r-0"
            style={{ width: `${(p.grams_per_serving / serving) * 100}%`, backgroundColor: colorFor(p.category), animationDelay: `${i * 60}ms` }}
            title={`${ingredientName(p)} · ${fmt.num(p.grams_per_serving)} g`}
          >
            {!compact && p.grams_per_serving / serving > 0.12 && (
              <span className="absolute inset-0 flex items-center px-2 text-xs font-semibold text-white/95 tabular">{fmt.num(p.grams_per_serving)} g</span>
            )}
          </div>
        ))}
      </div>
      {showLegend && (
        <figcaption className={compact ? 'mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-ink-muted' : 'mt-3 grid grid-cols-1 gap-x-6 gap-y-1.5 text-sm sm:grid-cols-2'}>
          {sorted.map((p) => (
            <span key={p.name} className="flex min-w-0 items-center gap-2">
              <span className="h-2.5 w-2.5 shrink-0 rounded-sm" style={{ backgroundColor: colorFor(p.category) }} />
              <span className="truncate text-ink-soft">{ingredientName(p)}</span>
              {!compact && <span className="ml-auto shrink-0 text-ink-muted tabular">{fmt.num(p.grams_per_serving)} g</span>}
            </span>
          ))}
        </figcaption>
      )}
    </figure>
  );
};
