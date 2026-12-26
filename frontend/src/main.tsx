import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { MutationCache, QueryClient, QueryClientProvider } from '@tanstack/react-query';
import './lib/i18n';
// Fonts ship with the app. Browsers download only the scripts a page uses.
import '@fontsource-variable/bricolage-grotesque/opsz.css';
import '@fontsource-variable/noto-sans';
import '@fontsource-variable/noto-sans-tamil';
import '@fontsource-variable/noto-sans-devanagari';
import '@fontsource-variable/noto-sans-telugu';
import '@fontsource-variable/noto-sans-malayalam';
import './index.css';
import { AuthProvider } from './lib/auth';
import { App } from './App';
import { ErrorBoundary } from './components/ui/ErrorBoundary';
import { ToastProvider } from './components/ui/Toast';

/** Extras that a page can do without. */
const BACKGROUND = ['cart', 'chat-sessions'];

const queryClient = new QueryClient({
  // An action that fails must never fail silently: pages without their own message get a toast.
  mutationCache: new MutationCache({
    onError: (error, _vars, _ctx, mutation) => {
      if (!mutation.options.onError) window.dispatchEvent(new CustomEvent('nutriai:error', { detail: error }));
    },
  }),
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      retry: (count, error: any) => count < 1 && !(error?.response?.status >= 400 && error?.response?.status < 500),
      refetchOnWindowFocus: false,
      // Inside the app, a page whose data cannot load shows a retry screen (PageBoundary) instead of loading forever.
      throwOnError: (error: any, query) => query.state.data === undefined && !(error?.response?.status < 500)
        && window.location.pathname.startsWith('/app') && !BACKGROUND.includes(String(query.queryKey[0])),
    },
  },
});

ReactDOM.createRoot(document.getElementById('root') as HTMLElement).render(
  <React.StrictMode>
    <ErrorBoundary>
      <BrowserRouter>
        <QueryClientProvider client={queryClient}>
          <AuthProvider>
            <ToastProvider>
              <App />
            </ToastProvider>
          </AuthProvider>
        </QueryClientProvider>
      </BrowserRouter>
    </ErrorBoundary>
  </React.StrictMode>
);
