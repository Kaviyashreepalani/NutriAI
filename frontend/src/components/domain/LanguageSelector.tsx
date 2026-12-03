import React from 'react';
import { useTranslation } from 'react-i18next';
import { Languages } from 'lucide-react';
import { LANGUAGES } from '../../lib/i18n';
import { api } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { cn } from '../../lib/format';

export const LanguageSelector: React.FC<{ className?: string }> = ({ className }) => {
  const { i18n, t } = useTranslation();
  const { user } = useAuth();
  const change = (code: string) => {
    i18n.changeLanguage(code);
    if (user) api.patch('/profile', { preferred_language: code }).catch(() => {});
  };
  return (
    <label className={cn('relative inline-flex items-center', className)}>
      <span className="sr-only">{t('common.language')}</span>
      <Languages className="pointer-events-none absolute left-2.5 h-4 w-4 text-ink-muted" aria-hidden />
      <select value={i18n.language?.slice(0, 2)} onChange={(e) => change(e.target.value)}
        className="h-9 appearance-none rounded-lg border border-line bg-white pl-8 pr-3 text-sm text-ink-soft hover:border-line-strong focus:outline-none">
        {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
      </select>
    </label>
  );
};
