import React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import i18n from '../lib/i18n';
import { api } from '../lib/api';
import en from '../locales/en.json';
import ta from '../locales/ta.json';
import { CompositionBar } from '../components/domain/CompositionBar';
import { PairingMeter } from '../components/domain/PairingMeter';
import { ReasonList } from '../components/domain/Reasons';
import { Home } from '../pages/public/Home';
import { SAMPLE_RECIPE } from '../pages/public/sample';
import { cn } from '../lib/format';

const withProviders = (ui: React.ReactElement) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
};

afterEach(async () => {
  vi.restoreAllMocks();
  await i18n.changeLanguage('en');
});

describe('translations', () => {
  it('bundles every language with the same keys', () => {
    const keys = (o: object, p = ''): string[] =>
      Object.entries(o).flatMap(([k, v]) => (v && typeof v === 'object' ? keys(v, `${p}${k}.`) : [`${p}${k}`]));
    expect(keys(ta).sort()).toEqual(keys(en).sort());
  });

  it('switches language at runtime', async () => {
    await i18n.changeLanguage('ta');
    expect(i18n.t('nav.reports')).not.toBe(en.nav.reports);
    expect(document.documentElement.lang).toBe('ta');
  });
});

describe('domain components', () => {
  it('shows every ingredient of a recipe in the composition bar', () => {
    render(<CompositionBar parts={SAMPLE_RECIPE.parts} serving={SAMPLE_RECIPE.serving} />);
    for (const p of SAMPLE_RECIPE.parts) expect(screen.getAllByText(p.name).length).toBeGreaterThan(0);
    expect(screen.getByRole('figure')).toBeInTheDocument();
  });

  it('shows iron, vitamin C and the pairing ratio', () => {
    render(<PairingMeter iron={4.35} ironMin={4.35} ironMax={8.7} vitC={27.5} ratio={2} absorbable={0.51} absorptionPct={11.7} />);
    expect(screen.getByText(/Iron/)).toBeInTheDocument();
    expect(screen.getByText(/2 : 1/)).toBeInTheDocument();
  });

  it('translates reason codes with formatted numbers', () => {
    render(<ReasonList reasons={[{ code: 'COST_WITHIN_BUDGET', params: { cost: 9.73, budget: 30 } }]} />);
    expect(screen.getByText(/9\.73/)).toBeInTheDocument();
  });
});

describe('pages', () => {
  it('renders the home page even when the API is down', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(new Error('offline'));
    withProviders(<Home />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(en.home.title);
  });
});

describe('helpers', () => {
  it('joins class names and skips empty values', () => {
    expect(cn('a', false, null, undefined, '', 0, 'b')).toBe('a b');
  });
});
