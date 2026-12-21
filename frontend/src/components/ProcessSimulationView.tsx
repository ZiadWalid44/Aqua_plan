import React, { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Activity,
  Award,
  CheckCircle2,
  Coins,
  FlaskConical,
  Pause,
  Play,
  RotateCcw,
  Sliders,
  Sparkles,
  Waves,
  XCircle,
} from 'lucide-react';
import {
  ChemicalDosingBreakdown,
  CompareAlternativesResponse,
  CostBreakdown,
  SimulationAlternativeResult,
  compareSimulationAlternatives,
  optimizeSimulationOperation,
} from '../api/client';

type EnrichedAlternative = SimulationAlternativeResult & {
  chemical_dosing?: ChemicalDosingBreakdown;
  cost_breakdown?: CostBreakdown;
};

interface ShiftFrame {
  hourLabel: string;
  inflow: number;
  turbidity: number;
  tempC: number;
  ph: number;
  eventEn: string;
  eventAr: string;
}

// Offline 24-hour realistic turbidity surge & recovery telemetry profile
const SHIFT_24H_PROFILE: ShiftFrame[] = [
  { hourLabel: '00:00', inflow: 36000, turbidity: 18, tempC: 20.5, ph: 7.4, eventEn: 'Night Baseline', eventAr: 'تشغيل ليلي مستقر' },
  { hourLabel: '03:00', inflow: 35000, turbidity: 21, tempC: 20.0, ph: 7.4, eventEn: 'Normal Intake', eventAr: 'سحب طبيعي مستقر' },
  { hourLabel: '06:00', inflow: 44000, turbidity: 32, tempC: 21.0, ph: 7.3, eventEn: 'Morning Peak Demand', eventAr: 'ذروة السحب الصباحية' },
  { hourLabel: '09:00', inflow: 48000, turbidity: 54, tempC: 22.5, ph: 7.2, eventEn: 'Upstream Silt Wave', eventAr: 'بداية موجة طمي وعكارة' },
  { hourLabel: '12:00', inflow: 52000, turbidity: 86, tempC: 24.0, ph: 7.1, eventEn: 'Peak Turbidity Surge', eventAr: 'ذروة عاصفة العكارة (إنذار)' },
  { hourLabel: '15:00', inflow: 50000, turbidity: 98, tempC: 25.0, ph: 7.0, eventEn: 'Maximum Intake Load', eventAr: 'أقصى حمل عكارة على المأخذ' },
  { hourLabel: '18:00', inflow: 46000, turbidity: 64, tempC: 23.5, ph: 7.2, eventEn: 'Receding Turbidity', eventAr: 'انحسار تدريجي للعكارة' },
  { hourLabel: '21:00', inflow: 41000, turbidity: 35, tempC: 22.0, ph: 7.3, eventEn: 'Evening Stabilization', eventAr: 'استقرار مسائي' },
  { hourLabel: '23:59', inflow: 37000, turbidity: 22, tempC: 21.0, ph: 7.4, eventEn: 'Shift Handover Normal', eventAr: 'تسليم الوردية بحالة طبيعية' },
];

export const ProcessSimulationView: React.FC = () => {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [searchParams, setSearchParams] = useSearchParams();

  const linkedIncidentRef = searchParams.get('incidentRef');
  const linkedVillage = searchParams.get('village');
  const linkedLabTurbidity = searchParams.get('labTurbidity');
  const initialTurb = Number(searchParams.get('turbidity')) || 28;
  const initialPh = Number(searchParams.get('ph')) || 7.4;

  const [inflow, setInflow] = useState(42000);
  const [rawTurbidity, setRawTurbidity] = useState(Math.min(120, Math.max(5, initialTurb)));
  const [tempC, setTempC] = useState(22);
  const [ph, setPh] = useState(Math.min(8.8, Math.max(6.2, initialPh)));
  const [customDose, setCustomDose] = useState(26);

  const [loading, setLoading] = useState(false);
  const [optimizing, setOptimizing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [optNotice, setOptNotice] = useState<string | null>(null);
  const [result, setResult] = useState<CompareAlternativesResponse | null>(null);

  // Live 24h SCADA Replay State
  const [replayActive, setReplayActive] = useState(false);
  const [replayIndex, setReplayIndex] = useState(0);
  const replayBusyRef = useRef(false);

  const runSimulation = async (
    overrides?: { inflow?: number; rawTurbidity?: number; tempC?: number; ph?: number; dose?: number },
  ) => {
    const q = overrides?.inflow ?? inflow;
    const turb = overrides?.rawTurbidity ?? rawTurbidity;
    const temp = overrides?.tempC ?? tempC;
    const curPh = overrides?.ph ?? ph;
    const targetDose = overrides?.dose ?? customDose;

    setLoading(true);
    setErrorMsg(null);
    try {
      const lowDose = Math.max(5, Math.round(targetDose * 0.6));
      const highDose = Math.min(180, Math.round(targetDose * 1.45));

      const data = await compareSimulationAlternatives([
        {
          scenario_id: 'eco_low',
          label: isAr ? `بديل اقتصادي (${lowDose} مجم/لتر)` : `Economy Dose (${lowDose} mg/L)`,
          inflow_m3_day: q,
          raw_turbidity_ntu: turb,
          temperature_c: temp,
          ph: curPh,
          coagulant_dose_mg_l: lowDose,
        },
        {
          scenario_id: 'custom_target',
          label: isAr ? `جرعة المشغّل (${targetDose} مجم/لتر)` : `Operator Target (${targetDose} mg/L)`,
          inflow_m3_day: q,
          raw_turbidity_ntu: turb,
          temperature_c: temp,
          ph: curPh,
          coagulant_dose_mg_l: targetDose,
        },
        {
          scenario_id: 'high_buffer',
          label: isAr ? `هامش أمان عالي (${highDose} مجم/لتر)` : `High-Safety Buffer (${highDose} mg/L)`,
          inflow_m3_day: q,
          raw_turbidity_ntu: turb,
          temperature_c: temp,
          ph: curPh,
          coagulant_dose_mg_l: highDose,
        },
      ]);
      setResult(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Simulation failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleAutoOptimize = async (
    overrides?: { inflow?: number; rawTurbidity?: number; tempC?: number; ph?: number },
  ) => {
    const q = overrides?.inflow ?? inflow;
    const turb = overrides?.rawTurbidity ?? rawTurbidity;
    const temp = overrides?.tempC ?? tempC;
    const curPh = overrides?.ph ?? ph;

    setOptimizing(true);
    setErrorMsg(null);
    try {
      const opt = await optimizeSimulationOperation({
        inflow_m3_day: q,
        raw_turbidity_ntu: turb,
        temperature_c: temp,
        ph: curPh,
        target_filtered_turbidity_ntu: 0.85,
      });
      const optDose = Math.round(opt.optimal_scenario.inputs.coagulant_dose_mg_l);
      const unitCost = opt.optimal_scenario.cost_breakdown?.cost_per_m3_egp ?? 0;
      setCustomDose(optDose);
      setOptNotice(
        isAr
          ? `أقل تكلفة مطابقة للقرار 182/2025: جرعة الشبّة (كبريتات الألومنيوم) ${optDose} مجم/لتر بتكلفة ${unitCost.toFixed(3)} ج.م/م³`
          : `Lowest Decree 182/2025 compliant OPEX: ${optDose} mg/L coagulant at ${unitCost.toFixed(3)} EGP/m³`,
      );
      await runSimulation({ inflow: q, rawTurbidity: turb, tempC: temp, ph: curPh, dose: optDose });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Optimization failed.');
    } finally {
      setOptimizing(false);
    }
  };

  useEffect(() => {
    if (linkedIncidentRef) {
      void handleAutoOptimize({ inflow, rawTurbidity, tempC, ph });
    } else {
      void runSimulation();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Live 24h SCADA Replay Ticker
  useEffect(() => {
    if (!replayActive) return;

    const applyFrame = async (idx: number) => {
      if (replayBusyRef.current) return;
      replayBusyRef.current = true;
      const frame = SHIFT_24H_PROFILE[idx];
      setInflow(frame.inflow);
      setRawTurbidity(frame.turbidity);
      setTempC(frame.tempC);
      setPh(frame.ph);
      try {
        await handleAutoOptimize({
          inflow: frame.inflow,
          rawTurbidity: frame.turbidity,
          tempC: frame.tempC,
          ph: frame.ph,
        });
      } finally {
        replayBusyRef.current = false;
      }
    };

    void applyFrame(replayIndex);

    const timer = window.setInterval(() => {
      setReplayIndex((prev) => {
        if (prev >= SHIFT_24H_PROFILE.length - 1) {
          setReplayActive(false);
          return prev;
        }
        return prev + 1;
      });
    }, 2400);

    return () => window.clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [replayActive, replayIndex]);

  const currentFrame = SHIFT_24H_PROFILE[replayIndex];

  return (
    <div className="space-y-6" data-testid="process-simulation-view">
      {linkedIncidentRef && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-300 bg-emerald-50 px-4 py-3 text-xs text-emerald-900 shadow-xs">
          <div className="flex flex-wrap items-center gap-2 font-semibold">
            <span className="px-2.5 py-0.5 rounded-full bg-emerald-600 text-white font-mono text-[11px]">
              {linkedIncidentRef}
            </span>
            <span>
              {isAr
                ? `وضع الاستجابة الهندسية للحادث (${linkedVillage ?? ''}) — تم ضبط العكارة وتشغيل التحسين تلقائياً`
                : `Incident Engineering Response (${linkedVillage ?? ''}) — Turbidity loaded & OPEX auto-optimized`}
            </span>
            {linkedLabTurbidity && (
              <span className="font-mono text-emerald-700">
                ({isAr ? 'قراءة المعمل:' : 'Lab reading:'} {linkedLabTurbidity} NTU)
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={() => setSearchParams({})}
            className="text-emerald-700 hover:underline font-bold"
          >
            {isAr ? 'إلغاء الربط' : 'Clear Link'}
          </button>
        </div>
      )}
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-full rounded-tr-none -rotate-45 bg-gradient-to-br from-sky-400 to-blue-600 flex items-center justify-center text-white shadow-sm">
            <FlaskConical className="w-5 h-5 rotate-45" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-900">{t('sim.heading')}</h1>
            <p className="text-xs text-slate-500 mt-0.5">{t('sim.subheading')}</p>
          </div>
        </div>

        {/* Live 24h SCADA Shift Replay Controls */}
        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-blue-200 bg-white px-3.5 py-2 shadow-xs">
          <div className="flex items-center gap-1.5 text-xs font-bold text-blue-900">
            <Activity className={`w-4 h-4 ${replayActive ? 'text-rose-500 animate-pulse' : 'text-blue-600'}`} />
            <span>{isAr ? 'وردية 24 ساعة (SCADA):' : '24h SCADA Replay:'}</span>
            <span className="font-mono text-blue-700">{currentFrame.hourLabel}</span>
          </div>

          <button
            type="button"
            onClick={() => {
              if (!replayActive && replayIndex >= SHIFT_24H_PROFILE.length - 1) {
                setReplayIndex(0);
              }
              setReplayActive((v) => !v);
            }}
            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold text-white transition-all ${
              replayActive ? 'bg-rose-600 hover:bg-rose-700' : 'bg-blue-600 hover:bg-blue-700'
            }`}
          >
            {replayActive ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            <span>{replayActive ? (isAr ? 'إيقاف' : 'Pause') : (isAr ? 'تشغيل لايف' : 'Play Storm')}</span>
          </button>

          <button
            type="button"
            onClick={() => {
              setReplayActive(false);
              setReplayIndex(0);
            }}
            className="p-1.5 rounded-full border border-sky-200 text-slate-600 hover:bg-sky-50"
            title={isAr ? 'إعادة من البداية' : 'Reset Shift'}
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Live 24h Telemetry Progress Strip */}
      <div className="rounded-2xl border border-sky-200 bg-gradient-to-r from-sky-50 via-white to-blue-50 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="text-xs font-semibold text-slate-700">
          <span className="text-blue-700 font-mono me-2">[{currentFrame.hourLabel}]</span>
          <span>{isAr ? currentFrame.eventAr : currentFrame.eventEn}</span>
        </div>
        <div className="flex items-center gap-1.5">
          {SHIFT_24H_PROFILE.map((f, idx) => (
            <button
              key={f.hourLabel}
              type="button"
              onClick={() => {
                setReplayActive(false);
                setReplayIndex(idx);
                setInflow(f.inflow);
                setRawTurbidity(f.turbidity);
                setTempC(f.tempC);
                setPh(f.ph);
                void handleAutoOptimize({ inflow: f.inflow, rawTurbidity: f.turbidity, tempC: f.tempC, ph: f.ph });
              }}
              className={`h-2.5 rounded-full transition-all ${
                idx === replayIndex
                  ? 'w-7 bg-blue-600'
                  : idx < replayIndex
                  ? 'w-3 bg-sky-400'
                  : 'w-3 bg-sky-200 hover:bg-sky-300'
              }`}
              title={`${f.hourLabel} — ${f.turbidity} NTU`}
            />
          ))}
        </div>
      </div>

      {/* Interactive Sliders + Auto-Optimize */}
      <div className="rounded-3xl border border-sky-200/90 bg-white p-6 shadow-xs space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-3.5 space-y-2">
            <div className="flex justify-between text-xs font-semibold text-slate-700">
              <span>{t('sim.inflowLabel')}</span>
              <span className="text-blue-700 font-mono">{inflow.toLocaleString()}</span>
            </div>
            <input type="range" min={15000} max={80000} step={1000} value={inflow} onChange={(e) => setInflow(Number(e.target.value))} className="w-full accent-blue-600" />
          </div>

          <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-3.5 space-y-2">
            <div className="flex justify-between text-xs font-semibold text-slate-700">
              <span>{t('sim.turbidityLabel')}</span>
              <span className="text-blue-700 font-mono">{rawTurbidity} NTU</span>
            </div>
            <input type="range" min={5} max={120} step={1} value={rawTurbidity} onChange={(e) => setRawTurbidity(Number(e.target.value))} className="w-full accent-blue-600" />
          </div>

          <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-3.5 space-y-2">
            <div className="flex justify-between text-xs font-semibold text-slate-700">
              <span>{t('sim.tempLabel')}</span>
              <span className="text-blue-700 font-mono">{tempC}°C</span>
            </div>
            <input type="range" min={8} max={36} step={0.5} value={tempC} onChange={(e) => setTempC(Number(e.target.value))} className="w-full accent-blue-600" />
          </div>

          <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-3.5 space-y-2">
            <div className="flex justify-between text-xs font-semibold text-slate-700">
              <span>{t('sim.phLabel')}</span>
              <span className="text-blue-700 font-mono">{ph.toFixed(1)}</span>
            </div>
            <input type="range" min={6.2} max={8.8} step={0.1} value={ph} onChange={(e) => setPh(Number(e.target.value))} className="w-full accent-blue-600" />
          </div>

          <div className="rounded-2xl border border-blue-200 bg-blue-50/70 p-3.5 space-y-2">
            <div className="flex justify-between text-xs font-bold text-blue-900">
              <span>{t('sim.customDoseLabel')}</span>
              <span className="text-blue-700 font-mono">{customDose} mg/L</span>
            </div>
            <input type="range" min={4} max={110} step={1} value={customDose} onChange={(e) => setCustomDose(Number(e.target.value))} className="w-full accent-blue-600" />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              disabled={loading}
              onClick={() => void runSimulation()}
              data-testid="run-simulation-btn"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 text-sm font-semibold text-white shadow-md shadow-blue-500/20 transition-all disabled:opacity-60"
            >
              <Sliders className="w-4 h-4" />
              <span>{loading ? t('sim.runningBtn') : t('sim.runBtn')}</span>
            </button>

            <button
              type="button"
              disabled={optimizing}
              onClick={() => void handleAutoOptimize()}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full border border-emerald-300 bg-emerald-50 hover:bg-emerald-100 text-sm font-semibold text-emerald-800 transition-all disabled:opacity-60"
            >
              <Sparkles className="w-4 h-4 text-emerald-600" />
              <span>
                {optimizing
                  ? isAr ? 'جارٍ حساب أقل تكلفة...' : 'Optimizing OPEX...'
                  : isAr ? 'تحسين التكلفة تلقائياً (Optimizer)' : 'Auto-Optimize OPEX'}
              </span>
            </button>
          </div>

          {optNotice && (
            <span className="text-xs font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 px-3 py-1.5 rounded-full">
              {optNotice}
            </span>
          )}
          {errorMsg && <span className="text-xs text-rose-600 font-semibold">{errorMsg}</span>}
        </div>
      </div>

      {/* 3-Alternative Comparison Cards with Multi-Chemical Dosing & EGP Cost */}
      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5" data-testid="simulation-alternatives-grid">
          {(result.alternatives as EnrichedAlternative[]).map((alt) => {
            const isRecommended = alt.scenario_id === result.recommended_scenario_id;
            const compliant = alt.evaluation.compliant_decree_182_2025;
            const settledBarPct = Math.min(100, Math.max(6, (alt.process_outcomes.settled_turbidity_ntu / alt.inputs.raw_turbidity_ntu) * 100));
            const filteredBarPct = Math.min(100, Math.max(3, (alt.process_outcomes.filtered_turbidity_ntu / alt.inputs.raw_turbidity_ntu) * 100));

            return (
              <div
                key={alt.scenario_id}
                className={`rounded-3xl rounded-tr-[2.5rem] border p-5 space-y-4 transition-all ${
                  isRecommended
                    ? 'border-blue-400 bg-gradient-to-b from-white to-sky-50/90 shadow-md ring-2 ring-blue-100'
                    : 'border-sky-200/90 bg-white shadow-xs'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    {isRecommended && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-blue-600 px-2.5 py-0.5 text-[11px] font-semibold text-white mb-1.5">
                        <Award className="w-3 h-3" />
                        {t('sim.recommendedBadge')}
                      </span>
                    )}
                    <h2 className="text-sm font-bold text-slate-900">{alt.label}</h2>
                  </div>

                  <div className="text-right">
                    <div className="text-[11px] text-slate-400">{t('sim.scoreLabel')}</div>
                    <div className="text-lg font-bold text-blue-700">{alt.evaluation.engineering_score}</div>
                  </div>
                </div>

                <div
                  className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold ${
                    compliant ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-rose-50 text-rose-700 border border-rose-200'
                  }`}
                >
                  {compliant ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <XCircle className="w-4 h-4 shrink-0" />}
                  <span>{compliant ? t('sim.compliantBadge') : t('sim.nonCompliantBadge')}</span>
                </div>

                {alt.cost_breakdown && (
                  <div className="rounded-2xl border border-blue-200 bg-blue-50/60 p-3 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Coins className="w-4 h-4 text-blue-700" />
                      <div>
                        <div className="text-[10px] font-semibold text-slate-500">{isAr ? 'تكلفة المتر المكعب' : 'Unit OPEX'}</div>
                        <div className="text-sm font-bold text-blue-900 font-mono">
                          {alt.cost_breakdown.cost_per_m3_egp.toFixed(3)} {isAr ? 'ج.م/م³' : 'EGP/m³'}
                        </div>
                      </div>
                    </div>
                    <div className="text-end">
                      <div className="text-[10px] font-semibold text-slate-500">{isAr ? 'التكلفة اليومية' : 'Daily OPEX'}</div>
                      <div className="text-xs font-bold text-slate-800 font-mono">
                        {alt.cost_breakdown.total_opex_egp_day.toLocaleString()} EGP
                      </div>
                    </div>
                  </div>
                )}

                {alt.chemical_dosing && (
                  <div className="rounded-2xl border border-sky-100 bg-white p-3 space-y-1.5 text-[11px]">
                    <div className="font-bold text-slate-700 mb-1">
                      {isAr ? 'تفصيل الجرعات الكيميائية (مجم/لتر | كجم/يوم)' : 'Chemical Recipe (mg/L | kg/day)'}
                    </div>
                    <div className="flex justify-between text-slate-600">
                      <span>{isAr ? 'كبريتات الألومنيوم (الشبّة)' : alt.chemical_dosing.coagulant.name}</span>
                      <span className="font-mono font-semibold text-slate-800">
                        {alt.chemical_dosing.coagulant.dose_mg_l} | {alt.chemical_dosing.coagulant.kg_day} kg
                      </span>
                    </div>
                    <div className="flex justify-between text-slate-600">
                      <span>{isAr ? 'مساعد تنديف (بوليمر)' : alt.chemical_dosing.polymer.name}</span>
                      <span className="font-mono font-semibold text-slate-800">
                        {alt.chemical_dosing.polymer.dose_mg_l} | {alt.chemical_dosing.polymer.kg_day} kg
                      </span>
                    </div>
                    <div className="flex justify-between text-slate-600">
                      <span>{isAr ? 'ضبط pH' : alt.chemical_dosing.ph_adjuster.name}</span>
                      <span className="font-mono font-semibold text-slate-800">
                        {alt.chemical_dosing.ph_adjuster.dose_mg_l} | {alt.chemical_dosing.ph_adjuster.kg_day} kg
                      </span>
                    </div>
                    <div className="flex justify-between text-slate-600">
                      <span>{isAr ? 'الكلور (مبدئي + نهائي)' : alt.chemical_dosing.chlorination.name}</span>
                      <span className="font-mono font-semibold text-blue-800">
                        {alt.chemical_dosing.chlorination.total_dose_mg_l} (Res: {alt.chemical_dosing.chlorination.free_residual_mg_l})
                      </span>
                    </div>
                  </div>
                )}

                <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-3 space-y-1.5 text-[11px]">
                  <div className="font-semibold text-slate-600 flex items-center gap-1.5">
                    <Waves className="w-3.5 h-3.5 text-blue-600" />
                    <span>{t('sim.stageProfileTitle')}</span>
                  </div>
                  <div className="flex justify-between text-slate-600">
                    <span>{t('sim.settledTurb')}</span>
                    <span className="font-mono font-semibold">{alt.process_outcomes.settled_turbidity_ntu.toFixed(2)} NTU</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-sky-100 overflow-hidden">
                    <div className="h-full bg-sky-500 rounded-full" style={{ width: `${settledBarPct}%` }} />
                  </div>
                  <div className="flex justify-between text-slate-800 font-semibold pt-1">
                    <span>{t('sim.filteredTurb')}</span>
                    <span className="font-mono text-blue-700">{alt.process_outcomes.filtered_turbidity_ntu.toFixed(3)} NTU</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-sky-100 overflow-hidden">
                    <div className={`h-full rounded-full ${compliant ? 'bg-emerald-500' : 'bg-rose-500'}`} style={{ width: `${filteredBarPct}%` }} />
                  </div>
                </div>

                {alt.evaluation.engineering_flags.length > 0 && (
                  <ul className="space-y-1 text-[11px] text-amber-800 bg-amber-50/80 border border-amber-200 rounded-xl p-2.5 list-disc list-inside">
                    {alt.evaluation.engineering_flags.map((f, idx) => (
                      <li key={idx}>{f}</li>
                    ))}
                  </ul>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};


