import React, { useEffect } from 'react';
import { useLocation, useNavigationType } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

/** Longest matching prefix wins. */
const TITLES: [string, string][] = [
  ['/how-it-works', 'nav.how'], ['/anaemia', 'nav.anaemia'], ['/vitamin-d', 'nav.vitamin_d'], ['/about', 'nav.about'], ['/contact', 'nav.contact'],
  ['/disclaimer', 'legal.disclaimer'], ['/privacy', 'legal.privacy'], ['/terms', 'legal.terms'],
  ['/login', 'auth.sign_in'], ['/register', 'auth.create_account'], ['/forgot-password', 'auth.forgot_title'],
  ['/app', 'nav.dashboard'], ['/app/reports', 'nav.reports'], ['/app/plan', 'nav.new_plan'], ['/app/vitamin-d', 'nav.vitamin_d_design'],
  ['/app/products', 'nav.products'], ['/app/progress', 'nav.progress'], ['/app/assistant', 'nav.assistant'], ['/app/learn', 'nav.learn'],
  ['/app/shop', 'nav.shop'], ['/app/cart', 'nav.cart'], ['/app/checkout', 'checkout.title'], ['/app/orders', 'nav.orders'],
  ['/app/profile', 'nav.profile'], ['/app/settings', 'nav.settings'], ['/app/admin', 'nav.admin'],
];

export const titleKey = (path: string): string | undefined =>
  TITLES.filter(([p]) => path === p || path.startsWith(`${p}/`)).sort((a, b) => b[0].length - a[0].length)[0]?.[1];

/** Sets the browser-tab title for each page, and starts a newly opened page at the top (Back keeps its position). */
export const RouteEffects: React.FC = () => {
  const { pathname } = useLocation();
  const action = useNavigationType();
  const { t, i18n } = useTranslation();
  useEffect(() => {
    if (action !== 'POP') window.scrollTo(0, 0);
  }, [pathname]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const key = titleKey(pathname);
    document.title = key ? `${t(key)} · NutriAI` : 'NutriAI';
  }, [pathname, i18n.language, t]);
  return null;
};
