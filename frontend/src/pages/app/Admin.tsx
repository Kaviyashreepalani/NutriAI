import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../lib/api';
import { fmt } from '../../lib/format';
import { useAuth } from '../../lib/auth';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card } from '../../components/ui/Card';
import { Badge, PageLoader } from '../../components/ui/Feedback';
import { Input, Select } from '../../components/ui/Form';
import { Tabs } from '../../components/ui/Tabs';
import { useToast } from '../../components/ui/Toast';

const Table: React.FC<{ head: string[]; children: React.ReactNode }> = ({ head, children }) => (
  <Card padded={false} className="overflow-x-auto">
    <table className="w-full min-w-[720px] text-sm">
      <thead className="border-b border-line bg-paper text-left text-xs text-ink-muted"><tr>{head.map((h) => <th key={h} className="px-4 py-2.5 font-medium">{h}</th>)}</tr></thead>
      <tbody className="divide-y divide-line">{children}</tbody>
    </table>
  </Card>
);

export const AdminPage: React.FC = () => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const [tab, setTab] = useState('overview');
  const qc = useQueryClient();
  const toast = useToast();
  const overview = useQuery({ queryKey: ['admin', 'overview'], queryFn: async () => (await api.get('/admin/overview')).data });
  const ingredients = useQuery({ queryKey: ['admin', 'ingredients'], queryFn: async () => (await api.get('/admin/ingredients')).data, enabled: tab === 'ingredients' });
  const orders = useQuery({ queryKey: ['admin', 'orders'], queryFn: async () => (await api.get('/admin/orders')).data, enabled: tab === 'orders' && isAdmin });
  const audit = useQuery({ queryKey: ['admin', 'audit'], queryFn: async () => (await api.get('/admin/audit-logs')).data, enabled: tab === 'audit' && isAdmin });
  const updIng = useMutation({ mutationFn: async ({ id, body }: { id: string; body: any }) => api.patch(`/admin/ingredients/${id}`, body), onSuccess: () => { qc.invalidateQueries({ queryKey: ['admin', 'ingredients'] }); toast(t('admin.saved')); } });
  const updOrder = useMutation({ mutationFn: async ({ id, status }: { id: string; status: string }) => api.patch(`/admin/orders/${id}/status`, { status }), onSuccess: () => qc.invalidateQueries({ queryKey: ['admin', 'orders'] }) });

  const tabs = [{ id: 'overview', label: t('admin.overview') }, { id: 'ingredients', label: t('admin.ingredients') }, ...(isAdmin ? [{ id: 'orders', label: t('admin.orders') }, { id: 'audit', label: t('admin.audit') }] : [])];
  return (
    <div>
      <PageHeader title={t('admin.title')} description={t('admin.subtitle')} />
      <Tabs className="mb-6" tabs={tabs} value={tab} onChange={setTab} />
      {tab === 'overview' && (overview.isLoading ? <PageLoader /> : (
        <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {['users', 'reports', 'assessments', 'formulations', 'orders', 'ingredients', 'ingredients_verified', 'safety_blocked'].map((k) => (
            <Card key={k}><dt className="text-sm text-ink-muted">{t(`admin.k.${k}`)}</dt><dd className="mt-1 font-display text-3xl font-semibold tabular">{overview.data?.[k]}</dd></Card>
          ))}
        </dl>
      ))}
      {tab === 'ingredients' && (ingredients.isLoading ? <PageLoader /> : (
        <Table head={[t('admin.name'), t('admin.category'), t('admin.cost'), t('admin.max_pct'), t('admin.availability'), t('admin.status')]}>
          {(ingredients.data || []).map((i: any) => (
            <tr key={i.id}>
              <td className="px-4 py-2"><p className="font-medium">{i.name}</p>{i.allergens.length > 0 && <p className="text-xs text-ink-muted">{i.allergens.join(', ')}</p>}</td>
              <td className="px-4 py-2 text-ink-soft">{i.category}</td>
              <td className="px-4 py-2"><Input aria-label={t('admin.cost')} className="h-9 w-24" type="number" defaultValue={i.cost_per_kg_inr} onBlur={(e) => Number(e.target.value) !== i.cost_per_kg_inr && updIng.mutate({ id: i.id, body: { cost_per_kg_inr: Number(e.target.value) } })} /></td>
              <td className="px-4 py-2"><Input aria-label={t('admin.max_pct')} className="h-9 w-20" type="number" defaultValue={i.max_inclusion_pct} onBlur={(e) => Number(e.target.value) !== i.max_inclusion_pct && updIng.mutate({ id: i.id, body: { max_inclusion_pct: Number(e.target.value) } })} /></td>
              <td className="px-4 py-2">
                <Select aria-label={t('admin.availability')} className="h-9 w-36 text-sm" defaultValue={i.availability} onChange={(e) => updIng.mutate({ id: i.id, body: { availability: e.target.value } })}>
                  {['high', 'medium', 'seasonal', 'discontinued'].map((a) => <option key={a} value={a}>{a}</option>)}
                </Select>
              </td>
              <td className="px-4 py-2">
                <Select aria-label={t('admin.status')} className="h-9 w-28 text-sm" defaultValue={i.data_status} onChange={(e) => updIng.mutate({ id: i.id, body: { data_status: e.target.value } })}>
                  <option value="draft">draft</option><option value="verified">verified</option>
                </Select>
              </td>
            </tr>
          ))}
        </Table>
      ))}
      {tab === 'orders' && (orders.isLoading ? <PageLoader /> : (
        <Table head={[t('admin.order'), t('admin.date'), t('admin.city'), t('cart.total'), t('admin.status')]}>
          {(orders.data || []).map((o: any) => (
            <tr key={o.id}>
              <td className="px-4 py-2 font-medium">{o.order_number}</td>
              <td className="px-4 py-2 text-ink-soft">{fmt.date(o.created_at)}</td>
              <td className="px-4 py-2 text-ink-soft">{o.city}</td>
              <td className="px-4 py-2 tabular">{fmt.inr(o.total)}</td>
              <td className="px-4 py-2">
                <Select aria-label={t('admin.status')} className="h-9 w-36 text-sm" value={o.status} onChange={(e) => updOrder.mutate({ id: o.id, status: e.target.value })}>
                  {['confirmed', 'processing', 'shipped', 'delivered', 'cancelled'].map((s) => <option key={s} value={s}>{t(`orders.status.${s}`)}</option>)}
                </Select>
              </td>
            </tr>
          ))}
        </Table>
      ))}
      {tab === 'audit' && (audit.isLoading ? <PageLoader /> : (
        <Table head={[t('admin.date'), t('admin.action'), t('admin.resource'), t('admin.ip')]}>
          {(audit.data || []).map((a: any) => (
            <tr key={a.id}>
              <td className="px-4 py-2 text-ink-soft">{new Date(a.at).toLocaleString()}</td>
              <td className="px-4 py-2"><Badge>{a.action}</Badge></td>
              <td className="px-4 py-2 text-ink-soft">{a.resource_type}</td>
              <td className="px-4 py-2 text-ink-muted">{a.ip_address || '–'}</td>
            </tr>
          ))}
        </Table>
      ))}
    </div>
  );
};
