import React from 'react';
import { useTranslation } from 'react-i18next';
import type { FormulationCard } from '../../lib/types';
import { fmt, tx } from '../../lib/format';
import { Badge } from '../ui/Feedback';

export const StrategyBadge: React.FC<{ strategy: string | null }> = ({ strategy }) => {
  const { t } = useTranslation();
  if (!strategy) return null;
  const tone = { balanced: 'info', budget: 'neutral', absorption: 'amla' }[strategy] as any;
  return <Badge tone={tone}>{t(`strategy.${strategy}`)}</Badge>;
};

export const ProductSummary: React.FC<{ f: FormulationCard; footer?: React.ReactNode }> = ({ f, footer }) => {
  const { t } = useTranslation();
  return (
    <div className="flex h-full flex-col">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs text-ink-muted">{tx(f.format.name)} · {fmt.num(f.serving_size_g, 0)} g</p>
          <h3 className="mt-0.5 font-display text-lg font-semibold leading-snug">{tx(f.name)}</h3>
        </div>
        <StrategyBadge strategy={f.strategy} />
      </div>
      <dl className="mt-4 grid grid-cols-3 gap-2 text-sm">
        <div><dt className="text-xs text-ink-muted">{t('pairing.iron')}</dt><dd className="font-semibold text-haem-600 tabular">{fmt.num(f.iron_mg)} mg</dd></div>
        <div><dt className="text-xs text-ink-muted">{t('pairing.vitc')}</dt><dd className="font-semibold text-amla-600 tabular">{fmt.num(f.vit_c_mg, 0)} mg</dd></div>
        <div><dt className="text-xs text-ink-muted">{t('product.per_serving')}</dt><dd className="font-semibold tabular">{fmt.inr(f.cost_per_serving_inr, 1)}</dd></div>
      </dl>
      {footer && <div className="mt-auto pt-4">{footer}</div>}
    </div>
  );
};
