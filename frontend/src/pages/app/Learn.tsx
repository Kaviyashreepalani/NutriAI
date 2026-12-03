import React from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { ChevronLeft, MessageCircle } from 'lucide-react';
import { api } from '../../lib/api';
import { tx } from '../../lib/format';
import type { Localized } from '../../lib/types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Alert, EmptyState, PageLoader } from '../../components/ui/Feedback';
import { ButtonLink } from '../../components/ui/Button';

interface ArticleItem { slug: string; title: Localized; category: string; excerpt: Localized }
interface ArticleFull { slug: string; title: Localized; body: Localized; references: string[]; translation_review_status: Record<string, string> }

export const LearnPage: React.FC = () => {
  const { t } = useTranslation();
  const { data, isLoading } = useQuery({ queryKey: ['learn'], queryFn: async () => (await api.get<ArticleItem[]>('/learn')).data });
  return (
    <div>
      <PageHeader title={t('learn.title')} description={t('learn.subtitle')} />
      {isLoading ? <PageLoader /> : !data?.length ? <EmptyState title={t('learn.empty')} /> : (
        <ul className="grid gap-4 md:grid-cols-2">
          {data.map((a) => (
            <li key={a.slug}>
              <Link to={`/app/learn/${a.slug}`} className="block h-full rounded-2xl border border-line bg-white p-5 hover:border-leaf-500">
                <p className="text-xs text-ink-muted">{t(`learn.cat.${a.category}`, { defaultValue: a.category })}</p>
                <h2 className="mt-1 text-lg font-semibold leading-snug">{tx(a.title)}</h2>
                <p className="mt-2 line-clamp-3 text-sm text-ink-soft">{tx(a.excerpt)}</p>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export const LearnArticlePage: React.FC = () => {
  const { slug } = useParams();
  const { t, i18n } = useTranslation();
  const lang = i18n.language.slice(0, 2);
  const { data, isLoading, error } = useQuery({ queryKey: ['learn', slug], queryFn: async () => (await api.get<ArticleFull>(`/learn/${slug}`)).data });
  if (isLoading) return <PageLoader />;
  if (error || !data) return <EmptyState title={t('learn.not_found')} />;
  const review = data.translation_review_status?.[lang];
  return (
    <article className="max-w-3xl">
      <PageHeader back={<Link to="/app/learn" className="inline-flex items-center gap-1 text-sm text-ink-muted hover:text-ink"><ChevronLeft className="h-4 w-4" />{t('learn.title')}</Link>} title={tx(data.title)} />
      {lang !== 'en' && review === 'machine_draft' && <Alert tone="neutral" className="mb-6">{t('learn.draft_translation')}</Alert>}
      <div className="prose-nut text-[16px]">{tx(data.body).split('\n\n').map((p, i) => <p key={i}>{p}</p>)}</div>
      {data.references?.length > 0 && (
        <section className="mt-8 border-t border-line pt-6">
          <h2 className="text-sm font-semibold">{t('learn.references')}</h2>
          <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm text-ink-muted">{data.references.map((r) => <li key={r}>{r}</li>)}</ol>
        </section>
      )}
      <div className="mt-8"><ButtonLink to="/app/assistant" variant="secondary" icon={<MessageCircle className="h-4 w-4" />}>{t('learn.ask')}</ButtonLink></div>
    </article>
  );
};
