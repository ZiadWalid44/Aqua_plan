// frontend/src/test/App.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import App from '../App';

describe('Stage 1 Frontend Foundation', () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          status: 'ok',
          app_name: 'AquaPlan',
          version: '0.1.0',
          stage: 'stage_1_foundation',
          database_connected: true,
          storage: {
            db: { available: true, writable: true },
            uploads: { available: true, writable: true },
            reports: { available: true, writable: true },
            logs: { available: true, writable: true },
          },
          frontend_build_available: true,
        }),
      }),
    );
  });

  it('defaults to Arabic RTL and toggles to English LTR', async () => {
    render(<App />);
    expect(document.documentElement.dir).toBe('rtl');
    expect(document.documentElement.lang).toBe('ar');
    expect(await screen.findByText(/أكوا بلان/)).toBeInTheDocument();

    fireEvent.click(screen.getByTestId('language-switcher'));
    expect(document.documentElement.dir).toBe('ltr');
    expect(document.documentElement.lang).toBe('en');
    expect(await screen.findByText(/AquaPlan/)).toBeInTheDocument();
  });
});