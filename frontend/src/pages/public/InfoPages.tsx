import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Field, Input, Textarea } from '../../components/ui/Form';
import { Alert } from '../../components/ui/Feedback';
import { api, apiError } from '../../lib/api';

const Article: React.FC<{ title: string; lead?: string; children: React.ReactNode }> = ({ title, lead, children }) => (
  <div className="page px-4 py-12 sm:px-6 lg:py-16">
    <div className="max-w-3xl">
      <h1 className="text-3xl font-bold sm:text-4xl">{title}</h1>
      {lead && <p className="mt-4 text-lg text-ink-soft">{lead}</p>}
      <div className="mt-10 space-y-10">{children}</div>
    </div>
  </div>
);

const Block: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => (
  <section>
    <h2 className="text-xl font-semibold">{title}</h2>
    <div className="prose-nut mt-3">{children}</div>
  </section>
);

const paragraphs = (text: string) => text.split('\n\n').map((p, i) => <p key={i}>{p}</p>);

export const HowItWorks: React.FC = () => {
  const { t } = useTranslation();
  return (
    <Article title={t('how.title')} lead={t('how.lead')}>
      {['read', 'assess', 'targets', 'optimise', 'check', 'explain'].map((k) => (
        <Block key={k} title={t(`how.${k}_title`)}>{paragraphs(t(`how.${k}_body`))}</Block>
      ))}
      <Block title={t('how.limits_title')}>{paragraphs(t('how.limits_body'))}</Block>
      <ButtonLink to="/register">{t('home.cta_primary')}</ButtonLink>
    </Article>
  );
};

export const AnaemiaPage: React.FC = () => {
  const { t } = useTranslation();
  return (
    <Article title={t('anaemia.title')} lead={t('anaemia.lead')}>
      {['what', 'causes', 'signs', 'food', 'doctor'].map((k) => (
        <Block key={k} title={t(`anaemia.${k}_title`)}>{paragraphs(t(`anaemia.${k}_body`))}</Block>
      ))}
    </Article>
  );
};

export const AboutPage: React.FC = () => {
  const { t } = useTranslation();
  return (
    <Article title={t('about.title')} lead={t('about.lead')}>
      <Block title={t('about.team_title')}>{paragraphs(t('about.team_body'))}</Block>
      <Block title={t('about.data_title')}>{paragraphs(t('about.data_body'))}</Block>
      <Block title={t('about.status_title')}>{paragraphs(t('about.status_body'))}</Block>
    </Article>
  );
};

export const LegalPage: React.FC<{ kind: 'disclaimer' | 'privacy' | 'terms' }> = ({ kind }) => {
  const { t } = useTranslation();
  return (
    <Article title={t(`legal.${kind}`)}>
      <div className="prose-nut">{paragraphs(t(`legal.${kind}_body`))}</div>
    </Article>
  );
};

export const ContactPage: React.FC = () => {
  const { t } = useTranslation();
  const [form, setForm] = useState({ name: '', email: '', subject: '', message: '' });
  const [state, setState] = useState<'idle' | 'sending' | 'sent'>('idle');
  const [error, setError] = useState('');
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setForm({ ...form, [k]: e.target.value });
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setState('sending');
    try {
      await api.post('/public/contact', form);
      setState('sent');
    } catch (err) {
      setError(apiError(err).message);
      setState('idle');
    }
  };
  return (
    <Article title={t('contact.title')} lead={t('contact.lead')}>
      {state === 'sent' ? (
        <Alert tone="success" title={t('contact.sent_title')}>{t('contact.sent_body')}</Alert>
      ) : (
        <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
          <Field label={t('contact.name')}>{(id) => <Input id={id} required minLength={2} value={form.name} onChange={set('name')} />}</Field>
          <Field label={t('auth.email')}>{(id) => <Input id={id} type="email" required value={form.email} onChange={set('email')} />}</Field>
          <Field label={t('contact.subject')} className="sm:col-span-2">{(id) => <Input id={id} required minLength={2} value={form.subject} onChange={set('subject')} />}</Field>
          <Field label={t('contact.message')} className="sm:col-span-2" hint={t('contact.message_hint')}>{(id, d) => <Textarea id={id} aria-describedby={d} required minLength={10} value={form.message} onChange={set('message')} />}</Field>
          {error && <Alert tone="danger" className="sm:col-span-2">{t(error, { defaultValue: error })}</Alert>}
          <div className="sm:col-span-2"><Button type="submit" loading={state === 'sending'}>{t('contact.send')}</Button></div>
        </form>
      )}
    </Article>
  );
};

export const NotFound: React.FC = () => {
  const { t } = useTranslation();
  return (
    <div className="page flex flex-col items-start px-4 py-24 sm:px-6">
      <p className="font-display text-6xl font-bold text-leaf-700">404</p>
      <h1 className="mt-4 text-2xl font-bold">{t('notfound.title')}</h1>
      <p className="mt-2 text-ink-soft">{t('notfound.body')}</p>
      <Link to="/" className="mt-6 font-semibold text-leaf-700 hover:underline">{t('notfound.home')}</Link>
    </div>
  );
};
