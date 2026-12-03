import React from 'react';

export const PageHeader: React.FC<{ title: React.ReactNode; description?: React.ReactNode; actions?: React.ReactNode; back?: React.ReactNode }> = ({ title, description, actions, back }) => (
  <header className="mb-6 sm:mb-8">
    {back && <div className="mb-3">{back}</div>}
    <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="max-w-2xl">
        <h1 className="text-2xl font-bold sm:text-[1.9rem] sm:leading-tight">{title}</h1>
        {description && <p className="mt-1.5 text-ink-soft">{description}</p>}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap gap-2">{actions}</div>}
    </div>
  </header>
);
