import React from 'react';
import { useTranslation } from 'react-i18next';
import { ShieldCheck } from 'lucide-react';
import type { Assessment, Finding } from '../../lib/types';
import { Alert, Badge } from '../ui/Feedback';
import { cn } from '../../lib/format';

export const severityTone = (s: string) => (s === 'blocked' ? 'danger' : s === 'refer_to_doctor' ? 'caution' : s === 'caution' ? 'caution' : 'success') as 'danger' | 'caution' | 'success';

export const SafetyBanner: React.FC<{ assessment: Assessment }> = ({ assessment }) => {
  const { t } = useTranslation();
  const s = assessment.safety_status;
  if (s === 'ok') return null;
  return (
    <Alert tone={s === 'blocked' ? 'danger' : 'caution'} title={t(`safety.status.${s}.title`)}>
      {t(`safety.status.${s}.body`)}
    </Alert>
  );
};

export const SeverityBadge: React.FC<{ severity: string }> = ({ severity }) => {
  const { t } = useTranslation();
  const tone = { none: 'success', mild: 'caution', moderate: 'caution', severe: 'danger', unknown: 'neutral' }[severity] as any;
  return <Badge tone={tone}>{t(`severity.${severity}`)}</Badge>;
};

export const FindingList: React.FC<{ findings: Finding[] }> = ({ findings }) => {
  const { t, i18n } = useTranslation();
  const visible = findings.filter((f) => f.rule_id !== 'NO_LABS');
  if (!visible.length) return null;
  return (
    <ul className="divide-y divide-line">
      {visible.map((f) => {
        const key = `findings.${f.rule_id}`;
        const text = i18n.exists(key) ? t(key, { value: f.observed_value, threshold: f.threshold }) : f.detail;
        return (
          <li key={f.rule_id} className="flex gap-3 py-3 text-sm">
            <span className={cn('mt-1.5 h-2 w-2 shrink-0 rounded-full', {
              blocked: 'bg-danger-500', refer_to_doctor: 'bg-caution-500', caution: 'bg-caution-500', ok: 'bg-leaf-500',
            }[f.severity])} aria-hidden />
            <span className="text-ink-soft">{text}</span>
          </li>
        );
      })}
    </ul>
  );
};

export const MedicalNotice: React.FC<{ className?: string }> = ({ className }) => {
  const { t } = useTranslation();
  return (
    <p className={cn('flex items-start gap-2 text-xs leading-5 text-ink-muted', className)}>
      <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
      {t('safety.notice')}
    </p>
  );
};
