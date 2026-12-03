import React from 'react';
import { Link } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { cn } from '../../lib/format';

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'quiet';
type Size = 'sm' | 'md' | 'lg';

const base = 'inline-flex items-center justify-center gap-2 font-semibold rounded-xl transition-colors disabled:opacity-50 disabled:cursor-not-allowed select-none whitespace-nowrap';
const variants: Record<Variant, string> = {
  primary: 'bg-leaf-700 text-white hover:bg-leaf-800 active:bg-leaf-900',
  secondary: 'bg-white text-ink border border-line-strong hover:border-ink-faint hover:bg-paper',
  ghost: 'text-leaf-700 hover:bg-leaf-50',
  quiet: 'text-ink-soft hover:text-ink hover:bg-paper',
  danger: 'bg-danger-500 text-white hover:bg-danger-700',
};
const sizes: Record<Size, string> = { sm: 'h-9 px-3 text-sm', md: 'h-11 px-4 text-sm', lg: 'h-12 px-6 text-base' };

interface Common { variant?: Variant; size?: Size; loading?: boolean; icon?: React.ReactNode; className?: string; children?: React.ReactNode }

export const Button = React.forwardRef<HTMLButtonElement, Common & React.ButtonHTMLAttributes<HTMLButtonElement>>(
  ({ variant = 'primary', size = 'md', loading, icon, className, children, disabled, ...rest }, ref) => (
    <button ref={ref} className={cn(base, variants[variant], sizes[size], className)} disabled={disabled || loading} {...rest}>
      {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : icon}
      {children}
    </button>
  ),
);
Button.displayName = 'Button';

export const ButtonLink: React.FC<Common & { to: string }> = ({ to, variant = 'primary', size = 'md', icon, className, children }) => (
  <Link to={to} className={cn(base, variants[variant], sizes[size], className)}>
    {icon}
    {children}
  </Link>
);
