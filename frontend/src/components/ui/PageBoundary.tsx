import React from 'react';
import { QueryErrorResetBoundary } from '@tanstack/react-query';
import { CloudOff } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Button } from './Button';
import { EmptyState } from './Feedback';

class Catcher extends React.Component<{ onReset: () => void; page: string; children: React.ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  componentDidUpdate(prev: { page: string }) {
    if (this.state.error && prev.page !== this.props.page) this.setState({ error: null });
  }
  retry = () => {
    // After a new release, an open tab may ask for page files that no longer exist; only a reload fixes that.
    if (/dynamically imported module|module script|preload/i.test(this.state.error?.message ?? '')) { window.location.reload(); return; }
    this.props.onReset();
    this.setState({ error: null });
  };
  render() { return this.state.error ? <Failed onRetry={this.retry} /> : this.props.children; }
}

const Failed: React.FC<{ onRetry: () => void }> = ({ onRetry }) => {
  const { t } = useTranslation();
  return <EmptyState icon={CloudOff} title={t('errors.page_title')} action={<Button onClick={onRetry}>{t('errors.try_again')}</Button>}>{t('errors.page_body')}</EmptyState>;
};

/** Contains a failure to one page: the menu keeps working, and the user can retry or go elsewhere. */
export const PageBoundary: React.FC<{ page: string; children: React.ReactNode }> = ({ page, children }) => (
  <QueryErrorResetBoundary>{({ reset }) => <Catcher onReset={reset} page={page}>{children}</Catcher>}</QueryErrorResetBoundary>
);
