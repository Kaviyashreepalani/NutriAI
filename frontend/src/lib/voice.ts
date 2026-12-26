import { useCallback, useEffect, useRef, useState } from 'react';
import { api, apiError } from './api';

export const SPEECH_LANG: Record<string, string> = { en: 'en-IN', ta: 'ta-IN', hi: 'hi-IN', te: 'te-IN', ml: 'ml-IN' };
export type VoiceState = 'idle' | 'starting' | 'listening' | 'working';
export type VoiceError = 'blocked' | 'no_mic' | 'empty' | 'failed' | 'unavailable';

const MAX_MS = 60_000;
const SILENCE_MS = 2_500;
const NOT_STARTED_MS = 2_500;
const NO_SPEECH_MS = 10_000;
const SPEECH_LEVEL = 0.02;
const ENGINE_KEY = 'nutriai_voice_engine';

const browserEngine = (): any => (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
const canRecord = () => typeof MediaRecorder !== 'undefined' && !!navigator.mediaDevices?.getUserMedia;
const prefersRecorder = () => { try { return sessionStorage.getItem(ENGINE_KEY) === 'recorder'; } catch { return false; } };
const rememberRecorder = () => { try { sessionStorage.setItem(ENGINE_KEY, 'recorder'); } catch { /* private mode */ } };

/** 16-bit mono WAV, the one format the server accepts. */
export function encodeWav(samples: Float32Array, rate: number): Blob {
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
  const text = (at: number, s: string) => [...s].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  text(0, 'RIFF'); view.setUint32(4, 36 + samples.length * 2, true); text(8, 'WAVEfmt ');
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  text(36, 'data'); view.setUint32(40, samples.length * 2, true);
  samples.forEach((v, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v)) * 0x7fff, true));
  return new Blob([view.buffer], { type: 'audio/wav' });
}

async function toWav(recording: Blob): Promise<Blob> {
  const ctx = new AudioContext();
  try {
    const audio = await ctx.decodeAudioData(await recording.arrayBuffer());
    const rate = 16_000;
    const offline = new OfflineAudioContext(1, Math.max(1, Math.ceil(audio.duration * rate)), rate);
    const src = offline.createBufferSource();
    src.buffer = audio;
    src.connect(offline.destination);
    src.start();
    return encodeWav((await offline.startRendering()).getChannelData(0), rate);
  } finally {
    ctx.close().catch(() => {});
  }
}

/**
 * Voice input that does not depend on one service. It uses the browser's live speech recognition when that works.
 * Where the browser has none, or its service fails or ends silently, it records and lets the NutriAI server transcribe.
 * Nothing here throws: every problem becomes `error`.
 */
export function useVoiceInput({ lang, serverVoice, onText }: { lang: string; serverVoice: boolean; onText: (text: string) => void }) {
  const [state, setState] = useState<VoiceState>('idle');
  const [error, setError] = useState<VoiceError | null>(null);
  const [level, setLevel] = useState(0);
  const run = useRef(0); // each start gets a number; callbacks from an older run are ignored
  const finish = useRef<() => void>(() => {});
  const discard = useRef<() => void>(() => {});
  const text = useRef(onText);
  text.current = onText;

  const settle = useCallback((id: number, problem: VoiceError | null = null) => {
    if (id !== run.current) return;
    finish.current = () => {};
    discard.current = () => {};
    setLevel(0);
    setState('idle');
    setError(problem);
  }, []);

  const record = useCallback(async (id: number) => {
    if (!serverVoice || !canRecord()) { settle(id, 'unavailable'); return; }
    let stream: MediaStream | null = null;
    let ctx: AudioContext | null = null;
    let timer = 0;
    const release = () => {
      window.clearInterval(timer);
      stream?.getTracks().forEach((t) => t.stop());
      ctx?.close().catch(() => {});
      ctx = null;
    };
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      if (id !== run.current) { release(); return; }
      const recorder = new MediaRecorder(stream);
      const chunks: Blob[] = [];
      let dropped = false;
      let heard = false;
      recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
      recorder.onerror = () => { dropped = true; release(); settle(id, 'failed'); };
      recorder.onstop = async () => {
        release();
        if (dropped || id !== run.current) return;
        if (!heard || !chunks.length) { settle(id, 'empty'); return; }
        setState('working');
        try {
          const form = new FormData();
          form.append('file', await toWav(new Blob(chunks, { type: recorder.mimeType })), 'voice.wav');
          form.append('language', lang);
          const { data } = await api.post<{ text: string }>('/chat/transcribe', form);
          if (id !== run.current) return;
          text.current(data.text);
          settle(id);
        } catch (e) {
          const code = apiError(e).code;
          settle(id, code === 'VOICE_EMPTY' ? 'empty' : code === 'VOICE_UNAVAILABLE' ? 'unavailable' : 'failed');
        }
      };
      finish.current = () => { if (recorder.state !== 'inactive') recorder.stop(); };
      discard.current = () => { dropped = true; if (recorder.state !== 'inactive') recorder.stop(); release(); };

      ctx = new AudioContext();
      const meter = ctx.createAnalyser();
      meter.fftSize = 1024;
      ctx.createMediaStreamSource(stream).connect(meter);
      const wave = new Float32Array(meter.fftSize);
      const started = Date.now();
      let lastSpeech = started;
      timer = window.setInterval(() => {
        meter.getFloatTimeDomainData(wave);
        const rms = Math.sqrt(wave.reduce((s, v) => s + v * v, 0) / wave.length);
        setLevel(Math.min(1, rms * 8));
        const now = Date.now();
        if (rms > SPEECH_LEVEL) { heard = true; lastSpeech = now; }
        if (now - started > MAX_MS || now - lastSpeech > (heard ? SILENCE_MS : NO_SPEECH_MS)) finish.current();
      }, 100);
      recorder.start(250);
      setState('listening');
    } catch (e) {
      release();
      const name = (e as DOMException)?.name;
      settle(id, name === 'NotAllowedError' || name === 'SecurityError' ? 'blocked' : name === 'NotFoundError' ? 'no_mic' : 'failed');
    }
  }, [lang, serverVoice, settle]);

  const recognise = useCallback((id: number) => {
    const Engine = browserEngine();
    const startedAt = Date.now();
    let said = '';
    let begun = false;
    let done = false;
    const end = (next: () => void) => { if (!done && id === run.current) { done = true; window.clearTimeout(limit); window.clearTimeout(watchdog); next(); } };
    const fallBack = (cleanUp?: () => void) => end(() => { cleanUp?.(); rememberRecorder(); record(id); });
    let watchdog = 0;
    const limit = window.setTimeout(() => finish.current(), MAX_MS);
    try {
      const rec = new Engine();
      rec.lang = SPEECH_LANG[lang] || 'en-IN';
      rec.interimResults = true;
      // Android repeats earlier words in continuous mode, so there it stops at the first pause.
      rec.continuous = !/Android/i.test(navigator.userAgent);
      let stopping = false;
      let quiet = 0;
      const waitForSilence = () => { window.clearTimeout(quiet); quiet = window.setTimeout(() => finish.current(), SILENCE_MS); };
      rec.onstart = () => { begun = true; window.clearTimeout(watchdog); if (id === run.current && !done) setState('listening'); };
      rec.onresult = (e: any) => {
        said = Array.from(e.results as ArrayLike<any>).map((r) => r[0].transcript.trim()).join(' ').trim();
        waitForSilence();
      };
      rec.onerror = (e: any) => {
        if (e.error === 'not-allowed') end(() => settle(id, 'blocked'));
        else if (e.error === 'audio-capture') end(() => settle(id, 'no_mic'));
        else if (e.error === 'no-speech') end(() => settle(id, 'empty'));
        else if (e.error !== 'aborted' && !said) fallBack();
      };
      rec.onend = () => {
        window.clearTimeout(quiet);
        if (said) end(() => { text.current(said); settle(id); });
        else if (stopping) end(() => settle(id, 'empty'));
        // Some browsers offer speech recognition but end at once without an error.
        else if (!begun || Date.now() - startedAt < 4_000) fallBack();
        else end(() => settle(id, 'empty'));
      };
      finish.current = () => { stopping = true; try { rec.stop(); } catch { end(() => settle(id)); } };
      discard.current = () => { done = true; window.clearTimeout(limit); window.clearTimeout(quiet); window.clearTimeout(watchdog); try { rec.abort(); } catch { /* already ended */ } };
      rec.start();
      // Some browsers accept start() and then do nothing. Only watch for that once the microphone is allowed,
      // so that a permission question is never cut short.
      navigator.permissions?.query({ name: 'microphone' as PermissionName }).then((p) => {
        if (p.state !== 'granted' || begun || done || id !== run.current) return;
        watchdog = window.setTimeout(() => fallBack(() => { try { rec.abort(); } catch { /* never started */ } }), NOT_STARTED_MS);
      }).catch(() => {});
    } catch {
      fallBack();
    }
  }, [lang, record, settle]);

  const start = useCallback(() => {
    discard.current();
    const id = ++run.current;
    setError(null);
    setState('starting');
    if (browserEngine() && !prefersRecorder()) recognise(id); else record(id);
  }, [recognise, record]);

  const cancel = useCallback(() => { discard.current(); settle(run.current); run.current++; }, [settle]);
  useEffect(() => () => { run.current++; discard.current(); }, []);

  return { state, error, level, start, stop: useCallback(() => finish.current(), []), cancel, supported: !!browserEngine() || (serverVoice && canRecord()) };
}

/** Reads text aloud sentence by sentence: Chrome silently stops a single long utterance after about 15 seconds. */
export function useReadAloud(lang: string, onNoVoice: () => void) {
  const [speaking, setSpeaking] = useState<string | null>(null);
  const turn = useRef(0);
  const synth = typeof window !== 'undefined' ? window.speechSynthesis : undefined;
  const stop = useCallback(() => { turn.current++; synth?.cancel(); setSpeaking(null); }, [synth]);
  useEffect(() => () => { turn.current++; synth?.cancel(); }, [synth]);
  const toggle = (id: string, content: string) => {
    if (!synth) return;
    const again = speaking === id;
    stop();
    if (again) return;
    const voices = synth.getVoices();
    const voice = voices.find((v) => v.lang.replace('_', '-') === SPEECH_LANG[lang]) ?? voices.find((v) => v.lang.slice(0, 2) === lang);
    if (voices.length && !voice) { onNoVoice(); return; }
    const mine = turn.current;
    const parts = content.replace(/[*#_`]/g, '').match(/[^.!?।\n]+[.!?।]*/g)?.map((s) => s.trim()).filter(Boolean) ?? [];
    const next = (i: number) => {
      if (mine !== turn.current) return;
      if (i >= parts.length) { setSpeaking(null); return; }
      const u = new SpeechSynthesisUtterance(parts[i]);
      u.lang = SPEECH_LANG[lang] || 'en-IN';
      if (voice) u.voice = voice;
      u.onend = () => next(i + 1);
      u.onerror = () => { if (mine === turn.current) { setSpeaking(null); onNoVoice(); } };
      synth.speak(u);
    };
    setSpeaking(id);
    next(0);
  };
  return { speaking, toggle, stop, supported: !!synth };
}
