import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Minus, Plus, ShoppingBag, Trash2, Receipt, ChevronLeft } from 'lucide-react';
import { api, apiError } from '../../lib/api';
import { fmt, tx } from '../../lib/format';
import type { CartView, FormulationCard, Order, ProfileData } from '../../lib/types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Alert, Badge, EmptyState, PageLoader } from '../../components/ui/Feedback';
import { Field, Input } from '../../components/ui/Form';
import { Tabs } from '../../components/ui/Tabs';
import { useToast } from '../../components/ui/Toast';
import { ProductSummary } from '../../components/domain/ProductCard';

const DemoNote: React.FC = () => {
  const { t } = useTranslation();
  return <Alert tone="neutral" className="mb-6">{t('shop.demo_note')}</Alert>;
};

const useAddToCart = () => {
  const qc = useQueryClient();
  const toast = useToast();
  const { t } = useTranslation();
  return useMutation({
    mutationFn: async (formulation_id: string) => (await api.post<CartView>('/cart/items', { formulation_id, quantity: 1 })).data,
    onSuccess: (d) => { qc.setQueryData(['cart'], d); toast(t('shop.added')); },
    onError: (e) => toast(apiError(e).message, 'error'),
  });
};

export const ShopPage: React.FC = () => {
  const { t } = useTranslation();
  const [tab, setTab] = useState('catalog');
  const { data, isLoading } = useQuery({ queryKey: ['shop'], queryFn: async () => (await api.get<FormulationCard[]>('/shop/products')).data });
  const add = useAddToCart();
  const list = (data || []).filter((p) => (tab === 'catalog' ? p.is_catalog : !p.is_catalog));
  return (
    <div>
      <PageHeader title={t('shop.title')} description={t('shop.subtitle')} actions={<ButtonLink to="/app/cart" variant="secondary">{t('nav.cart')}</ButtonLink>} />
      <DemoNote />
      <Tabs className="mb-6" value={tab} onChange={setTab} tabs={[{ id: 'catalog', label: t('shop.catalog') }, { id: 'mine', label: t('shop.mine') }]} />
      {isLoading ? <PageLoader /> : !list.length ? (
        <EmptyState icon={ShoppingBag} title={tab === 'mine' ? t('shop.mine_empty') : t('shop.empty')} action={tab === 'mine' && <ButtonLink to="/app/plan/new">{t('dashboard.new_plan')}</ButtonLink>} />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {list.map((p) => (
            <Card key={p.id}>
              <ProductSummary f={p} footer={
                <div className="flex items-center justify-between gap-3">
                  <span className="text-sm"><strong className="tabular">{fmt.inr(p.cost_per_pack_inr)}</strong> <span className="text-ink-muted">{t('shop.per_pack', { n: p.pack_size_servings })}</span></span>
                  <Button size="sm" loading={add.isPending && add.variables === p.id} onClick={() => add.mutate(p.id)}>{t('shop.add_to_cart')}</Button>
                </div>
              } />
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

export const CartPage: React.FC = () => {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ['cart'], queryFn: async () => (await api.get<CartView>('/cart')).data });
  const update = useMutation({ mutationFn: async ({ id, q }: { id: string; q: number }) => (await api.patch<CartView>(`/cart/items/${id}`, { quantity: q })).data, onSuccess: (d) => qc.setQueryData(['cart'], d) });
  const remove = useMutation({ mutationFn: async (id: string) => (await api.delete<CartView>(`/cart/items/${id}`)).data, onSuccess: (d) => qc.setQueryData(['cart'], d) });
  if (isLoading || !data) return <PageLoader />;
  return (
    <div>
      <PageHeader title={t('cart.title')} />
      <DemoNote />
      {!data.items.length ? (
        <EmptyState icon={ShoppingBag} title={t('cart.empty_title')} action={<ButtonLink to="/app/shop">{t('cart.browse')}</ButtonLink>}>{t('cart.empty_body')}</EmptyState>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
          <Card padded={false}>
            <ul className="divide-y divide-line">
              {data.items.map((it) => (
                <li key={it.id} className="flex flex-wrap items-center gap-4 p-4 sm:p-5">
                  <div className="min-w-0 flex-1">
                    <p className="font-semibold">{tx(it.product.name)}</p>
                    <p className="text-sm text-ink-muted">{tx(it.product.format.name)} · {t('shop.per_pack', { n: it.product.pack_size_servings })} · {fmt.inr(it.product.cost_per_pack_inr)}</p>
                  </div>
                  <div className="flex items-center rounded-xl border border-line-strong">
                    <button className="p-2.5 disabled:opacity-40" disabled={it.quantity <= 1} onClick={() => update.mutate({ id: it.id, q: it.quantity - 1 })} aria-label={t('cart.less')}><Minus className="h-4 w-4" /></button>
                    <span className="w-8 text-center tabular" aria-live="polite">{it.quantity}</span>
                    <button className="p-2.5 disabled:opacity-40" disabled={it.quantity >= 20} onClick={() => update.mutate({ id: it.id, q: it.quantity + 1 })} aria-label={t('cart.more')}><Plus className="h-4 w-4" /></button>
                  </div>
                  <p className="w-20 text-right font-semibold tabular">{fmt.inr(it.line_total)}</p>
                  <button onClick={() => remove.mutate(it.id)} className="rounded-lg p-2 text-ink-muted hover:bg-paper hover:text-danger-500" aria-label={t('common.remove')}><Trash2 className="h-4 w-4" /></button>
                </li>
              ))}
            </ul>
          </Card>
          <Card className="h-fit">
            <SectionTitle title={t('cart.summary')} />
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between"><dt className="text-ink-soft">{t('cart.subtotal')}</dt><dd className="tabular">{fmt.inr(data.subtotal)}</dd></div>
              <div className="flex justify-between"><dt className="text-ink-soft">{t('cart.delivery')}</dt><dd className="tabular">{data.delivery_fee ? fmt.inr(data.delivery_fee) : t('cart.free')}</dd></div>
              <div className="flex justify-between border-t border-line pt-2 text-base font-semibold"><dt>{t('cart.total')}</dt><dd className="tabular">{fmt.inr(data.total)}</dd></div>
            </dl>
            {data.delivery_fee > 0 && <p className="mt-2 text-xs text-ink-muted">{t('cart.free_above', { amount: fmt.inr(data.free_delivery_above) })}</p>}
            <ButtonLink to="/app/checkout" className="mt-5 w-full">{t('cart.checkout')}</ButtonLink>
          </Card>
        </div>
      )}
    </div>
  );
};

export const CheckoutPage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const cart = useQuery({ queryKey: ['cart'], queryFn: async () => (await api.get<CartView>('/cart')).data });
  const profile = useQuery({ queryKey: ['profile'], queryFn: async () => (await api.get<ProfileData>('/profile')).data });
  const [f, setF] = useState<Record<string, string> | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState('');
  const form = f ?? {
    full_name: profile.data?.profile.full_name ?? '', phone: profile.data?.profile.phone ?? '', address_line: '',
    city: profile.data?.profile.city ?? '', state: profile.data?.profile.state ?? '', pin_code: profile.data?.profile.pin_code ?? '',
  };
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...form, [k]: e.target.value });
  const place = useMutation({
    mutationFn: async () => (await api.post<Order>('/checkout', { shipping_address: form })).data,
    onSuccess: (o) => { qc.invalidateQueries({ queryKey: ['cart'] }); qc.invalidateQueries({ queryKey: ['orders'] }); navigate(`/app/orders?placed=${o.order_number}`); },
    onError: (e) => {
      const info = apiError(e);
      const fe: Record<string, string> = {};
      (info.details.fields || []).forEach((x: { field: string }) => { fe[x.field.split('.').pop()!] = t(`checkout.invalid.${x.field.split('.').pop()}`, { defaultValue: t('checkout.invalid.generic') }); });
      setErrors(fe);
      setError(Object.keys(fe).length ? '' : t(`errors.codes.${info.code}`, { defaultValue: info.message }));
    },
  });
  if (cart.isLoading || profile.isLoading) return <PageLoader />;
  if (!cart.data?.items.length) return <EmptyState icon={ShoppingBag} title={t('cart.empty_title')} action={<ButtonLink to="/app/shop">{t('cart.browse')}</ButtonLink>} />;
  const fields: [string, string, string?][] = [['full_name', 'name'], ['phone', 'tel', 'numeric'], ['address_line', 'street-address'], ['city', 'address-level2'], ['state', 'address-level1'], ['pin_code', 'postal-code', 'numeric']];
  return (
    <div>
      <PageHeader back={<Link to="/app/cart" className="inline-flex items-center gap-1 text-sm text-ink-muted hover:text-ink"><ChevronLeft className="h-4 w-4" />{t('nav.cart')}</Link>} title={t('checkout.title')} />
      <DemoNote />
      <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <Card>
          <SectionTitle title={t('checkout.address')} />
          <form id="checkout" onSubmit={(e) => { e.preventDefault(); setErrors({}); place.mutate(); }} className="grid gap-4 sm:grid-cols-2">
            {fields.map(([k, ac, mode]) => (
              <Field key={k} label={t(`checkout.${k}`)} error={errors[k]} className={k === 'address_line' ? 'sm:col-span-2' : ''}>
                {(id, d) => <Input id={id} aria-describedby={d} aria-invalid={!!errors[k]} autoComplete={ac} inputMode={mode as any} required value={form[k]} onChange={set(k)} />}
              </Field>
            ))}
          </form>
          {error && <Alert tone="danger" className="mt-4">{error}</Alert>}
        </Card>
        <Card className="h-fit">
          <SectionTitle title={t('cart.summary')} />
          <ul className="space-y-1 text-sm text-ink-soft">{cart.data.items.map((i) => <li key={i.id} className="flex justify-between gap-3"><span className="truncate">{i.quantity} × {tx(i.product.name)}</span><span className="tabular">{fmt.inr(i.line_total)}</span></li>)}</ul>
          <div className="mt-3 flex justify-between border-t border-line pt-3 font-semibold"><span>{t('cart.total')}</span><span className="tabular">{fmt.inr(cart.data.total)}</span></div>
          <Button type="submit" form="checkout" className="mt-5 w-full" loading={place.isPending}>{t('checkout.place')}</Button>
          <p className="mt-2 text-xs text-ink-muted">{t('checkout.no_payment')}</p>
        </Card>
      </div>
    </div>
  );
};

export const OrdersPage: React.FC = () => {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const placed = new URLSearchParams(window.location.search).get('placed');
  const { data, isLoading } = useQuery({ queryKey: ['orders'], queryFn: async () => (await api.get<Order[]>('/orders')).data });
  const cancel = useMutation({ mutationFn: async (id: string) => api.post(`/orders/${id}/cancel`), onSuccess: () => qc.invalidateQueries({ queryKey: ['orders'] }) });
  if (isLoading) return <PageLoader />;
  return (
    <div>
      <PageHeader title={t('orders.title')} description={t('orders.subtitle')} />
      {placed && <Alert tone="success" className="mb-6" title={t('orders.placed_title', { number: placed })}>{t('orders.placed_body')}</Alert>}
      {!data?.length ? <EmptyState icon={Receipt} title={t('orders.empty')} action={<ButtonLink to="/app/shop">{t('cart.browse')}</ButtonLink>} /> : (
        <ul className="space-y-4">
          {data.map((o) => (
            <li key={o.id}>
              <Card>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="font-semibold">{o.order_number}</p>
                    <p className="text-sm text-ink-muted">{fmt.date(o.created_at)} · {o.shipping_address.city}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge tone={o.status === 'cancelled' ? 'danger' : o.status === 'delivered' ? 'success' : 'info'}>{t(`orders.status.${o.status}`)}</Badge>
                    <span className="font-semibold tabular">{fmt.inr(o.total)}</span>
                  </div>
                </div>
                <ul className="mt-3 text-sm text-ink-soft">{o.items.map((i) => <li key={i.id}>{i.quantity} × {i.product_name}</li>)}</ul>
                {['confirmed', 'processing', 'pending'].includes(o.status) && (
                  <Button size="sm" variant="quiet" className="mt-3" loading={cancel.isPending && cancel.variables === o.id} onClick={() => cancel.mutate(o.id)}>{t('orders.cancel')}</Button>
                )}
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
