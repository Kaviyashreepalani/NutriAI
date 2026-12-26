import React, { useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Upload, FileText, Trash2, ChevronLeft, Plus, ArrowRight, ScanLine } from 'lucide-react';
import { api, apiError } from '../../lib/api';
import { cn, fmt } from '../../lib/format';
import type { LabResult, Report } from '../../lib/types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, SectionTitle } from '../../components/ui/Card';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Alert, Badge, EmptyState, PageLoader } from '../../components/ui/Feedback';
import { Input, Select } from '../../components/ui/Form';
import { Modal } from '../../components/ui/Modal';
import { useToast } from '../../components/ui/Toast';

export const LAB_CODES = ['HB', 'FERRITIN', 'MCV', 'RBC', 'MCH', 'MCHC', 'RDW', 'SERUM_IRON', 'TIBC', 'TSAT', 'B12', 'FOLATE', 'CRP', 'VITD', 'CALCIUM'];
export const LAB_UNITS: Record<string, string> = { HB: 'g/dL', FERRITIN: 'ng/mL', MCV: 'fL', RBC: '10^6/uL', MCH: 'pg', MCHC: 'g/dL', RDW: '%', SERUM_IRON: 'ug/dL', TIBC: 'ug/dL', TSAT: '%', B12: 'pg/mL', FOLATE: 'ng/mL', CRP: 'mg/L', VITD: 'ng/mL', CALCIUM: 'mg/dL' };

const statusTone = (s: string) => (s === 'confirmed' ? 'success' : s === 'failed' ? 'danger' : 'caution') as any;

export const UploadBox: React.FC<{ onUploaded: (r: Report) => void }> = ({ onUploaded }) => {
  const { t } = useTranslation();
  const ref = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [error, setError] = useState('');
  const up = useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append('file', file);
      return (await api.post<Report>('/reports', fd)).data;
    },
    onSuccess: onUploaded,
    onError: (e) => {
      const info = apiError(e);
      setError(t(`errors.codes.${info.code}`, { defaultValue: info.message }));
    },
  });
  const pick = (f?: File) => {
    if (!f) return;
    setError('');
    if (f.size > 10 * 1024 * 1024) return setError(t('errors.codes.FILE_TOO_LARGE'));
    up.mutate(f);
  };
  return (
    <div>
      <div
        role="button" tabIndex={0}
        onClick={() => ref.current?.click()} onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && ref.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]); }}
        className={cn('flex cursor-pointer flex-col items-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors',
          drag ? 'border-leaf-500 bg-leaf-50' : 'border-line-strong bg-white hover:border-leaf-500')}
        aria-busy={up.isPending}
      >
        <input ref={ref} type="file" accept=".pdf,.jpg,.jpeg,.png,.webp" className="hidden" onChange={(e) => pick(e.target.files?.[0])} />
        <div className="flex h-12 w-12 items-center justify-center rounded-full bg-leaf-50 text-leaf-700">
          {up.isPending ? <ScanLine className="h-6 w-6 animate-pulse" /> : <Upload className="h-6 w-6" />}
        </div>
        <p className="mt-3 font-semibold">{up.isPending ? t('reports.reading') : t('reports.drop')}</p>
        <p className="mt-1 text-sm text-ink-muted">{t('reports.drop_hint')}</p>
      </div>
      {error && <Alert tone="danger" className="mt-3">{error}</Alert>}
    </div>
  );
};

export const ReportsPage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ['reports'], queryFn: async () => (await api.get<Report[]>('/reports')).data });
  return (
    <div>
      <PageHeader title={t('reports.title')} description={t('reports.subtitle')} />
      <div className="grid gap-6 lg:grid-cols-[1fr_1.3fr]">
        <div className="space-y-4">
          <UploadBox onUploaded={(r) => { qc.invalidateQueries({ queryKey: ['reports'] }); navigate(`/app/reports/${r.id}`); }} />
          <Alert tone="neutral">{t('reports.privacy')}</Alert>
        </div>
        <div>
          <SectionTitle title={t('reports.your_reports')} />
          {isLoading ? <PageLoader /> : !data?.length ? (
            <EmptyState icon={FileText} title={t('reports.empty_title')}>{t('reports.empty_body')}</EmptyState>
          ) : (
            <ul className="space-y-3">
              {data.map((r) => (
                <li key={r.id}>
                  <Link to={`/app/reports/${r.id}`} className="flex items-center gap-4 rounded-2xl border border-line bg-white p-4 hover:border-leaf-500">
                    <FileText className="h-8 w-8 shrink-0 text-ink-faint" aria-hidden />
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{r.lab_name || r.original_filename}</p>
                      <p className="text-xs text-ink-muted">{fmt.date(r.report_date || r.uploaded_at)} · {t('reports.values', { count: r.results_count })}</p>
                      {r.key_values?.HB != null && <p className="mt-1 text-sm text-haem-600 tabular">{t('labs.HB')} {fmt.num(r.key_values.HB)} g/dL</p>}
                    </div>
                    <Badge tone={statusTone(r.status)}>{t(`reports.status.${r.status}`)}</Badge>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
};

const FlagBadge: React.FC<{ flag: string }> = ({ flag }) => {
  const { t } = useTranslation();
  const tone = { LOW: 'haem', HIGH: 'caution', NORMAL: 'success', UNKNOWN: 'neutral' }[flag] as any;
  return <Badge tone={tone}>{t(`flags.${flag}`)}</Badge>;
};

const ResultRow: React.FC<{ r: LabResult; editable: boolean; onSave: (id: string, value: number, unit: string) => Promise<void> }> = ({ r, editable, onSave }) => {
  const { t } = useTranslation();
  const [value, setValue] = useState(String(r.value ?? ''));
  const [unit, setUnit] = useState(r.unit || r.canonical_unit || '');
  const [busy, setBusy] = useState(false);
  const changed = value !== String(r.value ?? '') || unit !== (r.unit || r.canonical_unit || '');
  const save = async () => {
    setBusy(true);
    try { await onSave(r.id, Number(value), unit); } finally { setBusy(false); }
  };
  const units = Array.from(new Set([unit, ...r.allowed_units].filter(Boolean)));
  return (
    <tr className={cn('align-top', r.needs_review && 'bg-caution-50/60')}>
      <td className="py-3 pl-4 pr-3">
        <p className="font-medium">{r.parameter_code ? t(`labs.${r.parameter_code}`) : r.raw_name}</p>
        <p className="text-xs text-ink-muted">{r.raw_name}</p>
        {r.needs_review && <p className="mt-1 text-xs font-medium text-caution-700">{t('reports.check_this')}</p>}
      </td>
      <td className="py-3 pr-3">
        {editable ? (
          <div className="flex gap-2">
            <Input aria-label={t('reports.value')} inputMode="decimal" value={value} onChange={(e) => setValue(e.target.value)} className="h-9 w-24" />
            <Select aria-label={t('reports.unit')} value={unit} onChange={(e) => setUnit(e.target.value)} className="h-9 w-32 text-sm">
              {units.map((u) => <option key={u} value={u}>{u}</option>)}
            </Select>
          </div>
        ) : (
          <span className="tabular">{fmt.num(r.value, 2)} {r.unit}</span>
        )}
        {r.canonical_unit && r.unit !== r.canonical_unit && r.canonical_value != null && (
          <p className="mt-1 text-xs text-ink-muted">= {fmt.num(r.canonical_value, 2)} {r.canonical_unit}</p>
        )}
      </td>
      <td className="hidden py-3 pr-3 text-sm text-ink-muted sm:table-cell">{r.ref_low != null || r.ref_high != null ? `${r.ref_low ?? '–'} – ${r.ref_high ?? '–'}` : '–'}</td>
      <td className="py-3 pr-3"><FlagBadge flag={r.flag} /></td>
      <td className="py-3 pr-4 text-right">
        {editable && (r.needs_review || changed) && (
          <Button size="sm" variant={changed ? 'primary' : 'secondary'} loading={busy} onClick={save} disabled={!value || Number.isNaN(Number(value))}>
            {changed ? t('common.save') : t('reports.looks_right')}
          </Button>
        )}
      </td>
    </tr>
  );
};

export const ReportReviewPage: React.FC = () => {
  const { id } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const toast = useToast();
  const [error, setError] = useState('');
  const [adding, setAdding] = useState(false);
  const [newRow, setNewRow] = useState({ code: 'HB', value: '' });
  const [confirmDelete, setConfirmDelete] = useState(false);
  const key = ['report', id];
  const { data: r, isLoading } = useQuery({ queryKey: key, queryFn: async () => (await api.get<Report>(`/reports/${id}`)).data });

  const onErr = (e: unknown) => {
    const info = apiError(e);
    let msg = t(`errors.codes.${info.code}`, { defaultValue: info.message });
    if (info.code === 'IMPLAUSIBLE_VALUE') msg += ` (${info.details.min}–${info.details.max} ${info.details.unit})`;
    setError(msg);
  };
  const save = async (rid: string, value: number, unit: string) => {
    setError('');
    try {
      const { data } = await api.patch<Report>(`/reports/${id}/results`, { corrections: [{ id: rid, value, unit }] });
      qc.setQueryData(key, data);
    } catch (e) { onErr(e); }
  };
  const confirm = useMutation({
    mutationFn: async () => (await api.post<Report>(`/reports/${id}/confirm`)).data,
    onSuccess: (d) => { qc.setQueryData(key, d); qc.invalidateQueries({ queryKey: ['reports'] }); toast(t('reports.confirmed_toast')); },
    onError: onErr,
  });
  const add = useMutation({
    mutationFn: async () => (await api.post<Report>(`/reports/${id}/results`, { parameter_code: newRow.code, value: Number(newRow.value), unit: LAB_UNITS[newRow.code] })).data,
    onSuccess: (d) => { qc.setQueryData(key, d); setAdding(false); setNewRow({ code: 'HB', value: '' }); },
    onError: onErr,
  });
  const del = useMutation({
    mutationFn: async () => api.delete(`/reports/${id}`),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['reports'] }); navigate('/app/reports'); toast(t('reports.deleted')); },
  });

  if (isLoading || !r) return <PageLoader />;
  const editable = r.status !== 'confirmed';
  const results = r.results || [];
  const pending = results.filter((x) => x.needs_review).length;
  const missing = LAB_CODES.filter((c) => !results.some((x) => x.parameter_code === c));

  return (
    <div>
      <PageHeader
        back={<Link to="/app/reports" className="inline-flex items-center gap-1 text-sm text-ink-muted hover:text-ink"><ChevronLeft className="h-4 w-4" />{t('reports.title')}</Link>}
        title={r.lab_name || r.original_filename}
        description={`${fmt.date(r.report_date || r.uploaded_at)} · ${t(`reports.status.${r.status}`)}`}
        actions={<Button variant="quiet" size="sm" icon={<Trash2 className="h-4 w-4" />} onClick={() => setConfirmDelete(true)}>{t('common.delete')}</Button>}
      />

      <div className="space-y-4">
        {r.warnings.includes('image_needs_ai') && <Alert tone="caution" title={t('reports.w_image_title')}>{t('reports.w_image_body')}</Alert>}
        {r.warnings.includes('no_values_found') && !r.warnings.includes('image_needs_ai') && <Alert tone="caution">{t('reports.w_none')}</Alert>}
        {r.warnings.includes('not_a_lab_report') && <Alert tone="caution">{t('reports.w_not_report')}</Alert>}
        {r.warnings.includes('values_inconsistent') && editable && <Alert tone="caution" title={t('reports.w_inconsistent_title')}>{t('reports.w_inconsistent_body')}</Alert>}
        {r.ai_used && editable && <Alert tone="info">{t('reports.ai_used')}</Alert>}
        {editable && pending > 0 && <Alert tone="caution" title={t('reports.review_title', { count: pending })}>{t('reports.review_body')}</Alert>}
        {error && <Alert tone="danger">{error}</Alert>}

        <Card padded={false} className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-line bg-paper text-left text-xs text-ink-muted">
                <tr>
                  <th className="py-2.5 pl-4 pr-3 font-medium">{t('reports.test')}</th>
                  <th className="py-2.5 pr-3 font-medium">{t('reports.result')}</th>
                  <th className="hidden py-2.5 pr-3 font-medium sm:table-cell">{t('reports.range')}</th>
                  <th className="py-2.5 pr-3 font-medium">{t('reports.flag')}</th>
                  <th className="py-2.5 pr-4"><span className="sr-only">{t('common.actions')}</span></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {results.map((x) => <ResultRow key={`${x.id}-${x.value}-${x.unit}`} r={x} editable={editable} onSave={save} />)}
                {!results.length && <tr><td colSpan={5} className="px-4 py-8 text-center text-ink-muted">{t('reports.no_rows')}</td></tr>}
              </tbody>
            </table>
          </div>
          {editable && (
            <div className="border-t border-line p-4">
              {adding ? (
                <div className="flex flex-wrap items-end gap-2">
                  <Select aria-label={t('reports.test')} value={newRow.code} onChange={(e) => setNewRow({ ...newRow, code: e.target.value })} className="h-10 w-56">
                    {missing.map((c) => <option key={c} value={c}>{t(`labs.${c}`)}</option>)}
                  </Select>
                  <Input aria-label={t('reports.value')} inputMode="decimal" placeholder={LAB_UNITS[newRow.code]} value={newRow.value} onChange={(e) => setNewRow({ ...newRow, value: e.target.value })} className="h-10 w-32" suffix={LAB_UNITS[newRow.code]} />
                  <Button size="sm" loading={add.isPending} disabled={!newRow.value} onClick={() => add.mutate()}>{t('common.add')}</Button>
                  <Button size="sm" variant="quiet" onClick={() => setAdding(false)}>{t('common.cancel')}</Button>
                </div>
              ) : missing.length > 0 && (
                <Button size="sm" variant="ghost" icon={<Plus className="h-4 w-4" />} onClick={() => { setAdding(true); setNewRow({ code: missing[0], value: '' }); }}>{t('reports.add_value')}</Button>
              )}
            </div>
          )}
        </Card>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-ink-muted">{t('reports.engine', { engine: r.engine })}</p>
          {editable ? (
            <Button loading={confirm.isPending} disabled={pending > 0 || !results.length} onClick={() => confirm.mutate()}>{t('reports.confirm')}</Button>
          ) : (
            <ButtonLink to={`/app/plan/new?report=${r.id}`} icon={<ArrowRight className="h-4 w-4" />}>{t('reports.use_for_plan')}</ButtonLink>
          )}
        </div>
      </div>

      <Modal open={confirmDelete} onClose={() => setConfirmDelete(false)} title={t('reports.delete_title')}
        footer={<><Button variant="secondary" onClick={() => setConfirmDelete(false)}>{t('common.cancel')}</Button><Button variant="danger" loading={del.isPending} onClick={() => del.mutate()}>{t('common.delete')}</Button></>}>
        <p className="text-sm text-ink-soft">{t('reports.delete_body')}</p>
      </Modal>
    </div>
  );
};

export { SectionTitle };
