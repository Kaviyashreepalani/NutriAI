import React, { useMemo, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bookmark, BookmarkCheck, ChevronLeft, Download, ShoppingCart, PlayCircle, Package, Sparkles, X, Check } from 'lucide-react';
import { api, apiError } from '../../lib/api';
import { cn, fmt, ingredientName, tx } from '../../lib/format';
import type { Recommendation } from '../../lib/types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Alert, Badge, EmptyState, PageLoader } from '../../components/ui/Feedback';
import { Tabs } from '../../components/ui/Tabs';
import { useToast } from '../../components/ui/Toast';
import { CompositionBar } from '../../components/domain/CompositionBar';
import { PairingMeter } from '../../components/domain/PairingMeter';
import { ReasonList } from '../../components/domain/Reasons';
import { MedicalNotice } from '../../components/domain/Safety';
import { ProductSummary, StrategyBadge } from '../../components/domain/ProductCard';
import { colorFor } from '../../components/domain/composition';

export const ProductsPage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [tab, setTab] = useState('all');
  const [picked, setPicked] = useState<string[]>([]);
  const { data, isLoading } = useQuery({ queryKey: ['recommendations', tab], queryFn: async () => (await api.get<Recommendation[]>(`/recommendations${tab === 'saved' ? '?saved=true' : ''}`)).data });
  const toggle = (id: string) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : p.length < 3 ? [...p, id] : p));

  return (
    <div>
      <PageHeader title={t('products.title')} description={t('products.subtitle')} actions={!!data?.length && <ButtonLink to="/app/plan/new" icon={<Sparkles className="h-4 w-4" />}>{t('dashboard.new_plan')}</ButtonLink>} />
      <Tabs className="mb-6" value={tab} onChange={setTab} tabs={[{ id: 'all', label: t('products.all') }, { id: 'saved', label: t('products.saved') }]} />
      {isLoading ? <PageLoader /> : !data?.length ? (
        <EmptyState icon={Package} title={tab === 'saved' ? t('products.empty_saved') : t('products.empty_title')} action={tab === 'all' && <ButtonLink to="/app/plan/new">{t('dashboard.new_plan')}</ButtonLink>}>
          {tab === 'all' && t('products.empty_body')}
        </EmptyState>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {data.map((r) => (
            <Card key={r.id} className={cn('relative', picked.includes(r.id) && 'border-leaf-500 ring-2 ring-leaf-100')}>
              <ProductSummary f={r.formulation} footer={
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs text-ink-muted">{fmt.date(r.generated_at)}{r.saved && <BookmarkCheck className="ml-1 inline h-3.5 w-3.5 text-leaf-700" />}</span>
                  <div className="flex gap-2">
                    <Button size="sm" variant={picked.includes(r.id) ? 'primary' : 'quiet'} onClick={() => toggle(r.id)} aria-pressed={picked.includes(r.id)}>
                      {picked.includes(r.id) ? <Check className="h-4 w-4" /> : null}{t('products.compare')}
                    </Button>
                    <ButtonLink size="sm" variant="secondary" to={`/app/products/${r.id}`}>{t('common.open')}</ButtonLink>
                  </div>
                </div>
              } />
            </Card>
          ))}
        </div>
      )}
      {picked.length >= 2 && (
        <div className="fixed inset-x-0 bottom-20 z-30 flex justify-center px-4 lg:bottom-6 lg:pl-64">
          <div className="flex items-center gap-3 rounded-2xl bg-ink px-4 py-3 text-sm text-white shadow-pop">
            {t('products.selected', { count: picked.length })}
            <Button size="sm" className="bg-white text-ink hover:bg-paper" onClick={() => navigate(`/app/products/compare?ids=${picked.join(',')}`)}>{t('products.compare_now')}</Button>
            <button onClick={() => setPicked([])} className="rounded-lg p-1 hover:bg-white/10" aria-label={t('common.clear')}><X className="h-4 w-4" /></button>
          </div>
        </div>
      )}
    </div>
  );
};

const NutrientTable: React.FC<{ rows: Recommendation['formulation']['nutrients'] }> = ({ rows }) => {
  const { t } = useTranslation();
  return (
    <table className="w-full text-sm">
      <thead className="text-left text-xs text-ink-muted">
        <tr><th className="pb-2 font-medium">{t('nutrients.name')}</th><th className="pb-2 text-right font-medium">{t('nutrients.per_serving')}</th><th className="hidden pb-2 text-right font-medium sm:table-cell">{t('nutrients.per_100g')}</th><th className="pb-2 text-right font-medium">{t('nutrients.pct_rda')}</th></tr>
      </thead>
      <tbody className="divide-y divide-line">
        {rows.map((n) => (
          <tr key={n.key} className={cn(n.key === 'iron' && 'text-haem-700', n.key === 'vit_c' && 'text-amla-600')}>
            <td className="py-2">{t(`nutrients.${n.key}`)}</td>
            <td className="py-2 text-right tabular">{fmt.num(n.per_serving, n.unit === 'µg' ? 2 : 1)} {n.unit}</td>
            <td className="hidden py-2 text-right tabular text-ink-muted sm:table-cell">{fmt.num(n.per_100g)} {n.unit}</td>
            <td className="py-2 text-right tabular">{n.pct_rda != null ? `${n.pct_rda}%` : '–'}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
};

export const ProductDetailPage: React.FC = () => {
  const { id } = useParams();
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const toast = useToast();
  const navigate = useNavigate();
  const lang = i18n.language.slice(0, 2);
  const key = ['recommendation', id, lang];
  const { data: r, isLoading, error } = useQuery({ queryKey: key, queryFn: async () => (await api.get<Recommendation>(`/recommendations/${id}?language=${lang}`)).data });
  const save = useMutation({ mutationFn: async () => (await api.post(`/recommendations/${id}/save`)).data, onSuccess: (d) => {
    qc.setQueryData(key, (old: Recommendation | undefined) => old && { ...old, saved: d.saved });
    qc.invalidateQueries({ queryKey: ['recommendations'] });
    toast(d.saved ? t('products.saved_toast') : t('products.unsaved_toast'));
  } });
  const cart = useMutation({ mutationFn: async () => (await api.post('/cart/items', { formulation_id: r!.formulation.id, quantity: 1 })).data, onSuccess: (d) => {
    qc.setQueryData(['cart'], d);
    toast(t('shop.added'));
  }, onError: (e) => toast(apiError(e).message, 'error') });
  const plan = useMutation({ mutationFn: async () => (await api.post('/progress/plans', { recommendation_id: id })).data, onSuccess: () => {
    qc.invalidateQueries({ queryKey: ['progress'] });
    qc.invalidateQueries({ queryKey: ['dashboard'] });
    navigate('/app/progress');
  } });
  const [downloading, setDownloading] = useState(false);
  const pdf = async () => {
    setDownloading(true);
    try {
      const res = await api.get(`/recommendations/${id}/report.pdf`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `NutriAI_${r?.formulation.code}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } finally { setDownloading(false); }
  };

  if (isLoading) return <PageLoader />;
  if (error || !r) return <EmptyState title={t('products.not_found')} action={<ButtonLink to="/app/products">{t('products.title')}</ButtonLink>} />;
  const f = r.formulation;
  const exp = r.explanation[lang] || r.explanation.en;
  const bio = f.bioavailability || {};
  const checks = f.validation?.checks || [];

  return (
    <div>
      <PageHeader
        back={<Link to="/app/products" className="inline-flex items-center gap-1 text-sm text-ink-muted hover:text-ink"><ChevronLeft className="h-4 w-4" />{t('products.title')}</Link>}
        title={tx(f.name)}
        description={<span className="flex flex-wrap items-center gap-2">{tx(f.format.name)} · {fmt.num(f.serving_size_g, 0)} g · {fmt.inr(f.cost_per_serving_inr, 1)} {t('product.per_serving_lower')}<StrategyBadge strategy={f.strategy} /></span>}
        actions={<>
          <Button variant="secondary" size="sm" onClick={() => save.mutate()} loading={save.isPending} icon={r.saved ? <BookmarkCheck className="h-4 w-4" /> : <Bookmark className="h-4 w-4" />}>{r.saved ? t('products.saved_btn') : t('products.save')}</Button>
          <Button variant="secondary" size="sm" onClick={pdf} loading={downloading} icon={<Download className="h-4 w-4" />}>{t('products.pdf')}</Button>
          <Button variant="secondary" size="sm" onClick={() => cart.mutate()} loading={cart.isPending} icon={<ShoppingCart className="h-4 w-4" />}>{t('shop.add_to_cart')}</Button>
          <Button size="sm" onClick={() => plan.mutate()} loading={plan.isPending} icon={<PlayCircle className="h-4 w-4" />}>{t('products.start_plan')}</Button>
        </>}
      />

      <div className="grid gap-6 lg:grid-cols-[1.5fr_1fr]">
        <div className="space-y-6">
          <Card>
            <SectionTitle title={t('products.recipe')} hint={t('products.recipe_hint', { g: fmt.num(f.serving_size_g, 0) })} />
            <CompositionBar parts={f.ingredients} serving={f.serving_size_g} />
          </Card>
          <Card>
            <SectionTitle title={t('products.pairing')} />
            <PairingMeter iron={f.iron_mg} ironMin={f.targets?.iron_min_mg} ironMax={f.targets?.iron_max_mg} vitC={f.vit_c_mg} ratio={bio.vit_c_iron_molar_ratio} absorbable={bio.absorbable_iron_mg} absorptionPct={bio.estimated_absorption_pct} />
            <p className="mt-4 text-xs text-ink-muted">{t('products.bio_note')}</p>
          </Card>
          <Card>
            <SectionTitle title={t('products.ingredients')} />
            <div className="-mx-1 overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-ink-muted">
                  <tr><th className="px-1 pb-2 font-medium">{t('products.ingredient')}</th><th className="px-1 pb-2 text-right font-medium">{t('products.grams')}</th><th className="px-1 pb-2 text-right font-medium">{t('pairing.iron')}</th><th className="hidden px-1 pb-2 text-right font-medium sm:table-cell">{t('pairing.vitc')}</th><th className="hidden px-1 pb-2 font-medium md:table-cell">{t('products.role')}</th><th className="px-1 pb-2 text-right font-medium">{t('products.cost')}</th></tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {f.ingredients.map((i) => (
                    <tr key={i.ingredient_id}>
                      <td className="px-1 py-2"><span className="mr-2 inline-block h-2.5 w-2.5 rounded-sm align-middle" style={{ backgroundColor: colorFor(i.category) }} />{ingredientName(i)}</td>
                      <td className="px-1 py-2 text-right tabular">{fmt.num(i.grams_per_serving)} g</td>
                      <td className="px-1 py-2 text-right tabular">{fmt.num(i.iron_mg, 2)}</td>
                      <td className="hidden px-1 py-2 text-right tabular sm:table-cell">{fmt.num(i.vit_c_mg)}</td>
                      <td className="hidden px-1 py-2 text-ink-muted md:table-cell">{t(`purpose.${i.purpose}`)}</td>
                      <td className="px-1 py-2 text-right tabular">{fmt.inr(i.cost_inr, 2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
          <Card>
            <SectionTitle title={t('products.nutrition')} hint={t('products.nutrition_hint')} />
            <NutrientTable rows={f.nutrients} />
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <SectionTitle title={t('products.why')} />
            {exp?.summary && <p className="mb-4 leading-7 text-ink-soft">{exp.summary}</p>}
            {exp?.highlights?.length > 0 && <ul className="mb-4 list-disc space-y-1 pl-5 text-sm text-ink-soft">{exp.highlights.map((h, i) => <li key={i}>{h}</li>)}</ul>}
            <ReasonList reasons={r.reasons} />
            {exp?.tip && <Alert tone="info" className="mt-4">{exp.tip}</Alert>}
            <p className="mt-3 text-xs text-ink-muted">{exp?.generated_by === 'ai' ? t('products.by_ai') : t('products.by_template')}</p>
          </Card>
          <Card>
            <SectionTitle title={t('products.checks')} hint={t('products.checks_hint')} />
            <ul className="space-y-2 text-sm">
              {checks.map((c) => (
                <li key={c.code} className="flex items-center justify-between gap-3">
                  <span className="text-ink-soft">{t(`checks.${c.code}`)}</span>
                  {c.passed ? <Badge tone="success">{t('checks.pass')}</Badge> : c.hard ? <Badge tone="danger">{t('checks.fail')}</Badge> : <Badge tone="caution">{t('checks.short')}</Badge>}
                </li>
              ))}
            </ul>
          </Card>
          <Card>
            <SectionTitle title={t('products.how_to_eat')} />
            <p className="text-sm text-ink-soft">{tx(f.preparation_instructions)}</p>
            <p className="mt-3 text-sm text-ink-soft">{tx(f.storage_instructions)}</p>
          </Card>
          <Alert tone="neutral">{t('products.data_notice')}</Alert>
          <MedicalNotice />
        </div>
      </div>
    </div>
  );
};

export const ComparePage: React.FC = () => {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const ids = params.get('ids') || '';
  const { data, isLoading, error } = useQuery({ queryKey: ['compare', ids], queryFn: async () => (await api.get<Recommendation[]>(`/recommendations/compare?ids=${ids}`)).data, enabled: !!ids });
  const rows = useMemo(() => [
    { label: t('products.serving'), get: (r: Recommendation) => `${fmt.num(r.formulation.serving_size_g, 0)} g` },
    { label: t('pairing.iron'), get: (r: Recommendation) => `${fmt.num(r.formulation.iron_mg)} mg`, best: (r: Recommendation) => r.formulation.iron_mg, higher: true },
    { label: t('pairing.vitc'), get: (r: Recommendation) => `${fmt.num(r.formulation.vit_c_mg, 0)} mg` },
    { label: t('pairing.absorbable'), get: (r: Recommendation) => `${fmt.num(r.formulation.absorbable_iron_mg, 2)} mg`, best: (r: Recommendation) => r.formulation.absorbable_iron_mg ?? 0, higher: true },
    { label: t('product.per_serving'), get: (r: Recommendation) => fmt.inr(r.formulation.cost_per_serving_inr, 1), best: (r: Recommendation) => r.formulation.cost_per_serving_inr, higher: false },
    { label: t('nutrients.folate'), get: (r: Recommendation) => `${fmt.num(r.formulation.nutrients.find((n) => n.key === 'folate')?.per_serving)} µg` },
    { label: t('nutrients.protein'), get: (r: Recommendation) => `${fmt.num(r.formulation.nutrients.find((n) => n.key === 'protein')?.per_serving)} g` },
    { label: t('nutrients.added_sugar'), get: (r: Recommendation) => `${fmt.num(r.formulation.nutrients.find((n) => n.key === 'added_sugar')?.per_serving)} g` },
  ], [t]);
  if (isLoading) return <PageLoader />;
  if (error || !data) return <Alert tone="danger">{t('products.compare_error')}</Alert>;
  return (
    <div>
      <PageHeader back={<Link to="/app/products" className="inline-flex items-center gap-1 text-sm text-ink-muted hover:text-ink"><ChevronLeft className="h-4 w-4" />{t('products.title')}</Link>} title={t('products.compare_title')} />
      <Card padded={false} className="overflow-x-auto">
        <table className="w-full min-w-[640px] text-sm">
          <thead>
            <tr className="border-b border-line">
              <th className="w-44 p-4" />
              {data.map((r) => (
                <th key={r.id} className="p-4 text-left align-top font-normal">
                  <StrategyBadge strategy={r.formulation.strategy} />
                  <Link to={`/app/products/${r.id}`} className="mt-2 block font-display text-base font-semibold hover:underline">{tx(r.formulation.name)}</Link>
                  <div className="mt-3"><CompositionBar parts={r.formulation.ingredients} serving={r.formulation.serving_size_g} compact showLegend={false} /></div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {rows.map((row) => {
              const bestVal = row.best ? (row.higher ? Math.max(...data.map(row.best)) : Math.min(...data.map(row.best))) : null;
              return (
                <tr key={row.label}>
                  <th scope="row" className="p-4 text-left font-medium text-ink-muted">{row.label}</th>
                  {data.map((r) => <td key={r.id} className={cn('p-4 tabular', row.best && row.best(r) === bestVal && 'font-semibold text-leaf-800')}>{row.get(r)}</td>)}
                </tr>
              );
            })}
            <tr>
              <th scope="row" className="p-4 text-left align-top font-medium text-ink-muted">{t('products.ingredients')}</th>
              {data.map((r) => <td key={r.id} className="p-4 align-top text-ink-soft">{r.formulation.ingredients.map((i) => ingredientName(i)).join(', ')}</td>)}
            </tr>
          </tbody>
        </table>
      </Card>
    </div>
  );
};
