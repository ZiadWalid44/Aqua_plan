import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Database,
  Droplet,
  Droplets,
  FileSpreadsheet,
  FlaskConical,
  Gauge,
  HardDrive,
  Server,
  ShieldCheck,
  Waves,
  WifiOff,
} from 'lucide-react';
import {
  getOverviewStats,
  getSystemHealth,
  HealthResponse,
  OverviewStatsResponse,
} from '../api/client';

export const DashboardPage: React.FC = () => {
  const { t } = useTranslation();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [stats, setStats] = useState<OverviewStatsResponse | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let mounted = true;
    Promise.all([getSystemHealth(), getOverviewStats().catch(() => null)])
      .then(([healthRes, statsRes]) => {
        if (mounted) {
          setHealth(healthRes);
          setStats(statsRes);
          setFailed(false);
        }
      })
      .catch(() => {
        if (mounted) {
          setFailed(true);
        }
      });
    return () => {
      mounted = false;
    };
  }, []);

  const storageAllWritable =
    health !== null &&
    Object.values(health.storage).every((bucket) => bucket.available && bucket.writable);

  const counts = stats?.counts ?? {
    ingested_datasets: 0,
    normalized_records: 0,
    regulatory_benchmarks: 0,
    assessed_samples: 0,
    assessment_reports: 0,
    forecast_runs: 0,
  };

  const pipelineStages = stats?.treatment_train_stages ?? [
    { id: 'intake', order: 1, status: 'monitored' },
    { id: 'coagulation', order: 2, status: 'ai_assisted' },
    { id: 'flocculation', order: 3, status: 'monitored' },
    { id: 'sedimentation', order: 4, status: 'monitored' },
    { id: 'filtration', order: 5, status: 'monitored' },
    { id: 'disinfection', order: 6, status: 'regulated' },
  ];

  const kpiCards = [
    {
      label: t('dashboard.kpiDatasets'),
      value: counts.ingested_datasets.toLocaleString(),
      icon: FileSpreadsheet,
      accent: 'from-sky-400 to-blue-500',
    },
    {
      label: t('dashboard.kpiMeasurements'),
      value: counts.normalized_records.toLocaleString(),
      icon: Waves,
      accent: 'from-cyan-400 to-sky-600',
    },
    {
      label: t('dashboard.kpiSamples'),
      value: counts.assessed_samples.toLocaleString(),
      icon: FlaskConical,
      accent: 'from-blue-500 to-indigo-600',
    },
    {
      label: t('dashboard.kpiForecasts'),
      value: counts.forecast_runs.toLocaleString(),
      icon: Droplets,
      accent: 'from-sky-500 to-cyan-600',
    },
    {
      label: t('dashboard.kpiBenchmarks'),
      value: counts.regulatory_benchmarks.toLocaleString(),
      icon: ShieldCheck,
      accent: 'from-teal-400 to-blue-600',
    },
    {
      label: t('dashboard.kpiLatestDose'),
      value: stats?.latest_forecast
        ? `${stats.latest_forecast.prediction_value.toFixed(1)}`
        : t('dashboard.noForecastYet'),
      icon: Gauge,
      accent: 'from-blue-400 to-sky-600',
    },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-7"
    >
      {/* Aquatic Hero Banner */}
      <div className="relative overflow-hidden rounded-3xl border border-sky-200 bg-gradient-to-r from-sky-600 via-blue-600 to-cyan-600 p-6 text-white shadow-lg shadow-blue-900/10">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div className="space-y-1.5 max-w-2xl">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-medium backdrop-blur-xs">
              <Droplets className="w-3.5 h-3.5" />
              <span>{t('dashboard.noticeTitle')}</span>
            </div>
            <h1 className="text-xl font-bold tracking-tight">{t('dashboard.heading')}</h1>
            <p className="text-xs sm:text-sm text-sky-100 leading-relaxed">{t('dashboard.noticeBody')}</p>
          </div>
          <div className="hidden md:flex items-center justify-center h-20 w-20 rounded-full rounded-tr-none -rotate-45 bg-white/15 border border-white/25 backdrop-blur-xs shrink-0">
            <Droplet className="w-9 h-9 rotate-45 text-white fill-white/30" />
          </div>
        </div>
      </div>

      {/* Live Plant Counters Grid (Real SQLite Persistence Metrics) */}
      <section className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
        {kpiCards.map((card) => {
          const IconComponent = card.icon;
          return (
            <div
              key={card.label}
              className="group relative overflow-hidden rounded-2xl rounded-tr-[2rem] border border-sky-200/90 bg-white p-4 shadow-xs hover:shadow-md hover:border-sky-300 transition-all"
            >
              <div className="flex items-center justify-between mb-3">
                <div
                  className={`h-9 w-9 rounded-full rounded-tr-none -rotate-45 bg-gradient-to-br ${card.accent} flex items-center justify-center text-white shadow-xs`}
                >
                  <IconComponent className="w-4 h-4 rotate-45" />
                </div>
                <Droplet className="w-3.5 h-3.5 text-sky-200 fill-sky-100 group-hover:text-sky-400 transition-colors" />
              </div>
              <div className="text-2xl font-bold text-slate-900 tracking-tight">{card.value}</div>
              <div className="text-xs font-medium text-slate-500 mt-1">{card.label}</div>
            </div>
          );
        })}
      </section>

      {/* Water Treatment Train & Pipeline Flow Schematic */}
      <section className="rounded-3xl border border-sky-200/90 bg-white p-6 shadow-xs space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Waves className="w-5 h-5 text-blue-600" />
              <span>{t('dashboard.pipelineHeading')}</span>
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">{t('dashboard.pipelineSubtitle')}</p>
          </div>
        </div>

        {/* Connected Water Pipeline Nodes */}
        <div className="relative pt-2">
          {/* Horizontal Pipe Line on Desktop */}
          <div
            aria-hidden="true"
            className="hidden lg:block absolute top-11 left-8 right-8 h-2.5 rounded-full bg-gradient-to-r from-sky-200 via-blue-300 to-cyan-200 border border-sky-300/70"
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-4 relative z-10">
            {pipelineStages.map((st) => {
              const isAi = st.status === 'ai_assisted';
              return (
                <div
                  key={st.id}
                  className={`flex flex-col items-center text-center rounded-2xl border p-4 transition-all ${
                    isAi
                      ? 'border-blue-400 bg-gradient-to-b from-sky-50 to-blue-50/80 shadow-sm'
                      : 'border-sky-100 bg-sky-50/40 hover:bg-white hover:border-sky-300'
                  }`}
                >
                  {/* Droplet Node Badge */}
                  <div
                    className={`h-11 w-11 rounded-full rounded-tr-none -rotate-45 flex items-center justify-center font-bold text-sm shadow-sm mb-3 ${
                      isAi
                        ? 'bg-gradient-to-br from-blue-600 to-cyan-500 text-white ring-4 ring-blue-100'
                        : 'bg-white text-blue-700 border-2 border-sky-300'
                    }`}
                  >
                    <span className="rotate-45">{st.order}</span>
                  </div>

                  <div className="text-xs font-bold text-slate-800 leading-snug">
                    {t(`dashboard.stage_${st.id}`)}
                  </div>

                  <span
                    className={`mt-2 inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                      isAi
                        ? 'bg-blue-600 text-white'
                        : 'bg-white text-sky-700 border border-sky-200'
                    }`}
                  >
                    <Droplet className="w-2.5 h-2.5 fill-current" />
                    {t(`dashboard.status_${st.status}`)}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Local Infrastructure Health Cards */}
      <section className="space-y-3">
        <h2 className="text-sm font-bold text-slate-800 flex items-center gap-2">
          <Activity className="w-4 h-4 text-blue-600" />
          <span>{t('dashboard.infraHeading')}</span>
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-2xl border border-sky-200/80 bg-white p-4 shadow-xs space-y-2.5">
            <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
              <span>{t('dashboard.apiCard')}</span>
              <Server className="w-4 h-4 text-blue-600" />
            </div>
            <div className="flex items-center gap-2 text-sm font-semibold">
              {!failed && health ? (
                <>
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  <span className="text-emerald-700">{t('dashboard.online')}</span>
                </>
              ) : (
                <>
                  <AlertCircle className="w-4 h-4 text-rose-600" />
                  <span className="text-rose-700">{t('dashboard.offline')}</span>
                </>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-sky-200/80 bg-white p-4 shadow-xs space-y-2.5">
            <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
              <span>{t('dashboard.dbCard')}</span>
              <Database className="w-4 h-4 text-blue-600" />
            </div>
            <div className="flex items-center gap-2 text-sm font-semibold">
              {health?.database_connected ? (
                <>
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  <span className="text-emerald-700">{t('dashboard.online')}</span>
                </>
              ) : (
                <>
                  <AlertCircle className="w-4 h-4 text-amber-600" />
                  <span className="text-amber-700">{t('dashboard.degraded')}</span>
                </>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-sky-200/80 bg-white p-4 shadow-xs space-y-2.5">
            <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
              <span>{t('dashboard.storageCard')}</span>
              <HardDrive className="w-4 h-4 text-blue-600" />
            </div>
            <div className="flex items-center gap-2 text-sm font-semibold">
              {storageAllWritable ? (
                <>
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  <span className="text-emerald-700">{t('dashboard.online')}</span>
                </>
              ) : (
                <>
                  <AlertCircle className="w-4 h-4 text-amber-600" />
                  <span className="text-amber-700">{t('dashboard.degraded')}</span>
                </>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-sky-200/80 bg-white p-4 shadow-xs space-y-2.5">
            <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
              <span>{t('dashboard.offlineCard')}</span>
              <WifiOff className="w-4 h-4 text-blue-600" />
            </div>
            <div className="text-sm font-semibold text-blue-800">{t('dashboard.offlineReady')}</div>
          </div>
        </div>
      </section>
    </motion.div>
  );
};
