import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import '../i18n';
import i18n from '../i18n';
import { ForecastingUncertaintyView } from '../components/ForecastingUncertaintyView';

describe('ForecastingUncertaintyView (Stage 5)', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('en');
    vi.restoreAllMocks();
  });

  it('renders dictionary sidebar, supports quick-add day, runs forecast, switches horizons, and shows collapsible warnings', async () => {
    const mockBatchResponse = {
      batch_id: 'BCH-TEST1234',
      method: 'exp003_recursive_rf',
      is_trained_ml_model: true,
      model_id: 'ds001_exp003_recursive_rf_v1',
      model_version: '1.0.0',
      confidence_level: 0.9,
      generated_at: '2026-12-14T22:15:00Z',
      forecasts: [
        {
          forecast_id: 'FCT-H1',
          method: 'exp003_recursive_rf',
          method_label: 'EXP003 Recursive Random Forest (H=1d Open-Loop Forecast)',
          is_trained_ml_model: true,
          model_id: 'ds001_exp003_recursive_rf_v1',
          model_version: '1.0.0',
          experiment_id: 'DS001-EXP003',
          horizon_days: 1,
          prediction: 65.2,
          target_unit: 'dataset_units_unverified',
          is_optimal_or_safe_dose: false,
          prediction_interval: {
            lower_bound: 58.96,
            upper_bound: 71.44,
            half_width_q: 6.24,
            full_width_2q: 12.48,
            is_safety_limit: false,
            interval_role: 'EMPIRICAL_HISTORICAL_DISPERSION_ONLY',
          },
          confidence_level: 0.9,
          calibration_metadata: {
            calibration_id: 'DS001-EXP003-VAL-CONFORMAL-LOCKED-V1',
            calibration_policy: 'LOCKED_STATIC_FULL_VALIDATION',
            calibration_window: { start_date: '2024-04-07', end_date: '2024-12-18' },
            calibration_sample_size: 256,
            adaptive_conformal_enabled: false,
            disclaimers: ['Not a safety limit'],
          },
          routing_reason: 'Selected EXP003 Recursive RF.',
          input_availability: { future_raw_water_available: false },
          warnings: ['Historical dosage estimate only (DS-001 dataset units); NOT an optimal or safe treatment dose.'],
          limitations: ['Holdout Test H=1d: MAE = 2.661'],
          generated_at: '2026-12-14T22:15:00Z',
        },
        {
          forecast_id: 'FCT-H3',
          method: 'exp003_recursive_rf',
          method_label: 'EXP003 Recursive Random Forest (H=3d Open-Loop Forecast)',
          is_trained_ml_model: true,
          model_id: 'ds001_exp003_recursive_rf_v1',
          model_version: '1.0.0',
          experiment_id: 'DS001-EXP003',
          horizon_days: 3,
          prediction: 64.8,
          target_unit: 'dataset_units_unverified',
          is_optimal_or_safe_dose: false,
          prediction_interval: {
            lower_bound: 56.16,
            upper_bound: 73.44,
            half_width_q: 8.637,
            full_width_2q: 17.273,
            is_safety_limit: false,
            interval_role: 'EMPIRICAL_HISTORICAL_DISPERSION_ONLY',
          },
          confidence_level: 0.9,
          calibration_metadata: {
            calibration_id: 'DS001-EXP003-VAL-CONFORMAL-LOCKED-V1',
            calibration_policy: 'LOCKED_STATIC_FULL_VALIDATION',
            calibration_window: { start_date: '2024-04-07', end_date: '2024-12-18' },
            calibration_sample_size: 254,
            adaptive_conformal_enabled: false,
            disclaimers: ['Not a safety limit'],
          },
          routing_reason: 'Selected EXP003 Recursive RF.',
          input_availability: { future_raw_water_available: false },
          warnings: ['Forecast horizon degradation warning (H=3d)'],
          limitations: ['Holdout Test H=3d: MAE = 3.459'],
          generated_at: '2026-12-14T22:15:00Z',
        },
      ],
    };

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => mockBatchResponse,
    } as Response);

    render(<ForecastingUncertaintyView />);

    expect(screen.getByTestId('parameter-dictionary-sidebar')).toBeTruthy();

    fireEvent.change(screen.getByTestId('quick-add-dose-input'), { target: { value: '66.5' } });
    fireEvent.click(screen.getByTestId('quick-add-dose-btn'));
    expect((screen.getByTestId('dosage-history-input') as HTMLTextAreaElement).value.endsWith('66.5')).toBe(true);

    fireEvent.change(screen.getByTestId('forecast-mode-select'), {
      target: { value: 'recursive' },
    });
    fireEvent.click(screen.getByTestId('run-forecast-btn'));

    await waitFor(() => {
      expect(screen.getByTestId('forecast-results-panel')).toBeTruthy();
    });

    expect(screen.getByTestId('forecast-point-value').textContent).toContain('65.20');
    expect(screen.getByTestId('forecast-interval-value').textContent).toContain('59.0');

    fireEvent.click(screen.getByTestId('toggle-technical-notes-btn'));
    expect(screen.getByTestId('forecast-warnings-list').textContent).toContain('NOT an optimal or safe treatment dose');

    fireEvent.click(screen.getByTestId('horizon-pill-3'));
    expect(screen.getByTestId('forecast-point-value').textContent).toContain('64.80');

    await i18n.changeLanguage('ar');
    expect(screen.getByTestId('parameter-dictionary-sidebar').textContent).toContain('قاموس المصطلحات والمدخلات');
  });
});

