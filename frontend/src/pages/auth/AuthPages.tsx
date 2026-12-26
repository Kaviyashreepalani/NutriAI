import React, { useMemo, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { Eye, EyeOff } from 'lucide-react';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Checkbox, Field, Input, Select } from '../../components/ui/Form';
import { Alert } from '../../components/ui/Feedback';
import { useAuth } from '../../lib/auth';
import { api, apiError } from '../../lib/api';
import { LANGUAGES } from '../../lib/i18n';

const errText = (t: (k: string, o?: any) => string, e: ReturnType<typeof apiError>) =>
  t(`errors.codes.${e.code}`, { defaultValue: e.message.startsWith('errors.') ? t(e.message) : e.message });

export const PasswordInput: React.FC<React.InputHTMLAttributes<HTMLInputElement>> = (props) => {
  const [show, setShow] = useState(false);
  const { t } = useTranslation();
  return (
    <div className="relative">
      <Input {...props} type={show ? 'text' : 'password'} className="pr-12" />
      <button type="button" onClick={() => setShow(!show)} className="absolute right-2 top-1/2 -translate-y-1/2 rounded-lg p-2 text-ink-muted hover:text-ink"
        aria-label={show ? t('auth.hide_password') : t('auth.show_password')}>
        {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
      </button>
    </div>
  );
};

export const LoginPage: React.FC = () => {
  const { t } = useTranslation();
  const { login } = useAuth();
  const { state } = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const demo = useQuery({ queryKey: ['demo-accounts'], queryFn: async () => (await api.get('/auth/demo-accounts')).data, staleTime: Infinity });

  const go = async (e?: React.FormEvent, creds?: { email: string; password: string }) => {
    e?.preventDefault();
    setBusy(true);
    setError('');
    try {
      await login(creds?.email ?? email, creds?.password ?? password);
      // GuestOnly in App.tsx now sends the user to the page they came from.
    } catch (err) {
      setError(errText(t, apiError(err)));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold">{t('auth.login_title')}</h1>
      <p className="mt-1 text-ink-soft">{t('auth.login_subtitle')}</p>
      <form onSubmit={go} className="mt-8 space-y-4" noValidate>
        <Field label={t('auth.email')}>{(id) => <Input id={id} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />}</Field>
        <Field label={t('auth.password')}>{(id) => <PasswordInput id={id} autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />}</Field>
        <div className="flex justify-end"><Link to="/forgot-password" className="text-sm font-medium text-leaf-700 hover:underline">{t('auth.forgot')}</Link></div>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" className="w-full" size="lg" loading={busy} disabled={!email || !password}>{t('auth.sign_in')}</Button>
      </form>
      <p className="mt-6 text-center text-sm text-ink-soft">{t('auth.no_account')} <Link to="/register" state={state} className="font-semibold text-leaf-700 hover:underline">{t('auth.create_account')}</Link></p>

      {demo.data?.enabled && (
        <div className="mt-10 rounded-2xl border border-line bg-paper p-4">
          <p className="text-sm font-semibold">{t('auth.demo_title')}</p>
          <p className="mt-0.5 text-xs text-ink-muted">{t('auth.demo_hint')}</p>
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            {demo.data.accounts.map((a: { email: string; label: string }) => (
              <button key={a.email} type="button" disabled={busy} onClick={() => go(undefined, { email: a.email, password: demo.data.password })}
                className="rounded-xl border border-line bg-white px-3 py-2 text-left text-sm hover:border-leaf-500 disabled:opacity-50">
                <span className="block font-medium">{t(`auth.${a.label}`)}</span>
                <span className="block truncate text-xs text-ink-muted">{a.email}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

const ageFrom = (dob: string) => {
  if (!dob) return null;
  const d = new Date(dob), n = new Date();
  let a = n.getFullYear() - d.getFullYear();
  if (n.getMonth() < d.getMonth() || (n.getMonth() === d.getMonth() && n.getDate() < d.getDate())) a--;
  return a;
};

export const RegisterPage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const { register } = useAuth();
  const { state } = useLocation();
  const [f, setF] = useState({ full_name: '', email: '', password: '', date_of_birth: '', preferred_language: i18n.language?.slice(0, 2) || 'en' });
  const [g, setG] = useState({ guardian_name: '', guardian_relation: '', guardian_contact: '', consent: false });
  const [consents, setConsents] = useState({ data: false, health: false });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const age = useMemo(() => ageFrom(f.date_of_birth), [f.date_of_birth]);
  const minor = age != null && age < 18;
  const tooYoung = age != null && age < 10;
  const pwOk = f.password.length >= 8 && /\d/.test(f.password) && /[a-zA-Z]/.test(f.password);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (!pwOk) return setError(t('auth.password_rule'));
    setBusy(true);
    try {
      await register({ ...f, consent_data: consents.data, consent_health: consents.health, guardian: minor ? g : undefined });
    } catch (err) {
      setError(errText(t, apiError(err)));
    } finally {
      setBusy(false);
    }
  };
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const today = new Date().toISOString().slice(0, 10);

  return (
    <div>
      <h1 className="text-2xl font-bold">{t('auth.register_title')}</h1>
      <p className="mt-1 text-ink-soft">{t('auth.register_subtitle')}</p>
      <form onSubmit={submit} className="mt-8 space-y-4">
        <Field label={t('auth.full_name')}>{(id) => <Input id={id} required minLength={2} autoComplete="name" value={f.full_name} onChange={set('full_name')} />}</Field>
        <Field label={t('auth.email')}>{(id) => <Input id={id} type="email" required autoComplete="email" value={f.email} onChange={set('email')} />}</Field>
        <Field label={t('auth.password')} hint={t('auth.password_rule')} error={f.password && !pwOk ? t('auth.password_rule') : undefined}>
          {(id, d) => <PasswordInput id={id} aria-describedby={d} required autoComplete="new-password" value={f.password} onChange={set('password')} />}
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t('auth.dob')} hint={age != null ? t('auth.age_is', { age }) : undefined}>{(id, d) => <Input id={id} aria-describedby={d} type="date" required max={today} value={f.date_of_birth} onChange={set('date_of_birth')} />}</Field>
          <Field label={t('common.language')}>{(id) => (
            <Select id={id} value={f.preferred_language} onChange={(e) => { set('preferred_language')(e); i18n.changeLanguage(e.target.value); }}>
              {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
            </Select>
          )}</Field>
        </div>
        {tooYoung && <Alert tone="caution">{t('auth.too_young')}</Alert>}
        {minor && !tooYoung && (
          <fieldset className="space-y-4 rounded-2xl border border-line bg-paper p-4">
            <legend className="px-1 text-sm font-semibold">{t('auth.guardian_title')}</legend>
            <p className="text-sm text-ink-soft">{t('auth.guardian_body')}</p>
            <Field label={t('auth.guardian_name')}>{(id) => <Input id={id} required minLength={2} value={g.guardian_name} onChange={(e) => setG({ ...g, guardian_name: e.target.value })} />}</Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label={t('auth.guardian_relation')}>{(id) => <Input id={id} required minLength={2} value={g.guardian_relation} onChange={(e) => setG({ ...g, guardian_relation: e.target.value })} />}</Field>
              <Field label={t('auth.guardian_contact')}>{(id) => <Input id={id} required minLength={6} inputMode="tel" value={g.guardian_contact} onChange={(e) => setG({ ...g, guardian_contact: e.target.value })} />}</Field>
            </div>
            <Checkbox checked={g.consent} onChange={(v) => setG({ ...g, consent: v })}>{t('auth.guardian_consent')}</Checkbox>
          </fieldset>
        )}
        <div className="space-y-3 pt-1">
          <Checkbox checked={consents.data} onChange={(v) => setConsents({ ...consents, data: v })}>
            {t('auth.consent_data')} <Link to="/privacy" target="_blank" className="font-medium text-leaf-700 underline">{t('legal.privacy')}</Link>
          </Checkbox>
          <Checkbox checked={consents.health} onChange={(v) => setConsents({ ...consents, health: v })}>{t('auth.consent_health')}</Checkbox>
        </div>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}
          disabled={!consents.data || !consents.health || tooYoung || (minor && !g.consent)}>{t('auth.create_account')}</Button>
      </form>
      <p className="mt-6 text-center text-sm text-ink-soft">{t('auth.have_account')} <Link to="/login" state={state} className="font-semibold text-leaf-700 hover:underline">{t('auth.sign_in')}</Link></p>
    </div>
  );
};

export const ForgotPasswordPage: React.FC = () => {
  const { t } = useTranslation();
  return (
    <div>
      <h1 className="text-2xl font-bold">{t('auth.forgot_title')}</h1>
      <Alert tone="info" className="mt-6">{t('auth.forgot_body')}</Alert>
      <div className="mt-6"><ButtonLink to="/contact" variant="secondary">{t('contact.title')}</ButtonLink></div>
      <Link to="/login" className="mt-6 inline-block text-sm font-semibold text-leaf-700 hover:underline">{t('auth.back_to_login')}</Link>
    </div>
  );
};
