import React from 'react';
import { useTranslation } from 'react-i18next';
import { fmt } from '../../lib/format';

/** Iron (berry) and vitamin C (amla) side by side, with the vitamin C : iron molar ratio against the 2:1 goal. */
export const PairingMeter: React.FC<{ iron: number; ironMin?: number; ironMax?: number; vitC: number; ratio?: number; absorbable?: number | null; absorptionPct?: number }> = ({ iron, ironMin, ironMax, vitC, ratio, absorbable, absorptionPct }) => {
  const { t } = useTranslation();
  const ironPct = ironMax ? Math.min(100, (iron / ironMax) * 100) : 60;
  const ratioPct = ratio != null ? Math.min(100, (ratio / 4) * 100) : 0;
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <div>
        <p className="text-sm text-ink-muted">{t('pairing.iron')}</p>
        <p className="font-display text-3xl font-semibold text-haem-600 tabular">{fmt.num(iron)}<span className="ml-1 text-base font-medium">mg</span></p>
        <div className="relative mt-2 h-2 rounded-full bg-haem-50">
          {ironMin != null && ironMax != null && (
            <div className="absolute inset-y-0 rounded-full bg-haem-100" style={{ left: `${(ironMin / ironMax) * 100}%`, right: 0 }} />
          )}
          <div className="absolute inset-y-0 left-0 rounded-full bg-haem-500 animate-grow origin-left" style={{ width: `${ironPct}%` }} />
        </div>
        {ironMin != null && ironMax != null && <p className="mt-1 text-xs text-ink-muted">{t('pairing.target', { min: fmt.num(ironMin), max: fmt.num(ironMax) })}</p>}
      </div>
      <div>
        <p className="text-sm text-ink-muted">{t('pairing.vitc')}</p>
        <p className="font-display text-3xl font-semibold text-amla-600 tabular">{fmt.num(vitC, 0)}<span className="ml-1 text-base font-medium">mg</span></p>
        <div className="relative mt-2 h-2 rounded-full bg-amla-50">
          <div className="absolute inset-y-0 left-0 rounded-full bg-amla-500 animate-grow origin-left" style={{ width: `${ratioPct}%` }} />
          <div className="absolute -top-1 bottom-[-4px] w-0.5 bg-ink/50" style={{ left: '50%' }} aria-hidden />
        </div>
        {ratio != null && <p className="mt-1 text-xs text-ink-muted">{t('pairing.ratio', { ratio: fmt.num(ratio) })}</p>}
      </div>
      <div className="rounded-xl bg-paper p-3">
        <p className="text-sm text-ink-muted">{t('pairing.absorbable')}</p>
        <p className="font-display text-2xl font-semibold tabular">{absorbable != null ? `${fmt.num(absorbable, 2)} mg` : '–'}</p>
        {absorptionPct != null && <p className="mt-1 text-xs text-ink-muted">{t('pairing.absorbable_hint', { pct: fmt.num(absorptionPct) })}</p>}
      </div>
    </div>
  );
};
