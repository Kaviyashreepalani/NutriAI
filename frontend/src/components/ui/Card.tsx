import React from 'react';

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  hover?: boolean;
  variant?: 'default' | 'subtle' | 'forest' | 'bordered';
}

export const Card: React.FC<CardProps> = ({
  children,
  hover = false,
  variant = 'default',
  className = '',
  ...props
}) => {
  const variantStyles = {
    default: 'bg-white border border-slate-200/80 shadow-card text-charcoal-900',
    subtle: 'bg-background-subtle border border-slate-200/60 text-charcoal-900',
    forest: 'bg-gradient-to-br from-primary-800 to-primary-950 text-white border border-primary-700/50 shadow-soft',
    bordered: 'bg-white border-2 border-primary-100 shadow-none text-charcoal-900',
  }[variant];

  return (
    <div
      className={`rounded-2xl transition-all duration-200 ${variantStyles} ${
        hover ? 'hover:shadow-soft hover:border-primary-200/80 hover:-translate-y-0.5 cursor-pointer' : ''
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  );
};
