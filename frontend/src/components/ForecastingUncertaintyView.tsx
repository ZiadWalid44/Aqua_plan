import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  BookOpen,
  ChevronDown,
  ChevronUp,
  Compass,
  Droplet,
  Droplets,
  Info,
  Layers,
  Plus,
  RotateCcw,
  SlidersHorizontal,
  TrendingDown,
} from 'lucide-react';
import {
  postPersistenceForecast,
  postRecursiveForecast,
  postSequentialForecast,
  SingleForecastResponse,
} from '../api/client';

type ForecastMode = 'sequential' | 'recursive' | 'persistence';

interface DictEntry {
  term: string;
  desc: string;
}

const DEFAULT_HISTORY_30 = [
  60.1, 61.0, 59.8, 60.5, 61.2, 62.0, 61.5, 60.9, 61.8, 62.4,
  63.0, 62.7, 63.1, 62.9, 63.5, 64.0, 63.8, 64.2, 64.5, 63.9,
  64.1, 64.8, 65.0, 64.6, 65.2, 65.5, 65.1, 64.9, 65.4, 65.8,
];

export const ForecastingUncertaintyView: React.FC = () => {
  const { t } = useTranslation();

  const [mode, setMode] = useState<ForecastMode>('sequential');
  const [selectedHorizon, setSelectedHorizon] = useState<1 | 3 | 7>(1);
  const [confidenceLevel, setConfidenceLevel] = useState<0.8 | 0.9 | 0.95>(0.9);
  const [showDetails, setShowDetails] = useState(false);

  const [waterTemp, setWaterTemp] = useState('21.5');
  const [inflow, setInflow] = useState('135000');
  const [turbidity, setTurbidity] = useState('18.4');
  const [ph, setPh] = useState('7.9');
  const [ammonia, setAmmonia] = useState('0.18');
  const [preOzonation, setPreOzonation] = useState('0.66');
  const [turbidityLag1, setTurbidityLag1] = useState('19.1');
  const [inflowLag1, setInflowLag1] = useState('136200');

  const [historyText, setHistoryText] = useState(DEFAULT_HISTORY_30.join(', '));
  const [newDoseInput, setNewDoseInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [forecastsByHorizon, setForecastsByHorizon] = useState<Record<number, SingleForecastResponse>>({});

  const parseHistory = (): number[] => {
    const parts = historyText
      .split(',')
      .map((s) => s.trim())
      .filter((s) => s.length > 0);
    const nums = parts.map((p) => Number(p));
    if (nums.some((n) => !Number.isFinite(n) || n <= 0)) {
      throw new Error('All dosage history values must be valid positive numbers.');
    }
    return nums;
  };

  const handleAppendDose = () => {
    setErrorMsg(null);
    const val = Number(newDoseInput);
    if (!Number.isFinite(val) || val <= 0) {
      setErrorMsg('Enter a valid positive dosage value to append.');
      return;
    }
    try {
      const current = parseHistory();
      const updated = current.length >= 30 ? [...current.slice(1), val] : [...current, val];
      setHistoryText(updated.join(', '));
      setNewDoseInput('');
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Invalid history series.');
    }
  };

  const handleResetHistory = () => {
    setErrorMsg(null);
    setHistoryText(DEFAULT_HISTORY_30.join(', '));
  };

  const handleRunForecast = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErrorMsg(null);
    try {
      const history = parseHistory();
      if (mode === 'sequential') {
        const res = await postSequentialForecast({
          raw_water: {
            water_temperature: Number(waterTemp),
            inflow: Number(inflow),
            turbidity: Number(turbidity),
            ph: Number(ph),
            ammonia_nitrogen: Number(ammonia),
            pre_ozonation: Number(preOzonation),
          },
          dosage_history: history,
          turbidity_lag1: Number(turbidityLag1),
          inflow_lag1: Number(inflowLag1),
          confidence_level: confidenceLevel,
        });
        setSelectedHorizon(1);
        setForecastsByHorizon({ 1: res });
      } else if (mode === 'recursive') {
        const multi = await postRecursiveForecast({
          dosage_history: history,
          horizons: [1, 3, 7],
          confidence_level: confidenceLevel,
        });
        const map: Record<number, SingleForecastResponse> = {};
        for (const item of multi.forecasts) {
          map[item.horizon_days] = item;
        }
        setForecastsByHorizon(map);
      } else {
        if (history.length < 1) {
          throw new Error('At least one known dosage value is required.');
        }
        const multi = await postPersistenceForecast({
          last_known_dosage: history[history.length - 1],
          horizons: [1, 3, 7],
          confidence_level: confidenceLevel,
        });
        const map: Record<number, SingleForecastResponse> = {};
        for (const item of multi.forecasts) {
          map[item.horizon_days] = item;
        }
        setForecastsByHorizon(map);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Forecast request failed.');
    } finally {
      setLoading(false);
    }
  };

  const activeForecast =
    mode === 'sequential'
      ? forecastsByHorizon[1]
      : forecastsByHorizon[selectedHorizon] || forecastsByHorizon[1];

  const getCleanModeTitle = (methodKey: string): string => {
    if (methodKey === 'wf6_sequential_rf') return t('forecast.modeNameSequential');
    if (methodKey === 'exp003_recursive_rf') return t('forecast.modeNameRecursive');
    return t('forecast.modeNamePersistence');
  };

  const dictionaryItems = t('forecast.dictItems', { returnObjects: true }) as DictEntry[];
  const parsedCount = historyText
    .split(',')
    .map((s) => s.trim())
    .filter((s) => s.length > 0).length;

  return (
    <div className="space-y-6" data-testid="forecasting-uncertainty-view">
      {/* Header + Subtle Aquatic Info Pill */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-full rounded-tr-none -rotate-45 bg-gradient-to-br from-sky-400 to-blue-600 flex items-center justify-center text-white shadow-sm">
            <Droplets className="w-5 h-5 rotate-45" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-900">{t('forecast.heading')}</h1>
            <p className="text-xs text-slate-500 mt-0.5">{t('forecast.subheading')}</p>
          </div>
        </div>

        <div
          role="alert"
          data-testid="forecast-safety-banner"
          className="flex items-center gap-2 rounded-2xl border border-sky-200 bg-sky-50/90 px-3.5 py-2 text-xs text-blue-800 max-w-xl"
        >
          <Info className="w-4 h-4 text-blue-600 shrink-0" />
          <span>{t('forecast.safetyBannerBody')}</span>
        </div>
      </div>

      {/* Main 12-Column Aquatic Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <div className="lg:col-span-8 space-y-5">
          <form
            onSubmit={handleRunForecast}
            className="rounded-3xl border border-sky-200/90 bg-white p-6 shadow-xs space-y-5"
          >
            <div className="grid grid-cols-1 sm:grid-cols-12 gap-3.5">
              <div className="sm:col-span-6">
                <label htmlFor="forecast-mode-select" className="block text-xs font-semibold text-slate-700 mb-1">
                  {t('forecast.modeLabel')}
                </label>
                <select
                  id="forecast-mode-select"
                  data-testid="forecast-mode-select"
                  value={mode}
                  onChange={(e) => {
                    const next = e.target.value as ForecastMode;
                    setMode(next);
                    if (next === 'sequential') setSelectedHorizon(1);
                  }}
                  className="w-full rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-2 text-sm text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
                >
                  <option value="sequential">{t('forecast.modeSequential')}</option>
                  <option value="recursive">{t('forecast.modeRecursive')}</option>
                  <option value="persistence">{t('forecast.modePersistence')}</option>
                </select>
              </div>

              <div className="sm:col-span-3">
                <label htmlFor="horizon-select" className="block text-xs font-semibold text-slate-700 mb-1">
                  {t('forecast.horizonLabel')}
                </label>
                <select
                  id="horizon-select"
                  data-testid="horizon-select"
                  value={mode === 'sequential' ? 1 : selectedHorizon}
                  disabled={mode === 'sequential'}
                  onChange={(e) => setSelectedHorizon(Number(e.target.value) as 1 | 3 | 7)}
                  className="w-full rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-2 text-sm text-slate-800 disabled:opacity-50 focus:border-blue-500 focus:bg-white focus:outline-none"
                >
                  <option value={1}>{t('forecast.horizon1')}</option>
                  <option value={3}>{t('forecast.horizon3')}</option>
                  <option value={7}>{t('forecast.horizon7')}</option>
                </select>
              </div>

              <div className="sm:col-span-3">
                <label htmlFor="confidence-select" className="block text-xs font-semibold text-slate-700 mb-1">
                  {t('forecast.confidenceLabel')}
                </label>
                <select
                  id="confidence-select"
                  data-testid="confidence-select"
                  value={confidenceLevel}
                  onChange={(e) => setConfidenceLevel(Number(e.target.value) as 0.8 | 0.9 | 0.95)}
                  className="w-full rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-2 text-sm text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
                >
                  <option value={0.8}>80%</option>
                  <option value={0.9}>90%</option>
                  <option value={0.95}>95%</option>
                </select>
              </div>
            </div>

            {/* Section 1: Raw Water Inputs */}
            <div className="pt-4 border-t border-sky-100 space-y-3">
              <div className="flex items-center gap-1.5 text-xs font-bold text-blue-700">
                <Droplet className="w-3.5 h-3.5 fill-sky-400 text-blue-600" />
                <span>{t('forecast.rawWaterSection')}</span>
              </div>
              {mode === 'sequential' ? (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">{t('forecast.waterTemp')}</label>
                    <input
                      type="number"
                      step="any"
                      value={waterTemp}
                      onChange={(e) => setWaterTemp(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">{t('forecast.inflow')}</label>
                    <input
                      type="number"
                      step="any"
                      value={inflow}
                      onChange={(e) => setInflow(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">{t('forecast.turbidity')}</label>
                    <input
                      type="number"
                      step="any"
                      value={turbidity}
                      onChange={(e) => setTurbidity(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">{t('forecast.ph')}</label>
                    <input
                      type="number"
                      step="any"
                      value={ph}
                      onChange={(e) => setPh(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">{t('forecast.ammonia')}</label>
                    <input
                      type="number"
                      step="any"
                      value={ammonia}
                      onChange={(e) => setAmmonia(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">{t('forecast.preOzonation')}</label>
                    <input
                      type="number"
                      step="any"
                      value={preOzonation}
                      onChange={(e) => setPreOzonation(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">{t('forecast.turbidityLag1')}</label>
                    <input
                      type="number"
                      step="any"
                      value={turbidityLag1}
                      onChange={(e) => setTurbidityLag1(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">{t('forecast.inflowLag1')}</label>
                    <input
                      type="number"
                      step="any"
                      value={inflowLag1}
                      onChange={(e) => setInflowLag1(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                </div>
              ) : (
                <div className="rounded-xl border border-sky-100 bg-sky-50/60 px-3.5 py-2.5 text-xs text-slate-600">
                  {t('forecast.rawWaterDisabledNote')}
                </div>
              )}
            </div>

            {/* Section 2: Applied Dosage History + Quick '+ Add Day' Toolbar */}
            <div className="pt-4 border-t border-sky-100 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label htmlFor="dosage-history-input" className="flex items-center gap-1.5 text-xs font-bold text-blue-700">
                  <Droplet className="w-3.5 h-3.5 fill-sky-400 text-blue-600" />
                  <span>{t('forecast.historySection')}</span>
                  <span className="text-slate-500 font-mono">({parsedCount}/30)</span>
                </label>

                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    step="any"
                    data-testid="quick-add-dose-input"
                    placeholder={t('forecast.quickAddPlaceholder')}
                    value={newDoseInput}
                    onChange={(e) => setNewDoseInput(e.target.value)}
                    className="w-28 rounded-full border border-sky-200 bg-sky-50/50 px-3 py-1 text-xs text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                  />
                  <button
                    type="button"
                    data-testid="quick-add-dose-btn"
                    onClick={handleAppendDose}
                    className="inline-flex items-center gap-1 rounded-full border border-blue-200 bg-blue-50 hover:bg-blue-100 px-3 py-1 text-xs font-semibold text-blue-700 transition-colors"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>{t('forecast.quickAddBtn')}</span>
                  </button>
                  <button
                    type="button"
                    onClick={handleResetHistory}
                    className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 hover:bg-slate-100 px-3 py-1 text-xs text-slate-600 transition-colors"
                  >
                    <RotateCcw className="w-3 h-3" />
                    <span>{t('forecast.resetSampleBtn')}</span>
                  </button>
                </div>
              </div>

              <textarea
                id="dosage-history-input"
                data-testid="dosage-history-input"
                rows={2}
                value={historyText}
                onChange={(e) => setHistoryText(e.target.value)}
                className="w-full rounded-xl border border-sky-200 bg-sky-50/40 px-3 py-2 text-xs font-mono text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
              />
              <p className="text-[11px] text-slate-500">{t('forecast.historyHelp')}</p>
            </div>

            <div className="flex items-center justify-between gap-4 pt-1">
              <button
                type="submit"
                disabled={loading}
                data-testid="run-forecast-btn"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 text-sm font-semibold text-white shadow-md shadow-blue-500/20 transition-all disabled:opacity-60"
              >
                <Droplets className="w-4 h-4" />
                <span>{loading ? t('forecast.runningButton') : t('forecast.runButton')}</span>
              </button>

              {errorMsg && (
                <span role="alert" className="text-xs text-rose-600 font-semibold">
                  {errorMsg}
                </span>
              )}
            </div>
          </form>

          {/* Aquatic Droplet Results Cards */}
          {activeForecast && (
            <div className="space-y-4" data-testid="forecast-results-panel">
              {Object.keys(forecastsByHorizon).length > 1 && (
                <div className="flex flex-wrap items-center gap-2">
                  {([1, 3, 7] as const).map((h) => {
                    const item = forecastsByHorizon[h];
                    if (!item) return null;
                    const active = selectedHorizon === h;
                    return (
                      <button
                        key={h}
                        type="button"
                        data-testid={`horizon-pill-${h}`}
                        onClick={() => setSelectedHorizon(h)}
                        className={`px-3.5 py-1.5 rounded-full text-xs font-semibold border transition-all ${
                          active
                            ? 'bg-blue-600 border-blue-600 text-white shadow-xs'
                            : 'bg-white border-sky-200 text-slate-700 hover:bg-sky-50'
                        }`}
                      >
                        H={h}d • {item.prediction.toFixed(2)} [{item.prediction_interval.lower_bound.toFixed(1)} –{' '}
                        {item.prediction_interval.upper_bound.toFixed(1)}]
                      </button>
                    );
                  })}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {/* Droplet-Shaped Primary Dosage Card */}
                <div className="rounded-3xl rounded-tr-[2.5rem] border border-sky-200 bg-gradient-to-br from-white to-sky-50 p-5 shadow-xs space-y-2">
                  <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                    <span>{t('forecast.resultPredictionTitle')}</span>
                    <div className="h-7 w-7 rounded-full rounded-tr-none -rotate-45 bg-sky-100 text-blue-600 flex items-center justify-center">
                      <Droplet className="w-3.5 h-3.5 rotate-45 fill-sky-400" />
                    </div>
                  </div>
                  <div className="flex items-baseline gap-2">
                    <span className="text-2xl font-bold text-blue-900" data-testid="forecast-point-value">
                      {activeForecast.prediction.toFixed(2)}
                    </span>
                    <span className="text-xs font-medium text-sky-700">{t('forecast.unitBadge')}</span>
                  </div>
                  <div className="text-[11px] font-mono text-slate-400">
                    {activeForecast.forecast_id}
                  </div>
                </div>

                {/* Expected Range Card */}
                <div className="rounded-3xl rounded-tr-[2.5rem] border border-blue-200 bg-gradient-to-br from-white to-blue-50/70 p-5 shadow-xs space-y-2">
                  <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                    <span>{t('forecast.resultIntervalTitle')}</span>
                    <div className="h-7 w-7 rounded-full rounded-tr-none -rotate-45 bg-blue-100 text-blue-700 flex items-center justify-center">
                      <Layers className="w-3.5 h-3.5 rotate-45" />
                    </div>
                  </div>
                  <div className="text-xl font-bold text-blue-800" data-testid="forecast-interval-value">
                    {activeForecast.prediction_interval.lower_bound.toFixed(1)} –{' '}
                    {activeForecast.prediction_interval.upper_bound.toFixed(1)}
                  </div>
                  <div className="text-xs text-slate-600">
                    ±{activeForecast.prediction_interval.half_width_q.toFixed(1)} ({(activeForecast.confidence_level * 100).toFixed(0)}%{' '}
                    {t('forecast.rangeCaption')})
                  </div>
                </div>

                {/* Operating Mode Card */}
                <div className="rounded-3xl rounded-tr-[2.5rem] border border-cyan-200 bg-gradient-to-br from-white to-cyan-50/60 p-5 shadow-xs space-y-2">
                  <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                    <span>{t('forecast.resultMethodTitle')}</span>
                    <div className="h-7 w-7 rounded-full rounded-tr-none -rotate-45 bg-cyan-100 text-cyan-700 flex items-center justify-center">
                      <Compass className="w-3.5 h-3.5 rotate-45" />
                    </div>
                  </div>
                  <div className="text-sm font-bold text-slate-900" data-testid="forecast-method-label">
                    {getCleanModeTitle(activeForecast.method)}
                  </div>
                  <div className="text-xs text-slate-600">
                    H = {activeForecast.horizon_days}d •{' '}
                    <span className="font-semibold text-blue-700">
                      {activeForecast.is_trained_ml_model ? t('forecast.mlBadge') : t('forecast.nonMlBadge')}
                    </span>
                  </div>
                </div>
              </div>

              {/* Collapsible Technical Notes Drawer */}
              <div className="rounded-2xl border border-sky-200/80 bg-white/90">
                <button
                  type="button"
                  data-testid="toggle-technical-notes-btn"
                  onClick={() => setShowDetails((prev) => !prev)}
                  className="w-full flex items-center justify-between px-4 py-2.5 text-xs font-semibold text-slate-600 hover:text-blue-700 transition-colors"
                >
                  <span className="flex items-center gap-2">
                    <SlidersHorizontal className="w-3.5 h-3.5 text-blue-600" />
                    <span>{showDetails ? t('forecast.detailsToggleHide') : t('forecast.detailsToggleShow')}</span>
                  </span>
                  {showDetails ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </button>

                {showDetails && (
                  <div className="px-4 pb-4 pt-2 border-t border-sky-100 space-y-4 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-slate-500">
                      <span>Model: {activeForecast.method_label}</span>
                      <span className="font-mono text-[11px]">{activeForecast.calibration_metadata.calibration_id}</span>
                    </div>
                    <p className="text-slate-600">{activeForecast.routing_reason}</p>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                      <div className="rounded-xl border border-sky-100 bg-sky-50/50 p-2.5 text-slate-700">
                        {t('forecast.distinctionPrediction')}
                      </div>
                      <div className="rounded-xl border border-sky-100 bg-sky-50/50 p-2.5 text-slate-700">
                        {t('forecast.distinctionUncertainty')}
                      </div>
                      <div className="rounded-xl border border-sky-100 bg-sky-50/50 p-2.5 text-slate-700">
                        {t('forecast.distinctionEngineering')}
                      </div>
                      <div className="rounded-xl border border-sky-100 bg-sky-50/50 p-2.5 text-slate-700">
                        {t('forecast.distinctionRegulatory')}
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-1">
                      <div className="space-y-1.5">
                        <div className="flex items-center gap-1.5 font-semibold text-blue-700">
                          <TrendingDown className="w-3.5 h-3.5" />
                          <span>{t('forecast.degradationNoteTitle')}</span>
                        </div>
                        <p className="text-slate-600 leading-relaxed">{t('forecast.degradationNoteBody')}</p>
                        <ul className="space-y-1 text-slate-600 list-disc list-inside">
                          {activeForecast.limitations.map((lim, i) => (
                            <li key={i}>{lim}</li>
                          ))}
                        </ul>
                      </div>

                      <div className="space-y-1.5">
                        <div className="font-semibold text-slate-800">{t('forecast.warningsTitle')}</div>
                        <ul
                          className="space-y-1 text-slate-600 list-disc list-inside"
                          data-testid="forecast-warnings-list"
                        >
                          {activeForecast.warnings.map((w, i) => (
                            <li key={i}>{w}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Right Side Panel (4 cols): Aquatic Parameter & Term Dictionary */}
        <aside
          data-testid="parameter-dictionary-sidebar"
          className="lg:col-span-4 rounded-3xl border border-sky-200/90 bg-white p-5 shadow-xs space-y-3"
        >
          <div className="flex items-center gap-2.5 border-b border-sky-100 pb-3">
            <div className="h-8 w-8 rounded-full rounded-tr-none -rotate-45 bg-sky-100 text-blue-600 flex items-center justify-center shrink-0">
              <BookOpen className="w-4 h-4 rotate-45" />
            </div>
            <div>
              <h2 className="text-xs font-bold text-slate-900">{t('forecast.dictTitle')}</h2>
              <p className="text-[11px] text-slate-500">{t('forecast.dictSubtitle')}</p>
            </div>
          </div>

          <dl className="divide-y divide-sky-100">
            {Array.isArray(dictionaryItems) &&
              dictionaryItems.map((item) => (
                <div key={item.term} className="py-2.5 first:pt-0 last:pb-0">
                  <dt className="flex items-center gap-1.5 text-xs font-bold text-blue-700">
                    <Droplet className="w-3 h-3 fill-sky-300 text-sky-500 shrink-0" />
                    <span>{item.term}</span>
                  </dt>
                  <dd className="text-[11px] text-slate-600 leading-relaxed mt-0.5 ps-4">{item.desc}</dd>
                </div>
              ))}
          </dl>
        </aside>
      </div>
    </div>
  );
};
