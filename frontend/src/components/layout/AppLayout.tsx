import React, { useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../lib/auth';
import { LanguageSelector } from '../ui/LanguageSelector';
import { PrototypeBadge } from '../safety/PrototypeBadge';
import { FloatingAssistantWidget } from '../chat/FloatingAssistantWidget';
import {
  LayoutDashboard,
  Sparkles,
  FlaskConical,
  TrendingUp,
  History,
  BookOpen,
  User,
  ShoppingCart,
  LogOut,
  Menu,
  X,
  HeartPulse,
  Settings,
  ShieldCheck,
  ChevronRight,
} from 'lucide-react';

export const AppLayout: React.FC = () => {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  const navItems = [
    { label: 'Dashboard', path: '/app', icon: LayoutDashboard, exact: true },
    { label: 'Generate Food', path: '/app/generate', icon: Sparkles, highlight: true },
    { label: 'My Recommendations', path: '/app/results', icon: FlaskConical },
    { label: 'My Progress', path: '/app/progress', icon: TrendingUp },
    { label: 'History', path: '/app/history', icon: History },
    { label: 'Learn About Nutrition', path: '/app/details', icon: BookOpen },
    { label: 'Prototype Orders', path: '/app/cart', icon: ShoppingCart },
    { label: 'Profile & Settings', path: '/app/profile', icon: User },
  ];

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const isCurrentActive = (itemPath: string, exact?: boolean) => {
    if (exact) {
      return location.pathname === itemPath;
    }
    return location.pathname.startsWith(itemPath);
  };

  return (
    <div className="min-h-screen bg-background-subtle flex flex-col md:flex-row text-charcoal-900">
      {/* Sidebar for Desktop */}
      <aside className="hidden md:flex md:w-64 flex-col bg-white border-r border-slate-200/80 shrink-0 select-none shadow-xs">
        {/* Brand Header */}
        <div className="h-18 px-6 flex items-center justify-between border-b border-slate-100">
          <Link to="/app" className="flex items-center gap-3 group">
            <div className="w-9 h-9 rounded-xl bg-primary-600 flex items-center justify-center text-white shadow-soft transition-transform group-hover:scale-105">
              <HeartPulse className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight text-charcoal-900 block leading-tight">
                Nutri<span className="text-primary-600">AI</span>
              </span>
              <span className="block text-[10px] uppercase font-semibold tracking-wider text-primary-700">
                Anaemia Solutions
              </span>
            </div>
          </Link>
        </div>

        {/* User Card Capsule */}
        <div className="p-3 mx-3 my-3 rounded-xl bg-primary-50/70 border border-primary-100/70">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-primary-600 text-white font-bold text-sm flex items-center justify-center shadow-xs">
              {user?.full_name?.charAt(0) || user?.email?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="overflow-hidden flex-1 min-w-0">
              <p className="text-xs font-semibold text-charcoal-900 truncate">
                {user?.full_name || user?.email?.split('@')[0]}
              </p>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className="inline-block px-1.5 py-0.2 rounded text-[10px] font-medium bg-primary-200/60 text-primary-900 uppercase tracking-wide">
                  {user?.role || 'Patient / User'}
                </span>
                {user?.age && (
                  <span className="text-[10px] text-charcoal-500 font-medium">
                    {user.age} yrs
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-1 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = isCurrentActive(item.path, item.exact);
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-primary-600 text-white shadow-soft'
                    : item.highlight
                    ? 'text-primary-800 bg-primary-50/60 hover:bg-primary-100/80'
                    : 'text-charcoal-600 hover:bg-slate-100/80 hover:text-charcoal-900'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-white' : item.highlight ? 'text-primary-700' : 'text-charcoal-500'}`} />
                  <span>{item.label}</span>
                </div>
                {item.highlight && !isActive && (
                  <span className="text-[9px] bg-primary-200 text-primary-900 px-1.5 py-0.5 rounded-full font-bold uppercase tracking-wider">
                    AI
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        {/* Sidebar Footer */}
        <div className="p-4 border-t border-slate-100 space-y-3">
          <div className="flex justify-center">
            <PrototypeBadge />
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center gap-2.5 w-full px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50 rounded-xl transition"
          >
            <LogOut className="w-4 h-4" />
            <span>{t('auth.logout', 'Sign Out')}</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navbar */}
        <header className="sticky top-0 z-30 h-16 bg-white/95 backdrop-blur-md border-b border-slate-200/80 px-4 sm:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileSidebarOpen(!mobileSidebarOpen)}
              className="md:hidden p-2 text-charcoal-600 hover:text-charcoal-900 rounded-lg hover:bg-slate-100"
              aria-label="Toggle Navigation"
            >
              {mobileSidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-primary-700 bg-primary-50 px-2.5 py-1 rounded-full border border-primary-100">
                AI Nutrition Platform
              </span>
              <span className="text-xs text-charcoal-400 hidden sm:inline">|</span>
              <span className="text-xs font-medium text-charcoal-500 hidden sm:inline">
                ICMR-NIN & FSSAI Reference Standard
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden sm:block">
              <PrototypeBadge />
            </div>
            <LanguageSelector />
            <div className="h-5 w-px bg-slate-200"></div>
            <Link to="/app/profile" className="flex items-center gap-2 group">
              <div className="w-8 h-8 rounded-full bg-primary-100 border border-primary-200 text-primary-800 text-xs font-bold flex items-center justify-center transition-transform group-hover:scale-105">
                {user?.full_name?.charAt(0) || user?.email?.charAt(0).toUpperCase() || 'U'}
              </div>
            </Link>
          </div>
        </header>

        {/* Mobile Navigation Drawer */}
        {mobileSidebarOpen && (
          <div className="md:hidden fixed inset-0 z-40 bg-black/40 backdrop-blur-sm flex">
            <div className="w-68 bg-white h-full flex flex-col p-4 shadow-elevated">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100">
                <span className="font-bold text-lg text-primary-700">NutriAI</span>
                <button onClick={() => setMobileSidebarOpen(false)} aria-label="Close menu">
                  <X className="w-5 h-5 text-charcoal-600" />
                </button>
              </div>
              <nav className="flex-1 py-4 space-y-1 overflow-y-auto">
                {navItems.map((item) => {
                  const Icon = item.icon;
                  const isActive = isCurrentActive(item.path, item.exact);
                  return (
                    <Link
                      key={item.path}
                      to={item.path}
                      onClick={() => setMobileSidebarOpen(false)}
                      className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-medium ${
                        isActive
                          ? 'bg-primary-600 text-white shadow-xs'
                          : 'text-charcoal-600 hover:bg-slate-100'
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
              </nav>
              <button
                onClick={handleLogout}
                className="flex items-center gap-2 p-2 text-xs font-medium text-red-600 hover:bg-red-50 rounded-lg"
              >
                <LogOut className="w-4 h-4" />
                <span>{t('auth.logout', 'Sign Out')}</span>
              </button>
            </div>
            <div className="flex-1" onClick={() => setMobileSidebarOpen(false)}></div>
          </div>
        )}

        {/* Main Workspace Body */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto animate-fade-in">
          <Outlet />
        </main>
      </div>

      {/* Floating Chatbot Assistant */}
      <FloatingAssistantWidget />
    </div>
  );
};
