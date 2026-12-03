import i18n from './i18n';
import type { Localized } from './types';

/** Pick the current language from a {en, ta, hi, ...} object, falling back to English. */
export function tx(obj: Localized | null | undefined, fallback = ''): string {
  if (!obj) return fallback;
  const lang = i18n.language?.slice(0, 2) || 'en';
  return obj[lang] || obj.en || Object.values(obj).find((v) => typeof v === 'string') || fallback;
}

const LOCALE: Record<string, string> = { en: 'en-IN', ta: 'ta-IN', hi: 'hi-IN', te: 'te-IN', ml: 'ml-IN' };
const loc = () => LOCALE[i18n.language?.slice(0, 2)] || 'en-IN';

export const fmt = {
  num: (n: number | null | undefined, digits = 1) =>
    n == null || Number.isNaN(n) ? '–' : new Intl.NumberFormat(loc(), { maximumFractionDigits: digits }).format(n),
  inr: (n: number | null | undefined, digits = 0) =>
    n == null ? '–' : new Intl.NumberFormat(loc(), { style: 'currency', currency: 'INR', maximumFractionDigits: digits, minimumFractionDigits: digits }).format(n),
  date: (iso: string | null | undefined) =>
    iso ? new Intl.DateTimeFormat(loc(), { day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(iso)) : '–',
  shortDate: (iso: string) => new Intl.DateTimeFormat(loc(), { day: 'numeric', month: 'short' }).format(new Date(iso)),
  weekday: (iso: string) => new Intl.DateTimeFormat(loc(), { weekday: 'narrow' }).format(new Date(iso)),
};

export function ingredientName(ing: { name: string; local_names?: Localized }): string {
  const lang = i18n.language?.slice(0, 2) || 'en';
  if (lang !== 'en' && ing.local_names?.[lang]) return String(ing.local_names[lang]);
  return ing.name;
}

export function cn(...parts: (string | number | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(' ');
}
