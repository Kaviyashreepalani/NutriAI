import React from 'react';
import { cn } from '../../lib/format';

export const Card: React.FC<React.HTMLAttributes<HTMLDivElement> & { padded?: boolean }> = ({ className, padded = true, ...rest }) => (
  <div className={cn('rounded-2xl border border-line bg-white shadow-[0_1px_2px_rgb(30_35_48/0.04)]', padded && 'p-5 sm:p-6', className)} {...rest} />
);

export const SectionTitle: React.FC<{ title: React.ReactNode; action?: React.ReactNode; hint?: React.ReactNode; className?: string }> = ({ title, action, hint, className }) => (
  <div className={cn('mb-4 flex items-end justify-between gap-4', className)}>
    <div>
      <h2 className="text-lg font-semibold">{title}</h2>
      {hint && <p className="mt-0.5 text-sm text-ink-muted">{hint}</p>}
    </div>
    {action}
  </div>
);
