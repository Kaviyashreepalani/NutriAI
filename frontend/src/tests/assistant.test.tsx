import React from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, fireEvent, render, renderHook, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import '../lib/i18n';
import { api } from '../lib/api';
import { encodeWav, useVoiceInput } from '../lib/voice';
import { AssistantPage, RichText } from '../pages/app/Assistant';
import { PageBoundary } from '../components/ui/PageBoundary';

const w = window as any;
/** A stand-in for the browser's speech service whose behaviour each test decides. */
function speech(behave: (rec: any) => void) {
  w.webkitSpeechRecognition = class { start() { setTimeout(() => behave(this), 0); } stop() { setTimeout(() => (this as any).onend?.(), 0); } abort() {} };
}
const wrap = (ui: React.ReactElement) => render(
  <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><MemoryRouter>{ui}</MemoryRouter></QueryClientProvider>,
);

beforeEach(() => { sessionStorage.clear(); Element.prototype.scrollTo = vi.fn() as any; });
afterEach(() => { vi.restoreAllMocks(); delete w.webkitSpeechRecognition; });

describe('voice input', () => {
  const setup = (serverVoice = false) => { const onText = vi.fn(); return { onText, ...renderHook(() => useVoiceInput({ lang: 'en', serverVoice, onText })) }; };

  it('returns what was said', async () => {
    speech((r) => { r.onstart(); r.onresult({ results: [[{ transcript: 'iron in' }], [{ transcript: 'ragi' }]] }); r.onend(); });
    const { result, onText } = setup();
    act(() => result.current.start());
    await waitFor(() => expect(onText).toHaveBeenCalledWith('iron in ragi'));
    expect(result.current.state).toBe('idle');
    expect(result.current.error).toBeNull();
  });
  it.each([
    ['a blocked microphone', (r: any) => { r.onerror({ error: 'not-allowed' }); r.onend(); }, 'blocked'],
    ['no microphone', (r: any) => { r.onerror({ error: 'audio-capture' }); r.onend(); }, 'no_mic'],
    ['a service that ends silently', (r: any) => r.onend(), 'unavailable'],
    ['a service without network', (r: any) => { r.onerror({ error: 'network' }); r.onend(); }, 'unavailable'],
  ])('explains %s instead of just stopping', async (_n, behave, expected) => {
    speech(behave);
    const { result } = setup();
    act(() => result.current.start());
    await waitFor(() => expect(result.current.error).toBe(expected));
    expect(result.current.state).toBe('idle');
  });
  it('gives up on a service that never starts', async () => {
    speech(() => {});
    Object.defineProperty(navigator, 'permissions', { configurable: true, value: { query: async () => ({ state: 'granted' }) } });
    const { result } = setup();
    act(() => result.current.start());
    await waitFor(() => expect(result.current.error).toBe('unavailable'), { timeout: 4000 });
    delete (navigator as any).permissions;
  });
  it('survives a speech service that throws', async () => {
    w.webkitSpeechRecognition = class { constructor() { throw new Error('boom'); } };
    const { result } = setup();
    act(() => result.current.start());
    await waitFor(() => expect(result.current.error).toBe('unavailable'));
  });
  it('writes a valid WAV header', async () => {
    const blob = encodeWav(new Float32Array(160), 16000);
    expect(blob.size).toBe(44 + 320);
    expect(blob.type).toBe('audio/wav');
  });
});

describe('assistant', () => {
  const session = { session_id: null, messages: [], ai_enabled: true, voice_enabled: false };
  beforeEach(() => { vi.spyOn(api, 'get').mockImplementation(async (url: string) => ({ data: url === '/chat/session' ? session : [] }) as never); });
  const ask = async (q: string) => {
    fireEvent.change(await screen.findByLabelText('Type your question'), { target: { value: q } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));
  };

  it('shows the answer with its card, button and next questions', async () => {
    vi.spyOn(api, 'post').mockResolvedValue({ data: { session_id: 's1', message: { id: 'a', role: 'assistant', content: 'Ragi has **calcium**.', follow_ups: ['needs'], actions: [{ id: 'vitamin_d' }],
      cards: [{ type: 'foods', units: { calcium: 'mg' }, items: [{ name: 'Finger Millet (Ragi)', local_names: {}, category: 'cereal_millet', source_ref: 'IFCT 2017 A010', values: { calcium: 364 } }] }] } } } as never);
    wrap(<AssistantPage />);
    await ask('ragi');
    expect(await screen.findByText('364 mg')).toBeInTheDocument();
    expect(screen.getByText('IFCT 2017 A010')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Design a food' })).toHaveAttribute('href', '/app/vitamin-d');
    expect(screen.getByRole('button', { name: 'How much iron do I need each day?' })).toBeInTheDocument();
  });
  it('keeps the question when the server fails', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(new Error('offline'));
    wrap(<AssistantPage />);
    await ask('my long question');
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.getByLabelText('Type your question')).toHaveValue('my long question');
  });
  it('never renders HTML from an answer', () => {
    const { container } = render(<RichText text={'<img src=x onerror=alert(1)>\n\n- one\n- **two**'} />);
    expect(container.querySelector('img')).toBeNull();
    expect(container.querySelectorAll('li')).toHaveLength(2);
    expect(container.querySelector('strong')).toHaveTextContent('two');
  });
});

describe('page failures', () => {
  it('offers a retry and recovers', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    let broken = true;
    const Page = () => { if (broken) throw new Error('500'); return <p>loaded</p>; };
    wrap(<PageBoundary page="/x"><Page /></PageBoundary>);
    expect(screen.getByText('This page could not load')).toBeInTheDocument();
    broken = false;
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('loaded')).toBeInTheDocument();
  });
});
