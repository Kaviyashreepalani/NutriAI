import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FileCheck2, Keyboard, CircleSlash, Upload, Stethoscope, Check } from 'lucide-react';
import { api, apiError } from '../../lib/api';
import { cn, fmt, tx } from '../../lib/format';
import type { Assessment, FormatOption, ProfileData, Recommendation, Report } from '../../lib/types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Alert, PageLoader, Spinner } from '../../components/ui/Feedback';
import { Choice, Field, Input, Select } from '../../components/ui/Form';
import { FindingList, SeverityBadge, SafetyBanner, MedicalNotice } from '../../components/domain/Safety';
import { CompositionBar } from '../../components/domain/CompositionBar';
import { ReasonList } from '../../components/domain/Reasons';
import { StrategyBadge } from '../../components/domain/ProductCard';
import { UploadBox, LAB_UNITS } from './Reports';

const MANUAL = ['HB', 'FERRITIN', 'MCV', 'RBC', 'B12', 'FOLATE', 'VITD'];
const PREGNANCY = ['not_pregnant', 'pregnant_trimester_1', 'pregnant_trimester_2', 'pregnant_trimester_3', 'lactating'];
const DIETS = ['vegetarian', 'vegan', 'eggetarian', 'jain', 'non_vegetarian'];
const ALLERGENS = ['peanut', 'tree_nut', 'dairy', 'gluten', 'sesame', 'soy'];

const Steps: React.FC<{ step: number }> = ({ step }) => {
  const { t } = useTranslation();
  const labels = [t('plan.s1'), t('plan.s2'), t('plan.s3'), t('plan.s4')];
  return (
    <ol className="mb-8 grid grid-cols-4 gap-2" aria-label={t('plan.progress')}>
      {labels.map((l, i) => (
        <li key={l} aria-current={i === step ? 'step' : undefined}>
          <div className={cn('h-1.5 rounded-full', i <= step ? 'bg-leaf-700' : 'bg-line')} />
          <p className={cn('mt-2 hidden text-xs sm:block', i === step ? 'font-semibold text-ink' : 'text-ink-muted')}>{t('plan.step_of', { n: i + 1 })} · {l}</p>
        </li>
      ))}
    </ol>
  );
};

export const PlanWizard: React.FC = () => {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [params, setParams] = useSearchParams();
  const [step, setStep] = useState(0);
  const [source, setSource] = useState<'report' | 'upload' | 'manual' | 'none'>(params.get('report') ? 'report' : 'report');
  const [reportId, setReportId] = useState<string | null>(params.get('report'));
  const [manual, setManual] = useState<Record<string, string>>({});
  const [pregnancy, setPregnancy] = useState('not_pregnant');
  const [assessment, setAssessment] = useState<Assessment | null>(null);
  const [prefs, setPrefs] = useState<{ diet: string; allergens: string[]; budget: number; format: string }>({ diet: 'vegetarian', allergens: [], budget: 30, format: 'bars' });
  const [results, setResults] = useState<Recommendation[] | null>(null);
  const [error, setError] = useState('');

  const reports = useQuery({ queryKey: ['reports'], queryFn: async () => (await api.get<Report[]>('/reports')).data });
  const profile = useQuery({ queryKey: ['profile'], queryFn: async () => (await api.get<ProfileData>('/profile')).data });
  const formats = useQuery({ queryKey: ['formats'], queryFn: async () => (await api.get<FormatOption[]>('/public/formats')).data });
  const confirmed = useMemo(() => (reports.data || []).filter((r) => r.status === 'confirmed'), [reports.data]);

  useEffect(() => {
    if (profile.data) {
      const p = profile.data.preferences;
      setPrefs((s) => ({ ...s, diet: p.diet_type, allergens: p.allergens, budget: Math.round(p.budget_per_serving_inr || 30) }));
      setPregnancy(p.pregnancy_status || 'not_pregnant');
    }
  }, [profile.data]);
  useEffect(() => {
    if (!reportId && confirmed.length) setReportId(confirmed[0].id);
    if (!confirmed.length && reports.isSuccess && source === 'report' && !params.get('report')) setSource('upload');
  }, [confirmed, reportId, reports.isSuccess]); // eslint-disable-line

  const errMsg = (e: unknown) => {
    const info = apiError(e);
    return t(`errors.codes.${info.code}`, { defaultValue: info.message.startsWith('errors.') ? t(info.message) : info.message });
  };

  const assess = useMutation({
    mutationFn: async () => {
      const body: Record<string, any> = { pregnancy_status: pregnancy };
      if (source === 'report' && reportId) body.report_id = reportId;
      if (source === 'manual') body.manual_labs = Object.fromEntries(Object.entries(manual).filter(([, v]) => v !== '').map(([k, v]) => [k, Number(v)]));
      return (await api.post<Assessment>('/assessments', body)).data;
    },
    onSuccess: (a) => { setAssessment(a); setError(''); setStep(1); },
    onError: (e) => setError(errMsg(e)),
  });

  const generate = useMutation({
    mutationFn: async () => {
      await api.patch('/profile', { diet_type: prefs.diet, allergens: prefs.allergens, budget_per_serving_inr: prefs.budget, pregnancy_status: pregnancy });
      return (await api.post('/formulations/generate', {
        assessment_id: assessment!.id, format_slug: prefs.format, budget_per_serving_inr: prefs.budget,
        diet_type: prefs.diet, allergens: prefs.allergens, language: i18n.language.slice(0, 2),
      })).data as { recommendations: Recommendation[] };
    },
    onSuccess: (d) => {
      setResults(d.recommendations);
      setError('');
      setStep(3);
      qc.invalidateQueries({ queryKey: ['dashboard'] });
      qc.invalidateQueries({ queryKey: ['recommendations'] });
      qc.invalidateQueries({ queryKey: ['profile'] });
    },
    onError: (e) => setError(errMsg(e)),
  });

  if (profile.isLoading || reports.isLoading) return <PageLoader />;
  const age = profile.data?.user.age ?? 0;
  const manualValid = source !== 'manual' || (manual.HB && !Number.isNaN(Number(manual.HB)));

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader title={t('plan.title')} description={t('plan.subtitle')} />
      <Steps step={step} />
      {error && <Alert tone="danger" className="mb-4">{error}</Alert>}

      {step === 0 && (
        <Card>
          <SectionTitle title={t('plan.health_title')} hint={t('plan.health_hint')} />
          <div className="grid gap-3 sm:grid-cols-2">
            {[
              { id: 'report', icon: FileCheck2, title: t('plan.src_report'), sub: confirmed.length ? t('plan.src_report_sub', { count: confirmed.length }) : t('plan.src_report_none'), disabled: !confirmed.length },
              { id: 'upload', icon: Upload, title: t('plan.src_upload'), sub: t('plan.src_upload_sub') },
              { id: 'manual', icon: Keyboard, title: t('plan.src_manual'), sub: t('plan.src_manual_sub') },
              { id: 'none', icon: CircleSlash, title: t('plan.src_none'), sub: t('plan.src_none_sub') },
            ].map((o) => (
              <button key={o.id} type="button" disabled={o.disabled} onClick={() => setSource(o.id as any)} aria-pressed={source === o.id}
                className={cn('flex gap-3 rounded-xl border p-4 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-50',
                  source === o.id ? 'border-leaf-500 bg-leaf-50' : 'border-line-strong hover:border-ink-faint')}>
                <o.icon className={cn('mt-0.5 h-5 w-5 shrink-0', source === o.id ? 'text-leaf-700' : 'text-ink-muted')} aria-hidden />
                <span><span className="block font-semibold">{o.title}</span><span className="block text-sm text-ink-muted">{o.sub}</span></span>
              </button>
            ))}
          </div>

          <div className="mt-6">
            {source === 'report' && confirmed.length > 0 && (
              <Field label={t('plan.which_report')}>{(id) => (
                <Select id={id} value={reportId ?? ''} onChange={(e) => { setReportId(e.target.value); setParams({ report: e.target.value }); }}>
                  {confirmed.map((r) => <option key={r.id} value={r.id}>{(r.lab_name || r.original_filename)} · {fmt.date(r.report_date || r.uploaded_at)}{r.key_values?.HB ? ` · Hb ${r.key_values.HB}` : ''}</option>)}
                </Select>
              )}</Field>
            )}
            {source === 'upload' && (
              <div>
                <UploadBox onUploaded={(r) => navigate(`/app/reports/${r.id}`)} />
                <p className="mt-2 text-sm text-ink-muted">{t('plan.upload_then')}</p>
              </div>
            )}
            {source === 'manual' && (
              <div className="grid gap-4 sm:grid-cols-3">
                {MANUAL.map((c) => (
                  <Field key={c} label={`${t(`labs.${c}`)}${c === 'HB' ? '' : ` (${t('common.optional')})`}`}>
                    {(id) => <Input id={id} inputMode="decimal" value={manual[c] ?? ''} onChange={(e) => setManual({ ...manual, [c]: e.target.value.replace(',', '.') })} suffix={LAB_UNITS[c]} />}
                  </Field>
                ))}
              </div>
            )}
            {source === 'none' && <Alert tone="neutral">{t('plan.none_note')}</Alert>}
          </div>

          {age >= 14 && (
            <Field label={t('plan.pregnancy')} className="mt-6 max-w-sm">{(id) => (
              <Select id={id} value={pregnancy} onChange={(e) => setPregnancy(e.target.value)}>
                {PREGNANCY.map((p) => <option key={p} value={p}>{t(`pregnancy.${p}`)}</option>)}
              </Select>
            )}</Field>
          )}

          {source !== 'upload' && (
            <div className="mt-8 flex justify-end">
              <Button loading={assess.isPending} disabled={!manualValid || (source === 'report' && !reportId)} onClick={() => assess.mutate()}>{t('plan.check_results')}</Button>
            </div>
          )}
        </Card>
      )}

      {step === 1 && assessment && (
        <Card>
          <SectionTitle title={t('plan.result_title')} hint={t('plan.result_hint')} />
          <div className="mb-4 flex flex-wrap items-center gap-3">
            <SeverityBadge severity={assessment.anaemia_severity} />
            {assessment.labs_used.HB != null && <span className="text-sm text-ink-soft">{t('labs.HB')}: <strong className="tabular text-haem-600">{fmt.num(assessment.labs_used.HB)} g/dL</strong></span>}
            <span className="text-sm text-ink-muted">{t(`lifestage.${assessment.life_stage}`, { defaultValue: assessment.life_stage })}</span>
          </div>
          <SafetyBanner assessment={assessment} />
          <div className="mt-4"><FindingList findings={assessment.findings} /></div>
          {assessment.nutrient_targets?.iron_min_mg != null && (
            <div className="mt-4 rounded-xl bg-paper p-4 text-sm text-ink-soft">
              {t('plan.targets_line', { min: fmt.num(assessment.nutrient_targets.iron_min_mg), max: fmt.num(assessment.nutrient_targets.iron_max_mg), vitc: fmt.num(assessment.nutrient_targets.vit_c_min_mg, 0) })}
              {!assessment.nutrient_targets.rda_verified && <span className="mt-1 block text-xs text-ink-muted">{t('plan.rda_draft')}</span>}
            </div>
          )}
          <div className="mt-8 flex flex-wrap justify-between gap-3">
            <Button variant="secondary" onClick={() => setStep(0)}>{t('common.back')}</Button>
            {assessment.generation_allowed
              ? <Button onClick={() => setStep(2)}>{t('plan.continue_prefs')}</Button>
              : <ButtonLink to="/app/learn/when-to-see-a-doctor" icon={<Stethoscope className="h-4 w-4" />}>{t('plan.see_doctor')}</ButtonLink>}
          </div>
        </Card>
      )}

      {step === 2 && (
        <Card>
          <SectionTitle title={t('plan.prefs_title')} hint={t('plan.prefs_hint')} />
          <fieldset>
            <legend className="mb-2 text-sm font-medium">{t('plan.diet')}</legend>
            <div className="flex flex-wrap gap-2">{DIETS.map((d) => <Choice key={d} selected={prefs.diet === d} onClick={() => setPrefs({ ...prefs, diet: d })}>{t(`diets.${d}`)}</Choice>)}</div>
          </fieldset>
          <fieldset className="mt-6">
            <legend className="mb-2 text-sm font-medium">{t('plan.allergies')}</legend>
            <div className="flex flex-wrap gap-2">
              {ALLERGENS.map((a) => (
                <Choice key={a} tone="danger" selected={prefs.allergens.includes(a)}
                  onClick={() => setPrefs({ ...prefs, allergens: prefs.allergens.includes(a) ? prefs.allergens.filter((x) => x !== a) : [...prefs.allergens, a] })}>
                  {prefs.allergens.includes(a) && <Check className="-ml-1 mr-1 inline h-3.5 w-3.5" aria-hidden />}{t(`allergens.${a}`)}
                </Choice>
              ))}
            </div>
            <p className="mt-2 text-xs text-ink-muted">{t('plan.allergies_hint')}</p>
          </fieldset>
          <div className="mt-6">
            <label htmlFor="budget" className="flex items-center justify-between text-sm font-medium">{t('plan.budget')}<span className="font-semibold tabular text-leaf-800">{fmt.inr(prefs.budget)}</span></label>
            <input id="budget" type="range" min={8} max={60} step={1} value={prefs.budget} onChange={(e) => setPrefs({ ...prefs, budget: Number(e.target.value) })} className="mt-2 w-full accent-leaf-700" />
            <div className="flex justify-between text-xs text-ink-muted"><span>{fmt.inr(8)}</span><span>{fmt.inr(60)}</span></div>
          </div>
          <fieldset className="mt-6">
            <legend className="mb-2 text-sm font-medium">{t('plan.format')}</legend>
            {formats.isLoading ? <Spinner /> : (
              <div className="grid gap-3 sm:grid-cols-2">
                {(formats.data || []).map((f) => (
                  <button key={f.slug} type="button" aria-pressed={prefs.format === f.slug} onClick={() => setPrefs({ ...prefs, format: f.slug })}
                    className={cn('rounded-xl border p-4 text-left transition-colors', prefs.format === f.slug ? 'border-leaf-500 bg-leaf-50' : 'border-line-strong hover:border-ink-faint')}>
                    <span className="flex items-baseline justify-between gap-2"><span className="font-semibold">{tx(f.name)}</span><span className="text-xs text-ink-muted">{f.serving_size_g} g</span></span>
                    <span className="mt-1 block text-sm text-ink-muted">{tx(f.description)}</span>
                  </button>
                ))}
              </div>
            )}
          </fieldset>
          <p className="mt-6 text-xs text-ink-muted">{t('plan.saved_note')}</p>
          <div className="mt-4 flex flex-wrap justify-between gap-3">
            <Button variant="secondary" onClick={() => setStep(1)}>{t('common.back')}</Button>
            <Button loading={generate.isPending} onClick={() => generate.mutate()}>{generate.isPending ? t('plan.generating') : t('plan.generate')}</Button>
          </div>
        </Card>
      )}

      {step === 3 && results && (
        <div className="space-y-4">
          <Alert tone="success" title={t('plan.done_title', { count: results.length })}>{t('plan.done_body')}</Alert>
          {results.map((r) => {
            const f = r.formulation;
            const exp = r.explanation[i18n.language.slice(0, 2)] || r.explanation.en || Object.values(r.explanation).find((x: any) => x?.summary);
            return (
              <Card key={r.id}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-xs text-ink-muted">{t('plan.option', { n: r.rank })} · {tx(f.format.name)} · {fmt.num(f.serving_size_g, 0)} g</p>
                    <h3 className="mt-0.5 font-display text-xl font-semibold">{tx(f.name)}</h3>
                  </div>
                  <div className="flex items-center gap-2"><StrategyBadge strategy={f.strategy} />{r.rank === 1 && <span className="text-xs font-semibold text-leaf-700">{t('plan.best_match')}</span>}</div>
                </div>
                <div className="mt-4"><CompositionBar parts={f.ingredients} serving={f.serving_size_g} compact /></div>
                <dl className="mt-4 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
                  <div><dt className="text-xs text-ink-muted">{t('pairing.iron')}</dt><dd className="font-semibold tabular text-haem-600">{fmt.num(f.iron_mg)} mg</dd></div>
                  <div><dt className="text-xs text-ink-muted">{t('pairing.vitc')}</dt><dd className="font-semibold tabular text-amla-600">{fmt.num(f.vit_c_mg, 0)} mg</dd></div>
                  <div><dt className="text-xs text-ink-muted">{t('pairing.absorbable')}</dt><dd className="font-semibold tabular">{fmt.num(f.absorbable_iron_mg, 2)} mg</dd></div>
                  <div><dt className="text-xs text-ink-muted">{t('product.per_serving')}</dt><dd className="font-semibold tabular">{fmt.inr(f.cost_per_serving_inr, 1)}</dd></div>
                </dl>
                {exp?.summary && <p className="mt-4 text-sm leading-6 text-ink-soft">{exp.summary}</p>}
                <div className="mt-4"><ReasonList reasons={r.reasons.filter((x) => ['ALLERGENS_EXCLUDED', 'SOFT_GOAL_SHORT', 'IRON_DAMPENED'].includes(x.code)).slice(0, 4)} /></div>
                <div className="mt-5 flex flex-wrap gap-2">
                  <ButtonLink to={`/app/products/${r.id}`}>{t('plan.view_details')}</ButtonLink>
                </div>
              </Card>
            );
          })}
          <div className="flex flex-wrap justify-between gap-3">
            <Button variant="secondary" onClick={() => setStep(2)}>{t('plan.change_prefs')}</Button>
            {results.length >= 2 && <ButtonLink variant="secondary" to={`/app/products/compare?ids=${results.map((r) => r.id).join(',')}`}>{t('plan.compare_all')}</ButtonLink>}
          </div>
          <MedicalNotice />
        </div>
      )}
      {step !== 3 && <MedicalNotice className="mt-6" />}
    </div>
  );
};
