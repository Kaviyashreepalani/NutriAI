import React from 'react';
import { cn } from '../../lib/format';

export const Tabs: React.FC<{ tabs: { id: string; label: React.ReactNode; count?: number }[]; value: string; onChange: (id: string) => void; className?: string }> = ({ tabs, value, onChange, className }) => (
  <div role="tablist" className={cn('flex gap-1 overflow-x-auto border-b border-line', className)}>
    {tabs.map((t) => (
      <button key={t.id} role="tab" aria-selected={value === t.id} onClick={() => onChange(t.id)}
        className={cn('-mb-px flex shrink-0 items-center gap-2 border-b-2 px-3 py-2.5 text-sm font-medium transition-colors',
          value === t.id ? 'border-leaf-700 text-leaf-800' : 'border-transparent text-ink-muted hover:text-ink')}>
        {t.label}
        {t.count != null && <span className="rounded-full bg-paper px-1.5 text-xs text-ink-muted">{t.count}</span>}
      </button>
    ))}
  </div>
);
