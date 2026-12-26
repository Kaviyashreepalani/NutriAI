import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Menu, X } from 'lucide-react';
import { Logo } from '../domain/Logo';
import { LanguageSelector } from '../domain/LanguageSelector';
import { ButtonLink } from '../ui/Button';
import { useAuth } from '../../lib/auth';
import { cn } from '../../lib/format';

export const PublicLayout: React.FC = () => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 520);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);
  // The home page opens with its own sign-up button, so the header's appears once that one has scrolled away.
  const showSignUp = pathname !== '/' || scrolled;
  const links = [
    { to: '/how-it-works', label: t('nav.how') },
    { to: '/anaemia', label: t('nav.anaemia') },
    { to: '/vitamin-d', label: t('nav.vitamin_d') },
    { to: '/about', label: t('nav.about') },
    { to: '/contact', label: t('nav.contact') },
  ];
  return (
    <div className="flex min-h-screen flex-col bg-paper">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-3 focus:py-2">{t('common.skip')}</a>
      <header className="sticky top-0 z-40 border-b border-line bg-white/90 backdrop-blur">
        <div className="page flex h-16 items-center gap-6 px-4 sm:px-6">
          <Logo />
          <nav className="hidden flex-1 items-center gap-1 md:flex" aria-label={t('nav.main')}>
            {links.map((l) => (
              <NavLink key={l.to} to={l.to} className={({ isActive }) => cn('rounded-lg px-3 py-2 text-sm', isActive ? 'font-semibold text-leaf-800' : 'text-ink-soft hover:text-ink')}>{l.label}</NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <LanguageSelector className="hidden sm:inline-flex" />
            {user ? (
              <ButtonLink to="/app" size="sm">{t('nav.open_app')}</ButtonLink>
            ) : (
              <>
                <ButtonLink to="/login" size="sm" variant="quiet" className="hidden sm:inline-flex">{t('auth.sign_in')}</ButtonLink>
                {showSignUp && <ButtonLink to="/register" size="sm">{t('auth.get_started')}</ButtonLink>}
              </>
            )}
            <button className="rounded-lg p-2 md:hidden" onClick={() => setOpen(!open)} aria-expanded={open} aria-label={t('nav.menu')}>
              {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>
        {open && (
          <nav className="border-t border-line bg-white px-4 py-3 md:hidden" aria-label={t('nav.main')}>
            {links.map((l) => <Link key={l.to} to={l.to} onClick={() => setOpen(false)} className="block rounded-lg px-3 py-2.5 text-ink-soft">{l.label}</Link>)}
            {!user && <Link to="/login" onClick={() => setOpen(false)} className="block rounded-lg px-3 py-2.5 text-ink-soft">{t('auth.sign_in')}</Link>}
            <LanguageSelector className="mt-2" />
          </nav>
        )}
      </header>
      <main id="main" className="flex-1"><Outlet /></main>
      <footer className="border-t border-line bg-white">
        <div className="page grid gap-8 px-4 py-10 sm:px-6 md:grid-cols-[1.4fr_1fr_1fr]">
          <div>
            <Logo />
            <p className="mt-3 max-w-sm text-sm text-ink-muted">{t('footer.about')}</p>
          </div>
          <div>
            <h2 className="text-sm font-semibold">{t('footer.product')}</h2>
            <ul className="mt-3 space-y-2 text-sm text-ink-soft">
              <li><Link to="/how-it-works" className="hover:text-ink">{t('nav.how')}</Link></li>
              <li><Link to="/anaemia" className="hover:text-ink">{t('nav.anaemia')}</Link></li>
              <li><Link to="/vitamin-d" className="hover:text-ink">{t('nav.vitamin_d')}</Link></li>
              <li><Link to="/about" className="hover:text-ink">{t('nav.about')}</Link></li>
            </ul>
          </div>
          <div>
            <h2 className="text-sm font-semibold">{t('footer.legal')}</h2>
            <ul className="mt-3 space-y-2 text-sm text-ink-soft">
              <li><Link to="/disclaimer" className="hover:text-ink">{t('legal.disclaimer')}</Link></li>
              <li><Link to="/privacy" className="hover:text-ink">{t('legal.privacy')}</Link></li>
              <li><Link to="/terms" className="hover:text-ink">{t('legal.terms')}</Link></li>
            </ul>
          </div>
        </div>
        <div className="border-t border-line">
          <p className="page px-4 py-4 text-xs text-ink-muted sm:px-6">{t('footer.notice')}</p>
        </div>
      </footer>
    </div>
  );
};
