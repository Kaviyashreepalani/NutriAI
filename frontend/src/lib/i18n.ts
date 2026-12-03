import i18n from 'i18next';
import LanguageDetector from 'i18next-browser-languagedetector';
import { initReactI18next } from 'react-i18next';
import en from '../locales/en.json';
import hi from '../locales/hi.json';
import ml from '../locales/ml.json';
import ta from '../locales/ta.json';
import te from '../locales/te.json';

export const LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'ta', label: 'தமிழ்' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'te', label: 'తెలుగు' },
  { code: 'ml', label: 'മലയാളം' },
] as const;

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: { en: { translation: en }, ta: { translation: ta }, hi: { translation: hi }, te: { translation: te }, ml: { translation: ml } },
    fallbackLng: 'en',
    supportedLngs: ['en', 'ta', 'hi', 'te', 'ml'],
    nonExplicitSupportedLngs: true,
    detection: { order: ['localStorage', 'navigator'], lookupLocalStorage: 'nutriai_lang', caches: ['localStorage'] },
    interpolation: { escapeValue: false },
    returnNull: false,
  });

const applyLang = (lng: string) => {
  document.documentElement.lang = lng.slice(0, 2);
};
applyLang(i18n.language || 'en');
i18n.on('languageChanged', applyLang);

export default i18n;
