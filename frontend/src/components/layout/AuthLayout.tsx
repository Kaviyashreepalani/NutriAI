import React from 'react';
import { Outlet } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Logo } from '../domain/Logo';
import { LanguageSelector } from '../domain/LanguageSelector';
import { CompositionBar } from '../domain/CompositionBar';
import { SAMPLE_RECIPE } from '../../pages/public/sample';

export const AuthLayout: React.FC = () => {
  const { t } = useTranslation();
  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.05fr]">
      <aside className="relative hidden flex-col justify-between bg-leaf-800 p-10 text-white lg:flex">
        <Logo light />
        <div className="max-w-md">
          <p className="font-display text-3xl font-semibold leading-tight">{t('auth.panel_title')}</p>
          <p className="mt-3 text-leaf-100">{t('auth.panel_body')}</p>
          <div className="mt-8 rounded-2xl bg-white p-5 text-ink">
            <p className="mb-3 text-sm font-semibold">{t('home.sample_name')}</p>
            <CompositionBar parts={SAMPLE_RECIPE.parts} serving={SAMPLE_RECIPE.serving} compact />
          </div>
        </div>
        <p className="text-xs text-leaf-200">{t('footer.notice')}</p>
      </aside>
      <div className="flex flex-col bg-white">
        <div className="flex items-center justify-between p-4 sm:p-6">
          <div className="lg:invisible"><Logo /></div>
          <LanguageSelector />
        </div>
        <main id="main" className="flex flex-1 items-start justify-center px-4 pb-12 pt-4 sm:px-6 lg:items-center">
          <div className="w-full max-w-md"><Outlet /></div>
        </main>
      </div>
    </div>
  );
};
