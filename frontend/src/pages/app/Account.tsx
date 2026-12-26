import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, Download } from 'lucide-react';
import { api, apiError, tokenStore } from '../../lib/api';
import { fmt } from '../../lib/format';
import { useAuth } from '../../lib/auth';
import type { ProfileData } from '../../lib/types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Alert, Meter, PageLoader } from '../../components/ui/Feedback';
import { Checkbox, Choice, Field, Input, Select } from '../../components/ui/Form';
import { Modal } from '../../components/ui/Modal';
import { useToast } from '../../components/ui/Toast';
import { PasswordInput } from '../auth/AuthPages';

export const ProfilePage: React.FC = () => {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const toast = useToast();
  const { refresh } = useAuth();
  const { data, isLoading } = useQuery({ queryKey: ['profile'], queryFn: async () => (await api.get<ProfileData>('/profile')).data });
  const [p, setP] = useState<Record<string, any> | null>(null);
  const [m, setM] = useState({ height_cm: '', weight_kg: '' });
  const [error, setError] = useState('');
  useEffect(() => {
    if (data && !p) setP({ ...data.profile, ...data.preferences, disliked: (data.preferences.disliked_foods || []).join(', ') });
  }, [data, p]);
  const save = useMutation({
    mutationFn: async () => (await api.patch<ProfileData>('/profile', {
      full_name: p!.full_name, phone: p!.phone || null, city: p!.city || null, state: p!.state || null, pin_code: p!.pin_code || '',
      diet_type: p!.diet_type, allergens: p!.allergens, budget_per_serving_inr: Number(p!.budget_per_serving_inr),
      pregnancy_status: p!.pregnancy_status, disliked_foods: String(p!.disliked || '').split(',').map((s: string) => s.trim()).filter(Boolean),
    })).data,
    onSuccess: (d) => { qc.setQueryData(['profile'], d); refresh(); setError(''); toast(t('profile.saved')); },
    onError: (e) => setError(t(`errors.codes.${apiError(e).code}`, { defaultValue: apiError(e).message })),
  });
  const addM = useMutation({
    mutationFn: async () => api.post('/profile/measurements', { height_cm: Number(m.height_cm), weight_kg: Number(m.weight_kg) }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['profile'] }); setM({ height_cm: '', weight_kg: '' }); toast(t('profile.measure_saved')); },
    onError: () => setError(t('profile.measure_invalid')),
  });
  if (isLoading || !data || !p) return <PageLoader />;
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setP({ ...p, [k]: e.target.value });
  const toggleAllergen = (a: string) => setP({ ...p, allergens: p.allergens.includes(a) ? p.allergens.filter((x: string) => x !== a) : [...p.allergens, a] });

  return (
    <div>
      <PageHeader title={t('profile.title')} description={t('profile.subtitle')} />
      <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <form onSubmit={(e) => { e.preventDefault(); save.mutate(); }} className="space-y-6">
          <Card>
            <SectionTitle title={t('profile.personal')} />
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label={t('auth.full_name')}>{(id) => <Input id={id} required minLength={2} value={p.full_name ?? ''} onChange={set('full_name')} />}</Field>
              <Field label={t('profile.phone')}>{(id) => <Input id={id} inputMode="tel" value={p.phone ?? ''} onChange={set('phone')} />}</Field>
              <Field label={t('checkout.city')}>{(id) => <Input id={id} value={p.city ?? ''} onChange={set('city')} />}</Field>
              <Field label={t('checkout.state')}>{(id) => <Input id={id} value={p.state ?? ''} onChange={set('state')} />}</Field>
              <Field label={t('checkout.pin_code')}>{(id) => <Input id={id} inputMode="numeric" pattern="[1-9][0-9]{5}" value={p.pin_code ?? ''} onChange={set('pin_code')} />}</Field>
              <Field label={t('auth.dob')}>{(id) => <Input id={id} disabled value={fmt.date(data.user.date_of_birth)} />}</Field>
            </div>
          </Card>
          <Card>
            <SectionTitle title={t('profile.food')} hint={t('profile.food_hint')} />
            <fieldset>
              <legend className="mb-2 text-sm font-medium">{t('plan.diet')}</legend>
              <div className="flex flex-wrap gap-2">{data.options.diets.map((d) => <Choice key={d} selected={p.diet_type === d} onClick={() => setP({ ...p, diet_type: d })}>{t(`diets.${d}`)}</Choice>)}</div>
            </fieldset>
            <fieldset className="mt-5">
              <legend className="mb-2 text-sm font-medium">{t('plan.allergies')}</legend>
              <div className="flex flex-wrap gap-2">{data.options.allergens.map((a) => (
                <Choice key={a} tone="danger" selected={p.allergens.includes(a)} onClick={() => toggleAllergen(a)}>
                  {p.allergens.includes(a) && <Check className="-ml-1 mr-1 inline h-3.5 w-3.5" aria-hidden />}{t(`allergens.${a}`)}
                </Choice>
              ))}</div>
            </fieldset>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <Field label={t('plan.budget')}>{(id) => <Input id={id} type="number" min={5} max={200} value={p.budget_per_serving_inr} onChange={set('budget_per_serving_inr')} suffix="₹" />}</Field>
              {data.user.age >= 14 && (
                <Field label={t('plan.pregnancy')}>{(id) => (
                  <Select id={id} value={p.pregnancy_status} onChange={set('pregnancy_status')}>
                    {data.options.pregnancy_status.map((s) => <option key={s} value={s}>{t(`pregnancy.${s}`)}</option>)}
                  </Select>
                )}</Field>
              )}
              <Field label={t('profile.dislikes')} hint={t('profile.dislikes_hint')} className="sm:col-span-2">{(id, d) => <Input id={id} aria-describedby={d} value={p.disliked} onChange={set('disliked')} />}</Field>
            </div>
          </Card>
          {error && <Alert tone="danger">{error}</Alert>}
          <div className="flex justify-end"><Button type="submit" loading={save.isPending}>{t('common.save_changes')}</Button></div>
        </form>

        <div className="space-y-6">
          <Card>
            <SectionTitle title={t('profile.completion')} />
            <Meter value={data.user.profile_completion_pct} label={t('profile.completion')} />
            <p className="mt-2 text-sm text-ink-muted">{data.user.profile_completion_pct}%</p>
          </Card>
          <Card>
            <SectionTitle title={t('profile.body')} />
            {data.latest_measurement && (
              <p className="mb-4 text-sm text-ink-soft">{t('profile.last_measure', { h: data.latest_measurement.height_cm, w: data.latest_measurement.weight_kg, bmi: data.latest_measurement.bmi, date: fmt.date(data.latest_measurement.measured_on) })}</p>
            )}
            <div className="grid grid-cols-2 gap-3">
              <Field label={t('profile.height')}>{(id) => <Input id={id} type="number" min={80} max={230} value={m.height_cm} onChange={(e) => setM({ ...m, height_cm: e.target.value })} suffix="cm" />}</Field>
              <Field label={t('profile.weight')}>{(id) => <Input id={id} type="number" min={15} max={200} step="0.1" value={m.weight_kg} onChange={(e) => setM({ ...m, weight_kg: e.target.value })} suffix="kg" />}</Field>
            </div>
            <Button className="mt-4" size="sm" variant="secondary" loading={addM.isPending} disabled={!m.height_cm || !m.weight_kg} onClick={() => addM.mutate()}>{t('profile.add_measure')}</Button>
          </Card>
        </div>
      </div>
    </div>
  );
};

const PasswordCard: React.FC = () => {
  const { t } = useTranslation();
  const toast = useToast();
  const [f, setF] = useState({ current_password: '', new_password: '' });
  const [error, setError] = useState('');
  const ok = f.new_password.length >= 8 && /\d/.test(f.new_password) && /[a-zA-Z]/.test(f.new_password);
  const save = useMutation({
    mutationFn: async () => (await api.post<{ token: string }>('/auth/change-password', f)).data,
    onSuccess: (d) => { tokenStore.set(d.token); setF({ current_password: '', new_password: '' }); setError(''); toast(t('settings.password_saved')); },
    onError: (e) => { const i = apiError(e); setError(t(`errors.codes.${i.code}`, { defaultValue: i.message })); },
  });
  return (
    <Card>
      <SectionTitle title={t('settings.password_title')} hint={t('settings.password_hint')} />
      <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t('settings.password_current')}>{(id) => <PasswordInput id={id} required autoComplete="current-password" value={f.current_password} onChange={(e) => setF({ ...f, current_password: e.target.value })} />}</Field>
          <Field label={t('settings.password_new')} hint={t('auth.password_rule')}>{(id, d) => <PasswordInput id={id} aria-describedby={d} required autoComplete="new-password" value={f.new_password} onChange={(e) => setF({ ...f, new_password: e.target.value })} />}</Field>
        </div>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" variant="secondary" loading={save.isPending} disabled={!f.current_password || !ok}>{t('settings.password_title')}</Button>
      </form>
    </Card>
  );
};

export const SettingsPage: React.FC = () => {
  const { t } = useTranslation();
  const { logout } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const qc = useQueryClient();
  const consents = useQuery({ queryKey: ['consents'], queryFn: async () => (await api.get<Record<string, boolean>>('/settings/consents')).data });
  const setConsent = useMutation({ mutationFn: async (v: { purpose: string; granted: boolean }) => (await api.patch('/settings/consent', v)).data, onSuccess: (d) => qc.setQueryData(['consents'], d) });
  const [confirm, setConfirm] = useState(false);
  const [typed, setTyped] = useState('');
  const [exporting, setExporting] = useState(false);
  const del = useMutation({ mutationFn: async () => api.delete('/settings/account'), onSuccess: () => { logout(); navigate('/'); } });
  const exportData = async () => {
    setExporting(true);
    try {
      const res = await api.get('/settings/export', { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url; a.download = 'nutriai-my-data.json'; a.click();
      URL.revokeObjectURL(url);
      toast(t('settings.exported'));
    } finally { setExporting(false); }
  };
  const word = t('settings.delete_word');
  return (
    <div className="max-w-3xl">
      <PageHeader title={t('settings.title')} />
      <div className="space-y-6">
        <PasswordCard />
        <Card>
          <SectionTitle title={t('settings.privacy')} hint={t('settings.privacy_hint')} />
          <div className="space-y-3">
            {(['report_ocr', 'chatbot'] as const).map((p) => (
              <Checkbox key={p} checked={!!consents.data?.[p]} onChange={(v) => setConsent.mutate({ purpose: p, granted: v })}>{t(`settings.consent_${p}`)}</Checkbox>
            ))}
          </div>
        </Card>
        <Card>
          <SectionTitle title={t('settings.your_data')} hint={t('settings.your_data_hint')} />
          <Button variant="secondary" icon={<Download className="h-4 w-4" />} loading={exporting} onClick={exportData}>{t('settings.export')}</Button>
        </Card>
        <Card className="border-danger-100">
          <SectionTitle title={t('settings.delete_title')} hint={t('settings.delete_hint')} />
          <Button variant="danger" onClick={() => setConfirm(true)}>{t('settings.delete')}</Button>
        </Card>
      </div>
      <Modal open={confirm} onClose={() => setConfirm(false)} title={t('settings.delete_title')}
        footer={<><Button variant="secondary" onClick={() => setConfirm(false)}>{t('common.cancel')}</Button><Button variant="danger" disabled={typed.trim().toUpperCase() !== word.toUpperCase()} loading={del.isPending} onClick={() => del.mutate()}>{t('settings.delete_forever')}</Button></>}>
        <p className="text-sm text-ink-soft">{t('settings.delete_confirm', { word })}</p>
        <Input className="mt-3" aria-label={t('settings.delete_type')} value={typed} onChange={(e) => setTyped(e.target.value)} />
      </Modal>
    </div>
  );
};
