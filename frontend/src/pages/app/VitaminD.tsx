import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, ChevronLeft, ChevronRight, Citrus, Cookie, Download, Milk, Stethoscope, Trash2, X } from 'lucide-react';
import { api, apiError } from '../../lib/api';
import { cn, fmt, ingredientName } from '../../lib/format';
import type { VitaminDContext, VitaminDDesign, VitaminDDesignSummary, VitaminDFinding } from '../../lib/types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Alert, Badge, EmptyState, Meter, PageLoader } from '../../components/ui/Feedback';
import { Checkbox, Choice, Field, Input } from '../../components/ui/Form';
import { Modal } from '../../components/ui/Modal';
import { Tabs } from '../../components/ui/Tabs';
import { useToast } from '../../components/ui/Toast';
import { CompositionBar } from '../../components/domain/CompositionBar';

const CONDITIONS = ['kidney_disease', 'kidney_stones', 'high_calcium', 'granulomatous_disease', 'hyperparathyroidism', 'high_dose_vitamin_d'];
const DIETS = ['vegetarian', 'vegan', 'eggetarian', 'jain', 'non_vegetarian'];
const ALLERGENS = ['peanut', 'tree_nut', 'dairy', 'gluten', 'sesame', 'soy'];
const FORMATS = [{ id: 'milkshake', icon: Milk }, { id: 'laddoo', icon: Cookie }, { id: 'juice', icon: Citrus }] as const;
const statusTone = (s: string) => ({ deficient: 'danger', insufficient: 'caution', sufficient: 'success', high: 'danger', toxic: 'danger' }[s] ?? 'neutral') as 'danger' | 'caution' | 'success' | 'neutral';

const Findings: React.FC<{ findings: VitaminDFinding[] }> = ({ findings }) => {
  const { t } = useTranslation();
  return (
    <ul className="space-y-1.5">
      {findings.map((f) => <li key={f.code}>{t(`vitd.find.${f.code}`, f.params)}</li>)}
    </ul>
  );
};

interface FormState {
  for_self: boolean; age: string; sex: 'female' | 'male'; status: string; vitd: string; calcium: string; conditions: string[];
  format: string; diet_type: string; allergens: string[]; budget: number; dose: number | null; mushroom: boolean;
  potency: string; overage: string; batch: string;
}

const EMPTY: FormState = {
  for_self: false, age: '', sex: 'female', status: 'not_pregnant', vitd: '', calcium: '', conditions: [],
  format: 'milkshake', diet_type: 'vegetarian', allergens: [], budget: 20, dose: null, mushroom: false,
  potency: '100000', overage: '20', batch: '100',
};

/** Same rule as the server's default: children start at the ICMR average need, everyone else at the recommendation. */
const doses = (age: number) => [{ iu: 400, basis: 'ear' }, { iu: 600, basis: 'rda' }, ...(age > 70 ? [{ iu: 800, basis: 'nasem_over_70' }] : [])];
const defaultDose = (age: number) => (age <= 9 ? 400 : 600);

export const VitaminDPage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [f, setF] = useState<FormState>(EMPTY);
  const [error, setError] = useState<{ text: string; findings?: VitaminDFinding[] } | null>(null);
  const errorRef = useRef<HTMLDivElement>(null);
  const ctx = useQuery({ queryKey: ['vitamin-d-context'], queryFn: async () => (await api.get<VitaminDContext>('/vitamin-d/context')).data });
  const list = useQuery({ queryKey: ['vitamin-d-designs'], queryFn: async () => (await api.get<VitaminDDesignSummary[]>('/vitamin-d/designs')).data });
  const patch = (p: Partial<FormState>) => setF((s) => ({ ...s, ...p }));

  const chooseSelf = (self: boolean) => {
    const c = ctx.data;
    if (self && c) {
      patch({ for_self: true, age: String(c.age), sex: c.sex, status: c.status, vitd: c.vitd_ng_ml?.toString() ?? '', calcium: c.calcium_mg_dl?.toString() ?? '',
        diet_type: c.diet_type, allergens: c.allergens, dose: null, conditions: [] });
    } else {
      patch({ for_self: false, age: '', status: 'not_pregnant', vitd: '', calcium: '', allergens: [], dose: null, conditions: [] });
    }
  };
  const started = useRef(false);
  useEffect(() => {
    if (ctx.data && !started.current) { started.current = true; chooseSelf(true); }
  }, [ctx.data]); // eslint-disable-line react-hooks/exhaustive-deps

  const age = Number(f.age);
  const ageOk = f.age !== '' && Number.isInteger(age) && age >= 1 && age <= 110;
  const canBePregnant = f.sex === 'female' && age >= 14 && age <= 55;
  const doseOptions = doses(ageOk ? age : 30);
  const dose = f.dose && doseOptions.some((d) => d.iu === f.dose) ? f.dose : defaultDose(ageOk ? age : 30);
  const laddooBlocked = ageOk && age < 4;
  const format = laddooBlocked && f.format === 'laddoo' ? 'milkshake' : f.format;

  const create = useMutation({
    mutationFn: async () => (await api.post<VitaminDDesign>('/vitamin-d/design', {
      for_self: f.for_self, age, sex: f.sex, status: canBePregnant ? f.status : 'not_pregnant',
      vitd_ng_ml: f.vitd === '' ? null : Number(f.vitd), calcium_mg_dl: f.calcium === '' ? null : Number(f.calcium), conditions: f.conditions,
      format, diet_type: f.diet_type, allergens: f.allergens, budget_inr: f.budget, dose_iu: dose, include_mushroom: f.mushroom,
      potency_iu_per_g: Number(f.potency), overage_pct: Number(f.overage), batch_servings: Number(f.batch),
    })).data,
    onSuccess: (d) => {
      qc.setQueryData(['vitamin-d-design', d.id], d);
      qc.invalidateQueries({ queryKey: ['vitamin-d-designs'] });
      qc.invalidateQueries({ queryKey: ['dashboard'] });
      navigate(`/app/vitamin-d/${d.id}`);
    },
    onError: (e) => {
      const info = apiError(e);
      let text = t(`errors.codes.${info.code}`, { defaultValue: info.message.startsWith('errors.') ? t(info.message) : info.message });
      if (info.code === 'IMPLAUSIBLE_VALUE') text += ` (${info.details.min}–${info.details.max} ${info.details.unit})`;
      if (info.code === 'VITD_BUDGET') text += ` ${t('vitd.form.min_budget', { amount: fmt.inr(info.details.min_budget_inr) })}`;
      setError({ text, findings: info.details.findings?.filter((x: VitaminDFinding) => x.level === 'blocked') });
    },
  });
  useEffect(() => { if (error) errorRef.current?.scrollIntoView({ block: 'center', behavior: 'smooth' }); }, [error]);

  if (ctx.isLoading) return <PageLoader />;
  const toggle = (key: 'allergens' | 'conditions', v: string) => patch({ [key]: f[key].includes(v) ? f[key].filter((x) => x !== v) : [...f[key], v] });
  const decimal = (v: string) => v.replace(',', '.').replace(/[^\d.]/g, '');

  return (
    <div>
      <PageHeader title={t('vitd.form.title')} description={t('vitd.form.subtitle')}
        actions={<ButtonLink to="/vitamin-d" variant="secondary" size="sm">{t('vitd.home.link')}</ButtonLink>} />
      <div className="grid items-start gap-6 lg:grid-cols-[1.7fr_1fr]">
        <form className="space-y-6" onSubmit={(e) => { e.preventDefault(); setError(null); create.mutate(); }}>
          <Card>
            <SectionTitle title={t('vitd.form.who')} />
            <div className="flex flex-wrap gap-2">
              <Choice selected={f.for_self} onClick={() => chooseSelf(true)}>{t('vitd.form.me')}</Choice>
              <Choice selected={!f.for_self} onClick={() => chooseSelf(false)}>{t('vitd.form.other')}</Choice>
            </div>
            <div className="mt-5 grid gap-5 sm:grid-cols-2">
              <Field label={t('vitd.form.age')}>{(id) => <Input id={id} type="number" min={1} max={110} step={1} required disabled={f.for_self} value={f.age} onChange={(e) => patch({ age: e.target.value })} />}</Field>
              <fieldset>
                <legend className="mb-1.5 text-sm font-medium">{t('vitd.form.sex')}</legend>
                <div className="flex gap-2">
                  {(['female', 'male'] as const).map((s) => (f.for_self && f.sex !== s ? null : <Choice key={s} selected={f.sex === s} onClick={() => patch({ sex: s })}>{t(`vitd.form.${s}`)}</Choice>))}
                </div>
              </fieldset>
            </div>
            {canBePregnant && (
              <fieldset className="mt-5">
                <legend className="mb-1.5 text-sm font-medium">{t('plan.pregnancy')}</legend>
                <div className="flex flex-wrap gap-2">
                  {[['not_pregnant', t('pregnancy.not_pregnant')], ['pregnant', t('vitd.form.pregnant')], ['lactating', t('pregnancy.lactating')]].map(([v, label]) => (
                    <Choice key={v} selected={f.status === v} onClick={() => patch({ status: v })}>{label}</Choice>
                  ))}
                </div>
              </fieldset>
            )}
          </Card>

          <Card>
            <SectionTitle title={t('vitd.form.health')} hint={t('vitd.form.health_hint')} />
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label={t('vitd.form.vitd')} hint={f.for_self && ctx.data?.vitd_ng_ml != null && ctx.data.labs_at ? t('vitd.form.from_report', { date: fmt.date(ctx.data.labs_at) }) : undefined}>
                {(id, d) => <Input id={id} aria-describedby={d} inputMode="decimal" suffix="ng/mL" value={f.vitd} onChange={(e) => patch({ vitd: decimal(e.target.value) })} />}
              </Field>
              <Field label={t('labs.CALCIUM')}>{(id) => <Input id={id} inputMode="decimal" suffix="mg/dL" value={f.calcium} onChange={(e) => patch({ calcium: decimal(e.target.value) })} />}</Field>
            </div>
            <fieldset className="mt-5">
              <legend className="text-sm font-medium">{t('vitd.form.conditions')}</legend>
              <p className="mb-2 mt-0.5 text-xs text-ink-muted">{t('vitd.form.conditions_hint')}</p>
              <div className="flex flex-wrap gap-2">
                {CONDITIONS.map((c) => <Choice key={c} tone="danger" selected={f.conditions.includes(c)} onClick={() => toggle('conditions', c)}>{t(`vitd.cond.${c}`)}</Choice>)}
              </div>
            </fieldset>
          </Card>

          <Card>
            <SectionTitle title={t('vitd.form.food')} />
            <div className="grid gap-3 md:grid-cols-3">
              {FORMATS.map(({ id, icon: Icon }) => (
                <button key={id} type="button" aria-pressed={format === id} disabled={id === 'laddoo' && laddooBlocked} onClick={() => patch({ format: id })}
                  className={cn('flex flex-col items-start rounded-xl border p-4 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-50', format === id ? 'border-leaf-500 bg-leaf-50' : 'border-line-strong hover:border-ink-faint')}>
                  <Icon className={cn('h-5 w-5', format === id ? 'text-leaf-700' : 'text-ink-muted')} aria-hidden />
                  <span className="mt-2 block font-semibold">{t(`vitd.format.${id}`)}</span>
                  <span className="mt-1 block text-sm leading-5 text-ink-muted">{t(`vitd.format.${id}_body`)}</span>
                </button>
              ))}
            </div>
            <fieldset className="mt-6">
              <legend className="mb-2 text-sm font-medium">{t('vitd.form.dose')}</legend>
              <div className={cn('grid gap-3', doseOptions.length > 2 ? 'sm:grid-cols-3' : 'sm:grid-cols-2')}>
                {doseOptions.map((d) => (
                  <Choice key={d.iu} selected={dose === d.iu} onClick={() => patch({ dose: d.iu })} className="py-3">
                    <span className="block text-base font-semibold tabular">{d.iu} IU <span className="font-normal text-ink-muted">({d.iu / 40} µg)</span></span>
                    <span className="mt-0.5 block text-ink-muted">{t(`vitd.dose.${d.basis}`)}</span>
                  </Choice>
                ))}
              </div>
            </fieldset>
            <fieldset className="mt-6">
              <legend className="mb-2 text-sm font-medium">{t('plan.diet')}</legend>
              <div className="flex flex-wrap gap-2">{DIETS.map((d) => <Choice key={d} selected={f.diet_type === d} onClick={() => patch({ diet_type: d, mushroom: d === 'jain' ? false : f.mushroom })}>{t(`diets.${d}`)}</Choice>)}</div>
            </fieldset>
            <fieldset className="mt-6">
              <legend className="mb-2 text-sm font-medium">{t('plan.allergies')}</legend>
              <div className="flex flex-wrap gap-2">
                {ALLERGENS.map((a) => (
                  <Choice key={a} tone="danger" selected={f.allergens.includes(a)} onClick={() => toggle('allergens', a)}>
                    {f.allergens.includes(a) && <Check className="-ml-1 mr-1 inline h-3.5 w-3.5" aria-hidden />}{t(`allergens.${a}`)}
                  </Choice>
                ))}
              </div>
            </fieldset>
            <div className="mt-6">
              <label htmlFor="vd-budget" className="flex items-center justify-between text-sm font-medium">{t('plan.budget')}<span className="font-semibold tabular text-leaf-800">{fmt.inr(f.budget)}</span></label>
              <input id="vd-budget" type="range" min={5} max={60} value={f.budget} onChange={(e) => patch({ budget: Number(e.target.value) })} className="mt-2 w-full accent-leaf-700" />
            </div>
            {f.diet_type !== 'jain' && <div className="mt-6"><Checkbox checked={f.mushroom} onChange={(v) => patch({ mushroom: v })}>{t('vitd.form.mushroom')}</Checkbox></div>}
            <details className="mt-6 rounded-xl border border-line p-4">
              <summary className="cursor-pointer text-sm font-medium">{t('vitd.form.advanced')}</summary>
              <div className="mt-4 grid gap-4 sm:grid-cols-3">
                <Field label={t('vitd.form.potency')} hint={t('vitd.form.potency_hint')}>{(id, d) => <Input id={id} aria-describedby={d} type="number" min={40000} max={1000000} step={1000} required suffix="IU/g" value={f.potency} onChange={(e) => patch({ potency: e.target.value })} />}</Field>
                <Field label={t('vitd.form.overage')}>{(id) => <Input id={id} type="number" min={0} max={30} required suffix="%" value={f.overage} onChange={(e) => patch({ overage: e.target.value })} />}</Field>
                <Field label={t('vitd.form.batch')}>{(id) => <Input id={id} type="number" min={10} max={10000} required value={f.batch} onChange={(e) => patch({ batch: e.target.value })} />}</Field>
              </div>
            </details>
          </Card>

          {error && (
            <div ref={errorRef}>
              <Alert tone="danger" title={error.findings?.length ? error.text : undefined}
                action={error.findings?.length ? <ButtonLink to="/app/learn/vitamin-d-basics" size="sm" variant="secondary" icon={<Stethoscope className="h-4 w-4" />}>{t('plan.see_doctor')}</ButtonLink> : undefined}>
                {error.findings?.length ? <Findings findings={error.findings} /> : error.text}
              </Alert>
            </div>
          )}
          <Button type="submit" size="lg" className="w-full sm:w-auto" loading={create.isPending} disabled={!ageOk}>{t('vitd.form.submit')}</Button>
        </form>

        <aside>
          <SectionTitle title={t('vitd.list.title')} />
          {!list.data?.length ? <EmptyState icon={Milk} title={t('vitd.list.empty')} /> : (
            <ul className="space-y-3">
              {list.data.map((d) => (
                <li key={d.id}>
                  <Link to={`/app/vitamin-d/${d.id}`} className="flex items-center gap-3 rounded-2xl border border-line bg-white p-4 hover:border-leaf-500">
                    <span className="min-w-0 flex-1">
                      <span className="block font-medium">{t(`vitd.format.${d.format}`)} · <span className="tabular">{d.dose_iu} IU</span></span>
                      <span className="block text-xs text-ink-muted">{d.for_self ? t('vitd.form.me') : t('vitd.for_person', { sex: t(`vitd.form.${d.sex}`), age: d.age })} · {fmt.date(d.created_at)}</span>
                    </span>
                    <ChevronRight className="h-4 w-4 shrink-0 text-ink-faint" aria-hidden />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </aside>
      </div>
    </div>
  );
};

const CHECK_LABEL: Record<string, string> = {
  ENERGY: 'checks.ENERGY_MAX', ADDED_SUGAR: 'checks.ADDED_SUGAR_CAP', SAT_FAT: 'checks.SAT_FAT_CAP', SODIUM: 'checks.SODIUM_CAP', BUDGET: 'checks.BUDGET', ALLERGENS: 'checks.ALLERGEN_FREE',
};

export const VitaminDResultPage: React.FC = () => {
  const { id } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const toast = useToast();
  const [tab, setTab] = useState('0');
  const [confirm, setConfirm] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const q = useQuery({ queryKey: ['vitamin-d-design', id], queryFn: async () => (await api.get<VitaminDDesign>(`/vitamin-d/designs/${id}`)).data });
  const del = useMutation({
    mutationFn: async () => api.delete(`/vitamin-d/designs/${id}`),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['vitamin-d-designs'] }); toast(t('vitd.res.deleted')); navigate('/app/vitamin-d', { replace: true }); },
  });
  const back = <Link to="/app/vitamin-d" className="inline-flex items-center gap-1 text-sm text-ink-muted hover:text-ink"><ChevronLeft className="h-4 w-4" />{t('vitd.form.title')}</Link>;
  if (q.isLoading) return <PageLoader />;
  if (!q.data) return <EmptyState title={t('vitd.res.not_found')} action={back} />;
  const d = q.data;
  const o = d.options[Number(tab)];
  const v = o.vitamin_d;
  const pdf = async () => {
    setDownloading(true);
    try {
      const res = await api.get(`/vitamin-d/designs/${id}/report.pdf`, { params: { option: tab }, responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url; a.download = `NutriAI_VitaminD_${d.format}.pdf`; a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      toast(t(apiError(e).status === 0 ? 'errors.network' : 'errors.generic'));
    } finally { setDownloading(false); }
  };
  const alerts = d.assessment.findings.filter((x) => x.level !== 'ok');
  const notes = d.assessment.findings.filter((x) => x.level === 'ok');

  return (
    <div>
      <PageHeader back={back} title={t(`vitd.format.${d.format}`)}
        description={<>{t('vitd.for_person', { sex: t(`vitd.form.${d.request.sex}`), age: d.request.age })} · {t('vitd.res.per_day')} · {d.liquid_ml ? t('vitd.res.serve', { g: d.serving_g, ml: d.liquid_ml }) : t('vitd.res.serve_piece', { g: d.serving_g })}</>}
        actions={<>
          <Button variant="quiet" size="sm" icon={<Trash2 className="h-4 w-4" />} onClick={() => setConfirm(true)}>{t('common.delete')}</Button>
          <Button size="sm" loading={downloading} icon={<Download className="h-4 w-4" />} onClick={pdf}>{t('products.pdf')}</Button>
        </>} />

      <div className="space-y-6">
        {alerts.length > 0 && <Alert tone="caution"><Findings findings={alerts} /></Alert>}
        {notes.length > 0 && <Alert tone="neutral"><Findings findings={notes} /></Alert>}

        {d.options.length > 1 && (
          <Tabs value={tab} onChange={setTab} tabs={d.options.map((x, i) => ({ id: String(i), label: <>{t(`vitd.strategy.${x.strategy}`)} <span className="font-normal text-ink-muted tabular">{fmt.inr(x.cost_per_serving_inr, 1)}</span></> }))} />
        )}

        <Card>
          <dl className="grid gap-6 md:grid-cols-3 md:divide-x md:divide-line">
            <div>
              <dt className="flex items-center gap-2 text-sm text-ink-muted">{t('vitd.res.label')}<Badge tone={statusTone(d.assessment.status)}>{t(`vitd.status.${d.assessment.status}`)}</Badge></dt>
              <dd className="mt-1 font-display text-4xl font-semibold text-millet-600 tabular">{v.label_iu} <span className="text-xl">IU</span></dd>
              <dd className="mt-1 text-sm text-ink-soft">{fmt.num(v.label_ug, 1)} µg · {t('vitd.res.pct_rda', { pct: v.pct_rda })}</dd>
            </div>
            <div className="md:pl-6">
              <dt className="text-sm text-ink-muted">{t('vitd.res.premix')}</dt>
              <dd className="mt-1 font-display text-4xl font-semibold tabular">{fmt.num(v.mg_per_serving, 2)} <span className="text-xl">mg</span></dd>
              <dd className="mt-1 text-sm text-ink-soft">{t('vitd.res.premix_batch', { g: fmt.num(v.g_per_batch, 3), n: fmt.num(v.batch_servings, 0), pct: v.overage_pct })}</dd>
            </div>
            <div className="md:pl-6">
              <dt className="text-sm text-ink-muted">{t('vitd.res.margin')}</dt>
              <dd className="mt-3"><Meter value={v.worst_case_iu} max={v.tul_iu} label={t('vitd.res.margin')} /></dd>
              <dd className="mt-3 text-sm text-ink-soft">{t('vitd.res.margin_body', { worst: fmt.num(v.worst_case_iu, 0), tul: fmt.num(v.tul_iu, 0) })}</dd>
            </div>
          </dl>
        </Card>

        <Card>
          <SectionTitle title={t('vitd.res.recipe')} hint={t('products.recipe_hint', { g: d.serving_g })} />
          <CompositionBar key={tab} showLegend={false} serving={d.serving_g} parts={o.ingredients} />
          <div className="mt-5 overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-line-strong text-left text-ink-muted">
                <tr>
                  <th className="py-2.5 pr-3 font-medium">{t('products.ingredient')}</th>
                  <th className="py-2.5 pr-3 text-right font-medium">{t('products.grams')}</th>
                  <th className="py-2.5 pr-3 text-right font-medium max-md:hidden">{t('vitd.res.per_batch', { n: fmt.num(v.batch_servings, 0) })}</th>
                  <th className="hidden py-2.5 pl-3 font-medium md:table-cell">{t('vitd.res.source')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {o.ingredients.map((i) => (
                  <tr key={i.name}>
                    <td className="py-2.5 pr-3 font-medium">{ingredientName(i)}</td>
                    <td className="py-2.5 pr-3 text-right tabular">{fmt.num(i.grams_per_serving)} g<span className="block whitespace-nowrap text-2xs text-ink-muted md:hidden">{t('vitd.res.per_batch', { n: fmt.num(v.batch_servings, 0) })}: {fmt.num(i.g_per_batch, 0)} g</span></td>
                    <td className="py-2.5 pr-3 text-right tabular max-md:hidden">{fmt.num(i.g_per_batch, 0)} g</td>
                    <td className="hidden py-2.5 pl-3 text-xs text-ink-muted md:table-cell">{i.source_ref}</td>
                  </tr>
                ))}
                <tr className="bg-millet-50">
                  <td className="py-2.5 pr-3 font-medium">{t('vitd.res.premix_name')}</td>
                  <td className="py-2.5 pr-3 text-right tabular">{fmt.num(v.mg_per_serving, 2)} mg<span className="block whitespace-nowrap text-2xs text-ink-muted md:hidden">{t('vitd.res.per_batch', { n: fmt.num(v.batch_servings, 0) })}: {fmt.num(v.g_per_batch, 3)} g</span></td>
                  <td className="py-2.5 pr-3 text-right tabular max-md:hidden">{fmt.num(v.g_per_batch, 3)} g</td>
                  <td className="hidden py-2.5 pl-3 text-xs text-ink-muted md:table-cell">{fmt.num(v.potency_iu_per_g, 0)} IU/g</td>
                </tr>
              </tbody>
            </table>
          </div>
        </Card>

        <div className="grid items-start gap-6 lg:grid-cols-2">
          <Card>
            <SectionTitle title={t('products.nutrition')} hint={t('nutrients.per_serving')} />
            <dl className="divide-y divide-line text-sm">
              {o.nutrients.map((n) => (
                <div key={n.key} className="grid grid-cols-[1fr_auto_4.5rem] gap-3 py-2">
                  <dt>{t(`nutrients.${n.key}`)}</dt>
                  <dd className="tabular">{fmt.num(n.per_serving)} {n.unit}</dd>
                  <dd className="text-right tabular text-ink-muted">{n.pct_rda != null ? `${n.pct_rda}%` : '–'}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-3 text-xs text-ink-muted">{t('nutrients.pct_rda')}: ICMR-NIN 2020</p>
          </Card>
          <div className="space-y-6">
            <Card>
              <SectionTitle title={t('vitd.res.make')} />
              <ol className="space-y-3 text-sm">
                {t(`vitd.make.${d.format}`).split('\n').map((s, i) => (
                  <li key={i} className="flex gap-3"><span className="font-display font-semibold text-leaf-700">{i + 1}</span><span className="leading-6 text-ink-soft">{s}</span></li>
                ))}
              </ol>
            </Card>
            <Card>
              <SectionTitle title={t('products.checks')} hint={t('products.checks_hint')} />
              <ul className="divide-y divide-line text-sm">
                {o.checks.map((c) => (
                  <li key={c.code} className="flex items-center gap-3 py-2">
                    {c.passed ? <Check className="h-4 w-4 shrink-0 text-leaf-600" aria-label={t('checks.pass')} /> : <X className="h-4 w-4 shrink-0 text-danger-500" aria-label={t('checks.fail')} />}
                    <span className="flex-1">{t(CHECK_LABEL[c.code] ?? `vitd.check.${c.code}`)}</span>
                    {c.unit && <span className="text-xs text-ink-muted tabular">{c.unit === 'INR' ? `${fmt.inr(c.observed, 1)} / ${fmt.inr(c.limit)}` : `${fmt.num(c.observed)} / ${fmt.num(c.limit)} ${c.unit}`}</span>}
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        </div>
        <Alert tone="neutral">{t('vitd.res.notice')}</Alert>
      </div>

      <Modal open={confirm} onClose={() => setConfirm(false)} title={t('common.delete')}
        footer={<><Button variant="secondary" onClick={() => setConfirm(false)}>{t('common.cancel')}</Button><Button variant="danger" loading={del.isPending} onClick={() => del.mutate()}>{t('common.delete')}</Button></>}>
        <p className="text-sm text-ink-soft">{t(`vitd.format.${d.format}`)} · {d.dose_iu} IU · {fmt.date(d.created_at)}</p>
      </Modal>
    </div>
  );
};
