import React, { useId } from 'react';
import { cn } from '../../lib/format';

const control = 'w-full rounded-xl border border-line-strong bg-white px-3.5 text-[15px] text-ink placeholder:text-ink-faint focus:border-leaf-500 focus:outline-none focus:ring-2 focus:ring-leaf-100 disabled:bg-paper aria-[invalid=true]:border-danger-500';

interface FieldProps { label: React.ReactNode; hint?: React.ReactNode; error?: React.ReactNode; className?: string; children: (id: string, describedBy?: string) => React.ReactNode }

export const Field: React.FC<FieldProps> = ({ label, hint, error, className, children }) => {
  const id = useId();
  const descId = hint || error ? `${id}-desc` : undefined;
  return (
    <div className={cn('space-y-1.5', className)}>
      <label htmlFor={id} className="block text-sm font-medium text-ink">{label}</label>
      {children(id, descId)}
      {(error || hint) && <p id={descId} className={cn('text-xs', error ? 'text-danger-500' : 'text-ink-muted')}>{error || hint}</p>}
    </div>
  );
};

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement> & { suffix?: string }>(
  ({ className, suffix, ...rest }, ref) => (
    <div className="relative">
      <input ref={ref} className={cn(control, 'h-11', suffix && 'pr-16', className)} {...rest} />
      {suffix && <span className="pointer-events-none absolute right-3.5 top-1/2 -translate-y-1/2 text-sm text-ink-muted">{suffix}</span>}
    </div>
  ),
);
Input.displayName = 'Input';

export const Select = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(({ className, ...rest }, ref) => (
  <select ref={ref} className={cn(control, 'h-11 appearance-none bg-[url("data:image/svg+xml,%3csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 20 20%27 fill=%27%23717889%27%3e%3cpath d=%27M5.5 7.5l4.5 4.5 4.5-4.5%27 stroke=%27%23717889%27 stroke-width=%271.6%27 fill=%27none%27/%3e%3c/svg%3e")] bg-[length:18px] bg-[right_0.75rem_center] bg-no-repeat pr-10', className)} {...rest} />
));
Select.displayName = 'Select';

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(({ className, ...rest }, ref) => (
  <textarea ref={ref} className={cn(control, 'min-h-[110px] py-2.5', className)} {...rest} />
));
Textarea.displayName = 'Textarea';

/** Pill-style multi/single choice. */
export const Choice: React.FC<{ selected: boolean; onClick: () => void; children: React.ReactNode; tone?: 'leaf' | 'danger'; className?: string; ariaLabel?: string }> = ({ selected, onClick, children, tone = 'leaf', className, ariaLabel }) => (
  <button
    type="button"
    aria-pressed={selected}
    aria-label={ariaLabel}
    onClick={onClick}
    className={cn(
      'rounded-xl border px-3.5 py-2 text-left text-sm transition-colors',
      selected
        ? tone === 'danger' ? 'border-danger-500 bg-danger-50 text-danger-700' : 'border-leaf-500 bg-leaf-50 text-leaf-800'
        : 'border-line-strong bg-white text-ink-soft hover:border-ink-faint',
      className,
    )}
  >
    {children}
  </button>
);

export const Checkbox: React.FC<{ checked: boolean; onChange: (v: boolean) => void; children: React.ReactNode; id?: string }> = ({ checked, onChange, children, id }) => (
  <label className="flex cursor-pointer items-start gap-3 text-sm text-ink-soft">
    <input id={id} type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="mt-0.5 h-4 w-4 shrink-0 rounded border-line-strong accent-leaf-700" />
    <span>{children}</span>
  </label>
);
