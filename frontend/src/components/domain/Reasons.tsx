import React from 'react';
import { useTranslation } from 'react-i18next';
import { Check, Info } from 'lucide-react';
import type { Reason } from '../../lib/types';
import { fmt } from '../../lib/format';

export const ReasonList: React.FC<{ reasons: Reason[] }> = ({ reasons }) => {
  const { t } = useTranslation();
  return (
    <ul className="space-y-2.5">
      {reasons.map((r, i) => {
        const p = { ...r.params };
        for (const k of Object.keys(p)) if (typeof p[k] === 'number') p[k] = fmt.num(p[k], 2);
        if (Array.isArray(p.allergens)) p.allergens = p.allergens.map((a: string) => t(`allergens.${a}`)).join(', ');
        if (p.diet) p.diet = t(`diets.${p.diet}`);
        if (p.goal) p.goal = t(`goals.${p.goal}`);
        const soft = r.code === 'SOFT_GOAL_SHORT' || r.code === 'HIGH_PHYTATE' || r.code === 'IRON_DAMPENED';
        return (
          <li key={i} className="flex gap-2.5 text-sm text-ink-soft">
            {soft ? <Info className="mt-0.5 h-4 w-4 shrink-0 text-caution-500" aria-hidden /> : <Check className="mt-0.5 h-4 w-4 shrink-0 text-leaf-600" aria-hidden />}
            <span>{String(t(`reasons.${r.code}`, p))}</span>
          </li>
        );
      })}
    </ul>
  );
};
