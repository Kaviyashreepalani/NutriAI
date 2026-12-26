import React from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import '../lib/i18n';
import { api, tokenStore } from '../lib/api';
import { AuthProvider, useAuth } from '../lib/auth';
import { titleKey } from '../components/layout/RouteEffects';
import { VitaminDPage } from '../pages/app/VitaminD';

const wrap = (ui: React.ReactElement, path = '/') => render(
  <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
    <MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter>
  </QueryClientProvider>,
);
const httpError = (status: number) => Object.assign(new Error('http'), { isAxiosError: true, response: { status, data: {} } });
const Who = () => { const { user, loading } = useAuth(); return <p>{loading ? 'loading' : user ? 'in' : 'out'}</p>; };
const Where = () => <p data-testid="where">{useLocation().pathname}</p>;

beforeEach(() => tokenStore.set('token'));
afterEach(() => { vi.restoreAllMocks(); tokenStore.clear(); });

describe('session', () => {
  it('keeps the token when the server cannot be reached', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(new Error('offline'));
    wrap(<AuthProvider><Who /></AuthProvider>);
    await screen.findByText('out');
    expect(tokenStore.get()).toBe('token');
  });
  it('drops the token when the server rejects it', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(httpError(401));
    wrap(<AuthProvider><Who /></AuthProvider>);
    await screen.findByText('out');
    expect(tokenStore.get()).toBeNull();
  });
});

describe('page titles', () => {
  it('uses the most specific match', () => {
    expect(titleKey('/app/vitamin-d/123')).toBe('nav.vitamin_d_design');
    expect(titleKey('/vitamin-d')).toBe('nav.vitamin_d');
    expect(titleKey('/')).toBeUndefined();
  });
});

describe('vitamin D form', () => {
  const context = { age: 75, sex: 'female', status: 'not_pregnant', vitd_ng_ml: 16, calcium_mg_dl: null, labs_at: null, diet_type: 'vegetarian', allergens: ['dairy'], budget_inr: 30 };
  const open = async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => ({ data: url.endsWith('context') ? context : [] }) as never);
    wrap(<><VitaminDPage /><Where /></>, '/app/vitamin-d');
    await waitFor(() => expect(screen.getByLabelText('Age in years')).toHaveValue(75));
  };
  it('offers 800 IU only above 70 and starts a child at 400 IU', async () => {
    await open();
    expect(screen.getByRole('button', { name: /800 IU/ })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Someone in my family' }));
    fireEvent.change(screen.getByLabelText('Age in years'), { target: { value: '3' } });
    expect(screen.queryByRole('button', { name: /800 IU/ })).toBeNull();
    expect(screen.getByRole('button', { name: /400 IU/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /Laddoo/ })).toBeDisabled();
  });
  it("does not carry the user's own lab value or allergies over to a relative", async () => {
    await open();
    fireEvent.click(screen.getByRole('button', { name: 'Someone in my family' }));
    expect(screen.getByLabelText(/Vitamin D, 25/)).toHaveValue('');
    expect(screen.getByRole('button', { name: 'Dairy' })).toHaveAttribute('aria-pressed', 'false');
  });
  it('sends the chosen values and opens the result', async () => {
    await open();
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: { id: 'abc' } } as never);
    fireEvent.click(screen.getByRole('button', { name: 'Check safety and design' }));
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/app/vitamin-d/abc'));
    expect(post.mock.calls[0][1]).toMatchObject({ for_self: true, age: 75, vitd_ng_ml: 16, calcium_mg_dl: null, dose_iu: 600, allergens: ['dairy'] });
  });
});
