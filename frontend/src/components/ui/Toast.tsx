import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { CheckCircle2, OctagonAlert } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { apiError } from '../../lib/api';
import { cn } from '../../lib/format';

interface ToastItem { id: number; message: string; tone: 'success' | 'error' }
const ToastContext = createContext<(message: string, tone?: 'success' | 'error') => void>(() => {});

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { t } = useTranslation();
  const [items, setItems] = useState<ToastItem[]>([]);
  const push = useCallback((message: string, tone: 'success' | 'error' = 'success') => {
    const id = Date.now() + Math.random();
    setItems((s) => [...s, { id, message, tone }]);
    setTimeout(() => setItems((s) => s.filter((x) => x.id !== id)), 3800);
  }, []);
  useEffect(() => {
    const onError = (e: Event) => {
      const info = apiError((e as CustomEvent).detail);
      if (info.status !== 401) push(info.status === 0 ? t('errors.network') : t(`errors.codes.${info.code}`, { defaultValue: t('errors.generic') }), 'error');
    };
    window.addEventListener('nutriai:error', onError);
    return () => window.removeEventListener('nutriai:error', onError);
  }, [push, t]);
  return (
    <ToastContext.Provider value={push}>
      {children}
      <div className="pointer-events-none fixed inset-x-0 bottom-20 z-[60] flex flex-col items-center gap-2 px-4 lg:bottom-6" aria-live="polite">
        {items.map((item) => (
          <div key={item.id} className={cn('pointer-events-auto flex items-center gap-2 rounded-xl px-4 py-3 text-sm font-medium text-white shadow-pop animate-fade', item.tone === 'success' ? 'bg-leaf-800' : 'bg-danger-700')}>
            {item.tone === 'success' ? <CheckCircle2 className="h-4 w-4" /> : <OctagonAlert className="h-4 w-4" />}
            {item.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = () => useContext(ToastContext);
