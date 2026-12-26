import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowUp, BookOpen, Check, Copy, History, Mic, Plus, Square, Trash2, Volume2 } from 'lucide-react';
import { api, apiError } from '../../lib/api';
import { cn, fmt } from '../../lib/format';
import type { ProgressData } from '../../lib/types';
import { useReadAloud, useVoiceInput } from '../../lib/voice';
import { Button } from '../../components/ui/Button';
import { Alert, Spinner } from '../../components/ui/Feedback';
import { Modal } from '../../components/ui/Modal';
import { useToast } from '../../components/ui/Toast';
import { ChatCardView, type ChatCard } from '../../components/domain/ChatCards';
import { MedicalNotice } from '../../components/domain/Safety';

interface Action { id: string; recipe_id?: string }
interface Msg { id: string; role: 'user' | 'assistant'; content: string; sources?: { slug: string; title: string }[]; mode?: string; cards?: ChatCard[]; actions?: Action[]; follow_ups?: string[] }
interface Session { session_id: string | null; messages: Msg[]; ai_enabled: boolean; voice_enabled: boolean }

const LINKS: Record<string, { label: string; to: (a: Action) => string }> = {
  upload_report: { label: 'reports.upload', to: () => '/app/reports' },
  create_plan: { label: 'dashboard.new_plan', to: () => '/app/plan/new' },
  my_recipes: { label: 'progress.choose_product', to: () => '/app/products' },
  open_recipe: { label: 'plan.view_details', to: (a) => `/app/products/${a.recipe_id}` },
  vitamin_d: { label: 'vitd.page.cta', to: () => '/app/vitamin-d' },
  settings: { label: 'nav.settings', to: () => '/app/settings' },
};
const STARTERS = ['results', 'iron_foods', 'compare', 'needs', 'recipe', 'tea'];

/** The few marks an AI answer may use: **bold** and "- " lists. Everything stays plain text, never HTML. */
export const RichText: React.FC<{ text: string }> = ({ text }) => {
  const inline = (s: string) => s.split(/\*\*(.+?)\*\*/g).map((p, i) => (i % 2 ? <strong key={i}>{p}</strong> : p));
  return (
    <div className="space-y-2">
      {text.split(/\n{2,}/).map((block, i) => {
        const lines = block.split('\n').filter((l) => l.trim());
        return lines.length > 0 && lines.every((l) => /^\s*[-*•]\s+/.test(l))
          ? <ul key={i} className="list-disc space-y-1 pl-5">{lines.map((l, j) => <li key={j}>{inline(l.replace(/^\s*[-*•]\s+/, ''))}</li>)}</ul>
          : <p key={i} className="whitespace-pre-wrap">{inline(block)}</p>;
      })}
    </div>
  );
};

export const AssistantPage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language.slice(0, 2);
  const toast = useToast();
  const qc = useQueryClient();
  const [messages, setMessages] = useState<Msg[]>([]);
  const [session, setSession] = useState<string | null>(null);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState<string | null>(null);
  const [historyOpen, setHistoryOpen] = useState(false);
  const spoken = useRef(false);
  const chat = useRef(0); // changes when another chat is opened, so a late answer cannot land in the wrong one
  const listRef = useRef<HTMLDivElement>(null);
  const boxRef = useRef<HTMLTextAreaElement>(null);

  const latest = useQuery({ queryKey: ['chat-session'], queryFn: async () => (await api.get<Session>('/chat/session')).data, staleTime: 0, gcTime: 0 });
  const sessions = useQuery({ queryKey: ['chat-sessions'], queryFn: async () => (await api.get<{ id: string; title: string; updated_at: string }[]>('/chat/sessions')).data });
  const reader = useReadAloud(lang, useCallback(() => toast(t('assistant.no_voice'), 'error'), [toast, t]));
  const voice = useVoiceInput({
    lang, serverVoice: !!latest.data?.voice_enabled,
    onText: (said) => { spoken.current = true; setInput((s) => `${s} ${said}`.trim().slice(0, 1000)); boxRef.current?.focus(); },
  });

  const loaded = useRef(false);
  useEffect(() => {
    if (!latest.data || loaded.current) return;
    loaded.current = true;
    setSession(latest.data.session_id);
    setMessages(latest.data.messages);
  }, [latest.data]);
  useEffect(() => { listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' }); }, [messages, busy]);
  useEffect(() => {
    const el = boxRef.current;
    if (el) { el.style.height = 'auto'; el.style.height = `${Math.min(el.scrollHeight, 140)}px`; }
  }, [input]);

  const show = (id: string | null, msgs: Msg[]) => {
    chat.current++;
    reader.stop(); voice.cancel();
    setSession(id); setMessages(msgs); setError(''); setBusy(false); setHistoryOpen(false);
  };
  const open = useMutation({
    mutationFn: async (id: string) => (await api.get<Session>(`/chat/sessions/${id}`)).data,
    onSuccess: (d) => show(d.session_id, d.messages),
  });
  const remove = useMutation({
    mutationFn: async (id: string) => { await api.delete(`/chat/sessions/${id}`); return id; },
    onSuccess: (id) => { qc.invalidateQueries({ queryKey: ['chat-sessions'] }); if (id === session) show(null, []); },
  });
  const log = useMutation({
    mutationFn: async () => (await api.post<ProgressData>('/progress/log', {})).data,
    onSuccess: (d) => {
      ['dashboard', 'progress'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      toast(d.plan?.today_logged ? t('progress.logged') : t('progress.unlogged'));
      setMessages((m) => m.map((x) => ({ ...x, actions: x.actions?.filter((a) => a.id !== 'log_today') })));
    },
  });

  const send = async (raw: string) => {
    const q = raw.trim();
    if (!q || busy) return;
    const here = chat.current;
    const mine: Msg = { id: `u${Date.now()}`, role: 'user', content: q };
    voice.cancel(); reader.stop();
    setInput(''); setError(''); setBusy(true);
    setMessages((m) => [...m, mine]);
    try {
      const { data } = await api.post('/chat/message', { message: q, session_id: session, language: lang, input_mode: spoken.current ? 'voice' : 'text' });
      if (here !== chat.current) return;
      setSession(data.session_id);
      setMessages((m) => [...m, data.message]);
    } catch (e) {
      if (here !== chat.current) return;
      const info = apiError(e);
      setMessages((m) => m.filter((x) => x.id !== mine.id));
      setInput(q); // nothing the user typed or said is lost
      setError(info.status === 0 ? t('errors.network') : t(`errors.codes.${info.code}`, { defaultValue: t('errors.generic') }));
    } finally {
      spoken.current = false;
      if (here === chat.current) setBusy(false);
      qc.invalidateQueries({ queryKey: ['chat-sessions'] });
    }
  };
  const copy = async (m: Msg) => {
    try { await navigator.clipboard.writeText(m.content); setCopied(m.id); window.setTimeout(() => setCopied(null), 1500); } catch { toast(t('errors.generic'), 'error'); }
  };

  const listening = voice.state === 'listening' || voice.state === 'starting';
  const last = messages[messages.length - 1];
  const chip = 'rounded-full border border-line-strong bg-white px-3.5 py-2 text-left text-sm text-ink-soft transition-colors hover:border-leaf-500 hover:text-leaf-800';
  const historyList = !sessions.data?.length ? <p className="px-2 text-sm text-ink-muted">{t('assistant.history_empty')}</p> : (
    <ul className="space-y-1">
      {sessions.data.map((s) => (
        <li key={s.id} className={cn('group flex items-center rounded-xl', s.id === session ? 'bg-leaf-50' : 'hover:bg-paper')}>
          <button type="button" onClick={() => open.mutate(s.id)} className="min-w-0 flex-1 px-3 py-2 text-left">
            <span className="block truncate text-sm font-medium">{s.title}</span>
            <span className="text-xs text-ink-muted">{fmt.date(s.updated_at)}</span>
          </button>
          <button type="button" onClick={() => remove.mutate(s.id)} aria-label={`${t('assistant.delete_chat')}: ${s.title}`} className="mr-1 rounded-lg p-2 text-ink-faint hover:text-danger-500"><Trash2 className="h-4 w-4" /></button>
        </li>
      ))}
    </ul>
  );

  return (
    <div className="flex h-[calc(100dvh-13rem)] min-h-[480px] gap-6 lg:h-[calc(100dvh-8.5rem)]">
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden rounded-2xl border border-line bg-white">
        <header className="flex items-center gap-3 border-b border-line px-4 py-3 sm:px-6">
          <div className="min-w-0 flex-1">
            <h1 className="truncate text-lg font-semibold">{t('assistant.title')}</h1>
            <p className="hidden truncate text-sm text-ink-muted sm:block">{t('assistant.subtitle')}</p>
          </div>
          <Button size="sm" variant="quiet" className="xl:hidden" aria-label={t('assistant.history')} icon={<History className="h-4 w-4" />} onClick={() => setHistoryOpen(true)} />
          {messages.length > 0 && <Button size="sm" variant="secondary" icon={<Plus className="h-4 w-4" />} onClick={() => show(null, [])}>{t('assistant.new_chat')}</Button>}
        </header>

        <div ref={listRef} className="flex-1 overflow-y-auto px-4 py-5 sm:px-6" aria-live="polite">
          {latest.data && !latest.data.ai_enabled && <Alert tone="neutral" className="mb-4">{t('assistant.no_ai')}</Alert>}
          {latest.isLoading || open.isPending ? <Spinner /> : messages.length === 0 ? (
            <div className="mx-auto flex min-h-full max-w-2xl flex-col justify-center">
              <h2 className="text-2xl font-bold sm:text-3xl">{t('assistant.empty_title')}</h2>
              <p className="mt-2 text-ink-soft">{t('assistant.empty_body')}</p>
              <div className="mt-6 flex flex-wrap gap-2">
                {STARTERS.map((k) => <button key={k} type="button" className={chip} onClick={() => send(t(`assistant.s.${k}`))}>{t(`assistant.s.${k}`)}</button>)}
              </div>
            </div>
          ) : (
            <ol className="mx-auto max-w-3xl space-y-6">
              {messages.map((m) => m.role === 'user' ? (
                <li key={m.id} className="flex justify-end"><p className="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl rounded-br-md bg-leaf-700 px-4 py-2.5 leading-7 text-white">{m.content}</p></li>
              ) : (
                <li key={m.id}>
                  <div className={cn('break-words leading-7', m.mode?.startsWith('safety') && 'rounded-xl border border-caution-100 bg-caution-50 p-4 text-caution-700')}><RichText text={m.content} /></div>
                  {m.cards?.map((c, i) => <ChatCardView key={i} card={c} />)}
                  {!!m.actions?.length && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {m.actions.map((a) => a.id === 'log_today'
                        ? <Button key={a.id} size="sm" loading={log.isPending} icon={<Check className="h-4 w-4" />} onClick={() => log.mutate()}>{t('progress.log_today')}</Button>
                        : LINKS[a.id] && <Link key={a.id} to={LINKS[a.id].to(a)} className="inline-flex h-9 items-center rounded-xl bg-leaf-50 px-3 text-sm font-semibold text-leaf-800 hover:bg-leaf-100">{t(LINKS[a.id].label)}</Link>)}
                    </div>
                  )}
                  <div className="mt-2 flex flex-wrap items-center gap-1 text-ink-muted">
                    <button type="button" onClick={() => copy(m)} className="rounded-lg p-1.5 hover:bg-paper hover:text-ink" aria-label={copied === m.id ? t('assistant.copied') : t('assistant.copy')}>{copied === m.id ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}</button>
                    {reader.supported && <button type="button" onClick={() => reader.toggle(m.id, m.content)} className="rounded-lg p-1.5 hover:bg-paper hover:text-ink" aria-label={reader.speaking === m.id ? t('assistant.stop') : t('assistant.listen')}>{reader.speaking === m.id ? <Square className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}</button>}
                    {m.sources?.map((s) => <Link key={s.slug} to={`/app/learn/${s.slug}`} className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs hover:bg-paper hover:text-ink"><BookOpen className="h-3.5 w-3.5" aria-hidden />{s.title}</Link>)}
                  </div>
                </li>
              ))}
              {busy && <li className="text-ink-muted" role="status"><span className="animate-pulse">{t('assistant.thinking')}</span></li>}
              {!busy && last?.role === 'assistant' && !!last.follow_ups?.length && (
                <li className="flex flex-wrap gap-2">{last.follow_ups.map((k) => <button key={k} type="button" className={chip} onClick={() => send(t(`assistant.s.${k}`))}>{t(`assistant.s.${k}`)}</button>)}</li>
              )}
            </ol>
          )}
        </div>

        <div className="border-t border-line px-4 py-3 sm:px-6">
          <div className="mx-auto max-w-3xl">
            {(error || voice.error) && <Alert tone="danger" className="mb-3">{error || t(`voice.err.${voice.error}`)}</Alert>}
            <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="flex items-end gap-2 rounded-2xl border border-line-strong bg-white p-1.5 focus-within:border-leaf-500 focus-within:ring-2 focus-within:ring-leaf-100">
              {voice.state !== 'idle' ? (
                <div className="flex min-h-[2.75rem] flex-1 items-center gap-3 px-3" role="status">
                  <span className="flex h-6 items-center gap-1" aria-hidden>
                    {[0.5, 0.9, 1, 0.7, 0.4].map((w, i) => <span key={i} className={cn('w-1 rounded-full bg-haem-500 transition-[height] duration-100', !voice.level && 'animate-pulse')} style={{ height: `${6 + (voice.level || 0.25) * w * 18}px` }} />)}
                  </span>
                  <span className="text-sm text-ink-soft">{t(voice.state === 'working' ? 'voice.working' : voice.state === 'starting' ? 'voice.starting' : 'voice.listening')}</span>
                </div>
              ) : (
                <textarea ref={boxRef} rows={1} value={input} maxLength={1000} placeholder={t('assistant.placeholder')} aria-label={t('assistant.placeholder')}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(input); } }}
                  className="min-h-[2.75rem] flex-1 resize-none bg-transparent px-3 py-2.5 leading-6 placeholder:text-ink-muted focus:outline-none focus-visible:ring-0 focus-visible:ring-offset-0" />
              )}
              {listening ? (
                <Button type="button" size="md" onClick={voice.state === 'starting' ? voice.cancel : voice.stop}>{t('voice.done')}</Button>
              ) : voice.state === 'idle' && (
                <>
                  {voice.supported && <button type="button" onClick={voice.start} aria-label={t('assistant.mic')} title={t('assistant.mic')} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-ink-soft hover:bg-paper hover:text-ink"><Mic className="h-5 w-5" /></button>}
                  <button type="submit" disabled={!input.trim() || busy} aria-label={t('assistant.send')} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-leaf-700 text-white hover:bg-leaf-800 disabled:bg-line-strong"><ArrowUp className="h-5 w-5" /></button>
                </>
              )}
            </form>
            <MedicalNotice className="mt-2" />
          </div>
        </div>
      </div>

      <aside className="hidden w-64 shrink-0 overflow-y-auto xl:block">
        <h2 className="mb-3 px-2 text-sm font-semibold">{t('assistant.history')}</h2>
        {historyList}
      </aside>
      <Modal open={historyOpen} onClose={() => setHistoryOpen(false)} title={t('assistant.history')}>{historyList}</Modal>
    </div>
  );
};
