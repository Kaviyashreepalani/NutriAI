import React from 'react';
import { AlertTriangle, CheckCircle2, Info, OctagonAlert, Loader2 } from 'lucide-react';
import { cn } from '../../lib/format';

type Tone = 'info' | 'success' | 'caution' | 'danger' | 'neutral';
const toneStyle: Record<Tone, string> = {
  info: 'border-leaf-200 bg-leaf-50 text-leaf-900',
  success: 'border-leaf-200 bg-leaf-50 text-leaf-900',
  caution: 'border-caution-100 bg-caution-50 text-caution-700',
  danger: 'border-danger-100 bg-danger-50 text-danger-700',
  neutral: 'border-line bg-paper text-ink-soft',
};
const toneIcon: Record<Tone, React.ElementType> = { info: Info, success: CheckCircle2, caution: AlertTriangle, danger: OctagonAlert, neutral: Info };

export const Alert: React.FC<{ tone?: Tone; title?: React.ReactNode; children?: React.ReactNode; className?: string; action?: React.ReactNode }> = ({ tone = 'info', title, children, className, action }) => {
  const Icon = toneIcon[tone];
  return (
    <div role={tone === 'danger' ? 'alert' : 'status'} className={cn('flex gap-3 rounded-xl border p-4 text-sm', toneStyle[tone], className)}>
      <Icon className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={cn(title && 'mt-1', 'leading-6')}>{children}</div>}
        {action && <div className="mt-3">{action}</div>}
      </div>
    </div>
  );
};

export const Badge: React.FC<{ tone?: Tone | 'haem' | 'amla'; children: React.ReactNode; className?: string }> = ({ tone = 'neutral', children, className }) => {
  const styles: Record<string, string> = {
    neutral: 'bg-paper text-ink-soft border-line', info: 'bg-leaf-50 text-leaf-800 border-leaf-100', success: 'bg-leaf-50 text-leaf-800 border-leaf-100',
    caution: 'bg-caution-50 text-caution-700 border-caution-100', danger: 'bg-danger-50 text-danger-700 border-danger-100',
    haem: 'bg-haem-50 text-haem-700 border-haem-100', amla: 'bg-amla-50 text-amla-600 border-amla-100',
  };
  return <span className={cn('inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium', styles[tone], className)}>{children}</span>;
};

export const Skeleton: React.FC<{ className?: string }> = ({ className }) => <div className={cn('animate-pulse rounded-lg bg-line/70', className)} aria-hidden />;

export const PageLoader: React.FC = () => (
  <div className="space-y-4" aria-busy="true" aria-live="polite">
    <Skeleton className="h-8 w-64" />
    <Skeleton className="h-4 w-96 max-w-full" />
    <div className="grid gap-4 pt-4 md:grid-cols-3">
      <Skeleton className="h-36" />
      <Skeleton className="h-36" />
      <Skeleton className="h-36" />
    </div>
  </div>
);

export const Spinner: React.FC<{ label?: string }> = ({ label }) => (
  <div className="flex items-center justify-center gap-2 py-10 text-sm text-ink-muted"><Loader2 className="h-5 w-5 animate-spin" aria-hidden />{label}</div>
);

export const EmptyState: React.FC<{ icon?: React.ElementType; title: React.ReactNode; children?: React.ReactNode; action?: React.ReactNode }> = ({ icon: Icon = Info, title, children, action }) => (
  <div className="flex flex-col items-center rounded-2xl border border-dashed border-line-strong bg-white px-6 py-12 text-center">
    <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-leaf-50 text-leaf-700"><Icon className="h-6 w-6" aria-hidden /></div>
    <h3 className="text-base font-semibold">{title}</h3>
    {children && <p className="mt-1 max-w-md text-sm text-ink-muted">{children}</p>}
    {action && <div className="mt-5">{action}</div>}
  </div>
);

export const Meter: React.FC<{ value: number; max?: number; tone?: 'leaf' | 'haem' | 'amla'; label?: string; className?: string }> = ({ value, max = 100, tone = 'leaf', label, className }) => {
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  const color = { leaf: 'bg-leaf-500', haem: 'bg-haem-500', amla: 'bg-amla-500' }[tone];
  return (
    <div className={cn('h-2 w-full overflow-hidden rounded-full bg-line', className)} role="progressbar" aria-valuenow={Math.round(value)} aria-valuemin={0} aria-valuemax={max} aria-label={label}>
      <div className={cn('h-full origin-left rounded-full animate-grow', color)} style={{ width: `${pct}%` }} />
    </div>
  );
};
