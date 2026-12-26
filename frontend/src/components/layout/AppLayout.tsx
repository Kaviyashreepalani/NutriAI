import React, { useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import {
  LayoutDashboard, FileHeart, Sparkles, Package, LineChart, MessageCircle, BookOpen, ShoppingBag, ShoppingCart,
  Receipt, UserRound, Settings, ShieldCheck, Sun, LogOut, Menu, X, Plus,
} from 'lucide-react';
import { Logo } from '../domain/Logo';
import { LanguageSelector } from '../domain/LanguageSelector';
import { useAuth } from '../../lib/auth';
import { api } from '../../lib/api';
import type { CartView } from '../../lib/types';
import { PageBoundary } from '../ui/PageBoundary';
import { cn } from '../../lib/format';

interface Item { to: string; label: string; icon: React.ElementType; end?: boolean; badge?: number }

export const AppLayout: React.FC = () => {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [drawer, setDrawer] = useState(false);
  const cart = useQuery({ queryKey: ['cart'], queryFn: async () => (await api.get<CartView>('/cart')).data, staleTime: 30_000 });

  React.useEffect(() => setDrawer(false), [location.pathname]);
  React.useEffect(() => {
    if (!drawer) return undefined;
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setDrawer(false);
    window.addEventListener('keydown', onKey);
    document.body.style.overflow = 'hidden';
    return () => { window.removeEventListener('keydown', onKey); document.body.style.overflow = ''; };
  }, [drawer]);

  const groups: { title: string; items: Item[] }[] = [
    { title: t('nav.group.overview'), items: [{ to: '/app', label: t('nav.dashboard'), icon: LayoutDashboard, end: true }] },
    { title: t('nav.group.check'), items: [{ to: '/app/reports', label: t('nav.reports'), icon: FileHeart }] },
    { title: t('nav.group.create'), items: [
      { to: '/app/plan/new', label: t('nav.new_plan'), icon: Sparkles },
      { to: '/app/vitamin-d', label: t('nav.vitamin_d_design'), icon: Sun },
      { to: '/app/products', label: t('nav.products'), icon: Package },
    ] },
    { title: t('nav.group.follow'), items: [{ to: '/app/progress', label: t('nav.progress'), icon: LineChart }] },
    { title: t('nav.group.learn'), items: [
      { to: '/app/assistant', label: t('nav.assistant'), icon: MessageCircle },
      { to: '/app/learn', label: t('nav.learn'), icon: BookOpen },
    ] },
    { title: t('nav.group.shop'), items: [
      { to: '/app/shop', label: t('nav.shop'), icon: ShoppingBag },
      { to: '/app/orders', label: t('nav.orders'), icon: Receipt },
    ] },
    { title: t('nav.group.account'), items: [
      { to: '/app/profile', label: t('nav.profile'), icon: UserRound },
      { to: '/app/settings', label: t('nav.settings'), icon: Settings },
      ...(user && user.role !== 'user' ? [{ to: '/app/admin', label: t('nav.admin'), icon: ShieldCheck }] : []),
    ] },
  ];

  const signOut = () => {
    logout();
    navigate('/');
  };

  const nav = (
    <nav aria-label={t('nav.app')} className="flex-1 space-y-3.5 overflow-y-auto px-3 py-3">
      {groups.map((g) => (
        <div key={g.title}>
          <p className="px-3 pb-1 text-xs font-medium text-leaf-200/70">{g.title}</p>
          {g.items.map((it) => (
            <NavLink key={it.to} to={it.to} end={it.end}
              className={({ isActive }) => cn('flex items-center gap-3 rounded-xl px-3 py-[7px] text-sm transition-colors',
                isActive ? 'bg-white/[0.12] font-semibold text-white' : 'text-leaf-100 hover:bg-white/[0.06] hover:text-white')}>
              <it.icon className="h-[18px] w-[18px]" aria-hidden />
              <span className="flex-1">{it.label}</span>
              {!!it.badge && <span className="rounded-full bg-leaf-700 px-1.5 text-xs font-semibold text-white">{it.badge}</span>}
            </NavLink>
          ))}
        </div>
      ))}
    </nav>
  );

  const userBox = (
    <div className="border-t border-white/10 p-3">
      <div className="flex items-center gap-3 rounded-xl px-2 py-2">
        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-leaf-100 font-semibold text-leaf-800">{user?.full_name?.[0] ?? '?'}</div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-white">{user?.full_name}</p>
          <p className="truncate text-xs text-leaf-200">{user?.email}</p>
        </div>
        <button onClick={signOut} className="rounded-lg p-2 text-leaf-200 hover:bg-white/10 hover:text-white" aria-label={t('auth.sign_out')} title={t('auth.sign_out')}>
          <LogOut className="h-4 w-4" />
        </button>
      </div>
    </div>
  );

  const bottom: Item[] = [
    { to: '/app', label: t('nav.home_short'), icon: LayoutDashboard, end: true },
    { to: '/app/reports', label: t('nav.reports_short'), icon: FileHeart },
    { to: '/app/plan/new', label: t('nav.new_short'), icon: Plus },
    { to: '/app/progress', label: t('nav.progress_short'), icon: LineChart },
    { to: '/app/assistant', label: t('nav.ask_short'), icon: MessageCircle },
  ];

  return (
    <div className="min-h-screen bg-paper lg:pl-64">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-3 focus:py-2">{t('common.skip')}</a>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col bg-leaf-900 lg:flex">
        <div className="flex h-16 items-center px-5"><Logo to="/app" light /></div>
        {nav}
        {userBox}
      </aside>

      {drawer && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true">
          <div className="absolute inset-0 bg-ink/40 animate-fade" onClick={() => setDrawer(false)} />
          <aside className="absolute inset-y-0 left-0 flex w-72 flex-col bg-leaf-900 animate-fade">
            <div className="flex h-16 items-center justify-between px-5">
              <Logo to="/app" light />
              <button onClick={() => setDrawer(false)} className="rounded-lg p-2 text-white" aria-label={t('common.close')}><X className="h-5 w-5" /></button>
            </div>
            {nav}
            {userBox}
          </aside>
        </div>
      )}

      <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-line bg-white/90 px-4 backdrop-blur sm:px-6">
        <button className="rounded-lg p-2 lg:hidden" onClick={() => setDrawer(true)} aria-label={t('nav.menu')}><Menu className="h-5 w-5" /></button>
        <div className="lg:hidden"><Logo to="/app" /></div>
        <div className="ml-auto flex items-center gap-2">
          <LanguageSelector />
          <NavLink to="/app/cart" className="relative rounded-lg p-2 text-ink-soft hover:bg-paper" aria-label={t('nav.cart')}>
            <ShoppingCart className="h-5 w-5" />
            {!!cart.data?.count && <span className="absolute -right-0.5 -top-0.5 min-w-[18px] rounded-full bg-leaf-700 px-1 text-center text-[11px] font-semibold leading-[18px] text-white">{cart.data.count}</span>}
          </NavLink>
        </div>
      </header>

      <main id="main" className="px-4 pb-28 pt-6 sm:px-6 lg:px-10 lg:pb-12 lg:pt-8">
        <div className="page"><PageBoundary page={location.pathname}><Outlet /></PageBoundary></div>
      </main>

      <nav className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line bg-white pb-[env(safe-area-inset-bottom)] lg:hidden" aria-label={t('nav.app')}>
        {bottom.map((it) => (
          <NavLink key={it.to} to={it.to} end={it.end}
            className={({ isActive }) => cn('flex flex-col items-center gap-0.5 py-2 text-[11px]', isActive ? 'font-semibold text-leaf-800' : 'text-ink-muted')}>
            {it.to === '/app/plan/new'
              ? <span className="-mt-5 flex h-11 w-11 items-center justify-center rounded-full bg-leaf-700 text-white shadow-pop"><it.icon className="h-5 w-5" /></span>
              : <it.icon className="h-5 w-5" aria-hidden />}
            {it.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
};
