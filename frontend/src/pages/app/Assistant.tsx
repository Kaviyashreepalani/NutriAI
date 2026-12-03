import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { Mic, MicOff, Send, Volume2, Square, BookOpen } from 'lucide-react';
import { api, apiError } from '../../lib/api';
import { cn } from '../../lib/format';
import { PageHeader } from '../../components/ui/PageHeader';
import { Button } from '../../components/ui/Button';
import { Alert, Spinner } from '../../components/ui/Feedback';
import { MedicalNotice } from '../../components/domain/Safety';

interface Msg { id: string; role: 'user' | 'assistant'; content: string; sources?: { slug: string; title: string }[]; mode?: string }
const SPEECH_LANG: Record<string, string> = { en: 'en-IN', ta: 'ta-IN', hi: 'hi-IN', te: 'te-IN', ml: 'ml-IN' };

export const AssistantPage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language.slice(0, 2);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [session, setSession] = useState<string | null>(null);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const recRef = useRef<any>(null);
  const history = useQuery({ queryKey: ['chat-session'], queryFn: async () => (await api.get('/chat/session')).data, staleTime: Infinity });
  const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

  useEffect(() => {
    if (history.data) {
      setSession(history.data.session_id);
      setMessages(history.data.messages);
    }
  }, [history.data]);
  useEffect(() => endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }), [messages, busy]);

  const send = async (text: string) => {
    const q = text.trim();
    if (!q || busy) return;
    setInput('');
    setError('');
    setMessages((m) => [...m, { id: `u${Date.now()}`, role: 'user', content: q }]);
    setBusy(true);
    try {
      const { data } = await api.post('/chat/message', { message: q, session_id: session, language: lang, input_mode: listening ? 'voice' : 'text' });
      setSession(data.session_id);
      setMessages((m) => [...m, data.message]);
    } catch (e) {
      setError(t(`errors.codes.${apiError(e).code}`, { defaultValue: t('errors.generic') }));
    } finally {
      setBusy(false);
    }
  };

  const toggleMic = () => {
    if (!SR) return;
    if (listening) { recRef.current?.stop(); return; }
    const rec = new SR();
    rec.lang = SPEECH_LANG[lang] || 'en-IN';
    rec.interimResults = false;
    rec.onresult = (e: any) => setInput((s) => `${s} ${e.results[0][0].transcript}`.trim());
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    recRef.current = rec;
    setListening(true);
    rec.start();
  };

  const speak = (m: Msg) => {
    if (!('speechSynthesis' in window)) return;
    if (speaking === m.id) { window.speechSynthesis.cancel(); setSpeaking(null); return; }
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(m.content);
    u.lang = SPEECH_LANG[lang] || 'en-IN';
    u.onend = () => setSpeaking(null);
    setSpeaking(m.id);
    window.speechSynthesis.speak(u);
  };

  const suggestions = [t('assistant.q1'), t('assistant.q2'), t('assistant.q3'), t('assistant.q4')];

  return (
    <div className="flex h-[calc(100vh-12rem)] min-h-[520px] flex-col lg:h-[calc(100vh-8rem)]">
      <PageHeader title={t('assistant.title')} description={t('assistant.subtitle')} />
      {history.data && !history.data.ai_enabled && <Alert tone="neutral" className="mb-3">{t('assistant.no_ai')}</Alert>}
      <div className="flex-1 overflow-y-auto rounded-2xl border border-line bg-white p-4 sm:p-6" aria-live="polite">
        {history.isLoading ? <Spinner /> : messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <p className="font-display text-lg font-semibold">{t('assistant.empty_title')}</p>
            <p className="mt-1 max-w-md text-sm text-ink-muted">{t('assistant.empty_body')}</p>
            <div className="mt-6 flex max-w-xl flex-wrap justify-center gap-2">
              {suggestions.map((s) => <button key={s} onClick={() => send(s)} className="rounded-xl border border-line-strong px-3 py-2 text-sm text-ink-soft hover:border-leaf-500 hover:text-ink">{s}</button>)}
            </div>
          </div>
        ) : (
          <ul className="space-y-4">
            {messages.map((m) => (
              <li key={m.id} className={cn('flex', m.role === 'user' ? 'justify-end' : 'justify-start')}>
                <div className={cn('max-w-[85%] rounded-2xl px-4 py-3 text-[15px] leading-7',
                  m.role === 'user' ? 'rounded-br-md bg-leaf-700 text-white' : m.mode?.startsWith('safety') ? 'rounded-bl-md border border-caution-100 bg-caution-50 text-caution-700' : 'rounded-bl-md bg-paper text-ink')}>
                  <p className="whitespace-pre-wrap">{m.content}</p>
                  {m.role === 'assistant' && (
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      {m.sources?.map((s) => (
                        <Link key={s.slug} to={`/app/learn/${s.slug}`} className="inline-flex items-center gap-1 rounded-full border border-line bg-white px-2 py-0.5 text-xs text-ink-soft hover:border-leaf-500">
                          <BookOpen className="h-3 w-3" aria-hidden />{s.title}
                        </Link>
                      ))}
                      {'speechSynthesis' in window && (
                        <button onClick={() => speak(m)} className="rounded-full p-1 text-ink-muted hover:bg-white hover:text-ink" aria-label={speaking === m.id ? t('assistant.stop') : t('assistant.listen')}>
                          {speaking === m.id ? <Square className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </li>
            ))}
            {busy && <li className="flex"><div className="rounded-2xl rounded-bl-md bg-paper px-4 py-3 text-sm text-ink-muted">{t('assistant.thinking')}</div></li>}
            <div ref={endRef} />
          </ul>
        )}
      </div>
      {error && <Alert tone="danger" className="mt-3">{error}</Alert>}
      <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="mt-3 flex items-center gap-2">
        {SR && (
          <button type="button" onClick={toggleMic} className={cn('flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border', listening ? 'border-haem-500 bg-haem-50 text-haem-600' : 'border-line-strong bg-white text-ink-soft')}
            aria-label={listening ? t('assistant.mic_stop') : t('assistant.mic')} aria-pressed={listening}>
            {listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
          </button>
        )}
        <input value={input} onChange={(e) => setInput(e.target.value)} maxLength={1000} placeholder={t('assistant.placeholder')} aria-label={t('assistant.placeholder')}
          className="h-11 flex-1 rounded-xl border border-line-strong bg-white px-4 text-[15px] focus:border-leaf-500 focus:outline-none focus:ring-2 focus:ring-leaf-100" />
        <Button type="submit" disabled={!input.trim() || busy} aria-label={t('assistant.send')} icon={<Send className="h-4 w-4" />}><span className="hidden sm:inline">{t('assistant.send')}</span></Button>
      </form>
      <MedicalNotice className="mt-3" />
    </div>
  );
};
