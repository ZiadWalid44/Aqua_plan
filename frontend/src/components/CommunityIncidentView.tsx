import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Activity,
  BarChart3,
  CheckCircle2,
  ClipboardList,
  Clock,
  FileText,
  FlaskConical,
  MessageSquareWarning,
  Printer,
  Radio,
} from 'lucide-react';
import {
  CommunityComplaintRecord,
  CommunityDashboardResponse,
  CommunityIncidentDetail,
  CreateComplaintResponse,
  IncidentLabTestRecord,
  createConfirmedIncident,
  getCommunityDashboard,
  getLabSchedule,
  listCommunityComplaints,
  listCommunityIncidents,
  submitCommunityComplaint,
  updateIncidentLinks,
  updateIncidentStatus,
  updateLabTest,
} from '../api/client';

type TabKey = 'overview' | 'submit' | 'incidents' | 'schedule';

const CATEGORIES = [
  { value: 'discoloration', labelEn: 'Water discoloration', labelAr: 'تغير لون المياه' },
  { value: 'odor', labelEn: 'Unusual odor', labelAr: 'رائحة غير معتادة' },
  { value: 'taste', labelEn: 'Unusual taste', labelAr: 'طعم غير معتاد' },
  { value: 'turbidity', labelEn: 'Visible turbidity', labelAr: 'عكارة مرئية' },
  { value: 'contamination', labelEn: 'Suspected contamination', labelAr: 'اشتباه تلوث' },
  { value: 'interruption_pressure', labelEn: 'Water interruption / low pressure', labelAr: 'انقطاع أو ضعف ضغط المياه' },
  { value: 'other', labelEn: 'Other', labelAr: 'أخرى' },
];

const INCIDENT_STATUSES = [
  'New',
  'Under Review',
  'Laboratory Tests Requested',
  'Awaiting Results',
  'Engineering Assessment',
  'Resolved',
  'Closed',
];

export const CommunityIncidentView: React.FC = () => {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState<TabKey>('overview');
  const [dashboard, setDashboard] = useState<CommunityDashboardResponse | null>(null);
  const [openComplaints, setOpenComplaints] = useState<CommunityComplaintRecord[]>([]);
  const [selectedComplaintIds, setSelectedComplaintIds] = useState<number[]>([]);
  const [villageFilter, setVillageFilter] = useState<string | null>(null);
  const [incidents, setIncidents] = useState<CommunityIncidentDetail[]>([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState<number | null>(null);
  const [labSchedule, setLabSchedule] = useState<IncidentLabTestRecord[]>([]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  // Complaint Form State
  const [villageCode, setVillageCode] = useState('zone_a');
  const [category, setCategory] = useState('discoloration');
  const [households, setHouseholds] = useState('');
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [lastReceipt, setLastReceipt] = useState<CreateComplaintResponse | null>(null);

  // Selected Incident Editable State
  const [nextStatus, setNextStatus] = useState('Engineering Assessment');
  const [statusNote, setStatusNote] = useState('');
  const [engineerApproval, setEngineerApproval] = useState('');
  const [linkAssessment, setLinkAssessment] = useState('');
  const [linkSimulation, setLinkSimulation] = useState('');
  const [linkForecast, setLinkForecast] = useState('');
  const [engNotes, setEngNotes] = useState('');

  // Inline Lab Test Editing State
  const [labEdits, setLabEdits] = useState<
    Record<number, { status: string; result_value: string; result_unit: string; engineer_decision: string; responsible_person: string }>
  >({});

  const refreshAll = async () => {
    try {
      const [dash, openList, incList, sched] = await Promise.all([
        getCommunityDashboard(),
        listCommunityComplaints(true),
        listCommunityIncidents(),
        getLabSchedule(),
      ]);
      setDashboard(dash);
      setOpenComplaints(openList);
      setIncidents(incList);
      setLabSchedule(sched);
      if (incList.length > 0 && selectedIncidentId === null) {
        setSelectedIncidentId(incList[0].id);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to load network operations data.');
    }
  };

  useEffect(() => {
    void refreshAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const selectedIncident = incidents.find((i) => i.id === selectedIncidentId) ?? incidents[0] ?? null;

  useEffect(() => {
    if (selectedIncident) {
      setNextStatus(selectedIncident.status);
      setEngineerApproval(selectedIncident.engineer_approval ?? '');
      setLinkAssessment(selectedIncident.linked_assessment_ref ?? '');
      setLinkSimulation(selectedIncident.linked_simulation_scenario ?? '');
      setLinkForecast(selectedIncident.linked_forecast_ref ?? '');
      setEngNotes(selectedIncident.engineering_notes ?? '');
      const initialEdits: Record<number, { status: string; result_value: string; result_unit: string; engineer_decision: string; responsible_person: string }> = {};
      for (const test of selectedIncident.lab_tests) {
        initialEdits[test.id] = {
          status: test.status,
          result_value: test.result_value ?? '',
          result_unit: test.result_unit ?? '',
          engineer_decision: test.engineer_decision,
          responsible_person: test.responsible_person ?? '',
        };
      }
      setLabEdits(initialEdits);
    }
  }, [selectedIncident?.id, selectedIncident?.updated_at]);

  const handleSubmitComplaint = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    setInfoMsg(null);
    try {
      const res = await submitCommunityComplaint({
        village_code: villageCode,
        category,
        description,
        affected_households: households ? Number(households) : undefined,
      });
      setLastReceipt(res);
      setDescription('');
      setHouseholds('');
      setInfoMsg(isAr ? `تم تسجيل البلاغ بنجاح برقم مرجعي ${res.complaint.complaint_ref}` : `Report logged successfully: ${res.complaint.complaint_ref}`);
      await refreshAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Complaint submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmIncident = async (complaintIds: number[]) => {
    if (complaintIds.length === 0) return;
    setErrorMsg(null);
    setInfoMsg(null);
    try {
      const created = await createConfirmedIncident({
        complaint_ids: complaintIds,
        reviewer_note: 'Confirmed by operations engineer.',
      });
      setLastReceipt(null);
      setSelectedComplaintIds([]);
      setSelectedIncidentId(created.id);
      setActiveTab('incidents');
      setInfoMsg(isAr ? `تم فتح الحادث ${created.incident_ref} وتوليد خطة الفحص.` : `Incident ${created.incident_ref} opened with sampling plan.`);
      await refreshAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Could not create incident.');
    }
  };

  const handleOpenInSimulator = (inc: CommunityIncidentDetail) => {
    let measuredTurb: number | null = null;
    let measuredPh: number | null = null;

    for (const test of inc.lab_tests) {
      if (!test.result_value) continue;
      const num = Number.parseFloat(test.result_value);
      if (Number.isNaN(num)) continue;
      const nameLower = `${test.test_name} ${test.result_unit ?? ''}`.toLowerCase();
      if (measuredTurb === null && (nameLower.includes('turbid') || nameLower.includes('ntu'))) {
        measuredTurb = num;
      }
      if (measuredPh === null && nameLower.includes('ph') && num >= 4 && num <= 11) {
        measuredPh = num;
      }
    }

    // Map lab reading to raw-water simulation stress level (clamped to slider range 5..120 NTU)
    const simTurbidity =
      measuredTurb !== null
        ? Math.min(120, Math.max(5, Math.round(measuredTurb < 5 ? measuredTurb * 12 : measuredTurb)))
        : 45;
    const simPh = measuredPh !== null ? Math.min(8.8, Math.max(6.2, Number(measuredPh.toFixed(1)))) : 7.4;

    const params = new URLSearchParams({
      incidentRef: inc.incident_ref,
      village: inc.village_label,
      turbidity: String(simTurbidity),
      ph: String(simPh),
    });
    if (measuredTurb !== null) {
      params.set('labTurbidity', String(measuredTurb));
    }
    navigate(`/simulation?${params.toString()}`);
  };

  const toggleComplaintSelection = (id: number) => {
    setSelectedComplaintIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleStatusUpdate = async () => {
    if (!selectedIncident) return;
    setErrorMsg(null);
    try {
      await updateIncidentStatus(selectedIncident.id, {
        status: nextStatus,
        note: statusNote || undefined,
        engineer_approval: engineerApproval.trim() || undefined,
      });
      setStatusNote('');
      setInfoMsg(isAr ? 'تم تحديث حالة الحادث.' : 'Incident status updated.');
      await refreshAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Status transition failed.');
    }
  };

  const handleSaveLinks = async () => {
    if (!selectedIncident) return;
    setErrorMsg(null);
    try {
      await updateIncidentLinks(selectedIncident.id, {
        linked_assessment_ref: linkAssessment || undefined,
        linked_simulation_scenario: linkSimulation || undefined,
        linked_forecast_ref: linkForecast || undefined,
        engineering_notes: engNotes || undefined,
      });
      setInfoMsg(isAr ? 'تم حفظ الروابط الهندسية.' : 'Engineering links saved.');
      await refreshAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to save links.');
    }
  };

  const handleSaveLabTest = async (testId: number) => {
    const edit = labEdits[testId];
    if (!edit) return;
    setErrorMsg(null);
    try {
      await updateLabTest(testId, {
        status: edit.status,
        scheduled_for: new Date().toISOString(),
        result_value: edit.result_value || undefined,
        result_unit: edit.result_unit || undefined,
        engineer_decision: edit.engineer_decision,
        responsible_person: edit.responsible_person || undefined,
      });
      setInfoMsg(isAr ? 'تم حفظ نتيجة وتحديث التحليل.' : 'Laboratory test updated.');
      await refreshAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to update lab test.');
    }
  };

  const visibleOpenComplaints = villageFilter
    ? openComplaints.filter((c) => c.village_code === villageFilter)
    : openComplaints;

  const categoryEntries = dashboard ? Object.entries(dashboard.distribution_by_category) : [];
  const maxCategoryCount = Math.max(1, ...categoryEntries.map(([, cnt]) => cnt));

  return (
    <div className="space-y-6" data-testid="community-incident-view">
      {/* Header & Sub-Navigation */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-full rounded-tr-none -rotate-45 bg-gradient-to-br from-sky-400 to-blue-600 flex items-center justify-center text-white shadow-sm">
            <MessageSquareWarning className="w-5 h-5 rotate-45" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-900">{t('community.heading')}</h1>
            <p className="text-xs text-slate-500">{t('community.stationLabel')}</p>
          </div>
        </div>

        <div className="flex flex-wrap gap-1.5 bg-white p-1.5 rounded-full border border-sky-200 shadow-xs">
          {(
            [
              ['overview', t('community.tabOverview')],
              ['submit', t('community.tabSubmit')],
              ['incidents', t('community.tabIncidents')],
              ['schedule', t('community.tabSchedule')],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setActiveTab(key)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition-all ${
                activeTab === key
                  ? 'bg-gradient-to-r from-sky-500 to-blue-600 text-white shadow-xs'
                  : 'text-slate-600 hover:bg-sky-50 hover:text-blue-700'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-semibold text-rose-700">
          {errorMsg}
        </div>
      )}
      {infoMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-700">
          {infoMsg}
        </div>
      )}

      {/* TAB 1: OPERATIONS COMMAND, INTERACTIVE SVG NETWORK & OPEN REPORTS QUEUE */}
      {activeTab === 'overview' && dashboard && (
        <div className="space-y-6">
          {/* KPI Row */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
            {[
              [t('community.kpiTotal'), dashboard.metrics.total_complaints, 'text-blue-900'],
              [t('community.kpiOpen'), dashboard.metrics.open_complaints, 'text-sky-700'],
              [t('community.kpiActiveInc'), dashboard.metrics.active_incidents, 'text-amber-700'],
              [t('community.kpiHighPrio'), dashboard.metrics.high_priority_incidents, 'text-rose-600'],
              [t('community.kpiPendingLab'), dashboard.metrics.pending_lab_tests, 'text-indigo-700'],
              [t('community.kpiResolved'), dashboard.metrics.resolved_incidents, 'text-emerald-700'],
            ].map(([label, val, colorCls]) => (
              <div key={String(label)} className="rounded-2xl border border-sky-200 bg-white p-4 shadow-xs">
                <div className={`text-2xl font-bold ${colorCls}`}>{val}</div>
                <div className="text-xs font-medium text-slate-500 mt-1">{label}</div>
              </div>
            ))}
          </div>

          {/* Interactive SVG Network Topology + Category Breakdown */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-8 rounded-3xl border border-sky-200 bg-white p-5 shadow-xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <Radio className="w-4 h-4 text-blue-600" />
                  <span>{t('community.schematicTitle')}</span>
                </h2>
                {villageFilter && (
                  <button
                    type="button"
                    onClick={() => setVillageFilter(null)}
                    className="text-xs font-semibold text-blue-600 hover:underline"
                  >
                    {isAr ? 'إظهار كل القرى' : 'Show All Zones'}
                  </button>
                )}
              </div>

              {/* Animated SVG Water Distribution Topology */}
              <div className="rounded-2xl bg-gradient-to-b from-sky-50/80 to-white border border-sky-100 p-3 overflow-x-auto">
                <svg viewBox="0 0 760 250" className="w-full h-auto min-w-[540px]" role="img" aria-label="Distribution Network Topology">
                  <defs>
                    <linearGradient id="stationGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stopColor="#0ea5e9" />
                      <stop offset="100%" stopColor="#1d4ed8" />
                    </linearGradient>
                  </defs>

                  {/* Animated Flow Pipes from Central Station (380, 56) to 3 Villages */}
                  {[
                    { x: 130, v: dashboard.schematic_villages[0] },
                    { x: 380, v: dashboard.schematic_villages[1] },
                    { x: 630, v: dashboard.schematic_villages[2] },
                  ].map(({ x, v }) => {
                    const strokeColor =
                      v?.indicator === 'alert' ? '#e11d48' : v?.indicator === 'watch' ? '#d97706' : '#0284c7';
                    return (
                      <g key={x}>
                        <path
                          d={`M 380 76 C 380 122, ${x} 112, ${x} 152`}
                          fill="none"
                          stroke="#e0f2fe"
                          strokeWidth="10"
                          strokeLinecap="round"
                        />
                        <path
                          d={`M 380 76 C 380 122, ${x} 112, ${x} 152`}
                          fill="none"
                          stroke={strokeColor}
                          strokeWidth="3.5"
                          strokeLinecap="round"
                          className="aqua-flow-pipe"
                        />
                      </g>
                    );
                  })}

                  {/* Central Treatment Station Node */}
                  <rect x="245" y="16" width="270" height="60" rx="16" fill="url(#stationGrad)" />
                  <text x="380" y="42" textAnchor="middle" fill="#ffffff" fontSize="13" fontWeight="700">
                    {isAr ? 'محطة مياه الشرقية الرئيسية' : 'Sharqia Central Treatment Plant'}
                  </text>
                  <text x="380" y="61" textAnchor="middle" fill="#bae6fd" fontSize="10.5">
                    {isAr ? 'ضخ رئيسي • مراقبة لحظية' : 'Main Pumping Header • Active Telemetry'}
                  </text>

                  {/* 3 Clickable Village Zone Nodes */}
                  {dashboard.schematic_villages.map((v, idx) => {
                    const cx = idx === 0 ? 130 : idx === 1 ? 380 : 630;
                    const isSelected = villageFilter === v.code;
                    const badgeFill =
                      v.indicator === 'alert' ? '#ffe4e6' : v.indicator === 'watch' ? '#fef3c7' : '#dcfce7';
                    const badgeText =
                      v.indicator === 'alert' ? '#be123c' : v.indicator === 'watch' ? '#b45309' : '#15803d';
                    return (
                      <g
                        key={v.code}
                        onClick={() => setVillageFilter(isSelected ? null : v.code)}
                        className="cursor-pointer"
                      >
                        <rect
                          x={cx - 108}
                          y="152"
                          width="216"
                          height="84"
                          rx="16"
                          fill="#ffffff"
                          stroke={isSelected ? '#2563eb' : '#bae6fd'}
                          strokeWidth={isSelected ? '3' : '1.5'}
                        />
                        <text x={cx} y="176" textAnchor="middle" fill="#0f172a" fontSize="12" fontWeight="700">
                          {isAr ? v.name_ar.split('–')[0].trim() : v.name_en.split('–')[0].trim()}
                        </text>
                        <rect x={cx - 34} y="185" width="68" height="18" rx="9" fill={badgeFill} />
                        <text x={cx} y="197" textAnchor="middle" fill={badgeText} fontSize="9.5" fontWeight="700">
                          {v.indicator.toUpperCase()}
                        </text>
                        <text x={cx - 48} y="222" textAnchor="middle" fill="#334155" fontSize="11" fontWeight="600">
                          {v.complaint_count} {isAr ? 'بلاغ' : 'Reports'}
                        </text>
                        <text x={cx + 48} y="222" textAnchor="middle" fill="#0369a1" fontSize="11" fontWeight="600">
                          {v.active_incidents} {isAr ? 'حادث' : 'Incidents'}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>
            </div>

            {/* Category Breakdown Bar Chart */}
            <div className="lg:col-span-4 rounded-3xl border border-sky-200 bg-white p-5 shadow-xs space-y-4">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-blue-600" />
                <span>{t('community.categoryChartTitle')}</span>
              </h2>

              {categoryEntries.length === 0 ? (
                <p className="text-xs text-slate-500">
                  {isAr ? 'لا توجد بلاغات مسجلة بعد.' : 'No reports logged yet.'}
                </p>
              ) : (
                <div className="space-y-3">
                  {categoryEntries.map(([cat, count]) => {
                    const meta = CATEGORIES.find((c) => c.value === cat);
                    const pct = Math.round((count / maxCategoryCount) * 100);
                    return (
                      <div key={cat} className="space-y-1">
                        <div className="flex justify-between text-xs font-semibold text-slate-700">
                          <span>{meta ? (isAr ? meta.labelAr : meta.labelEn) : cat}</span>
                          <span className="font-mono text-blue-700">{count}</span>
                        </div>
                        <div className="h-2.5 rounded-full bg-sky-100 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-sky-400 to-blue-600 transition-all"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          {/* LIVE OPEN COMPLAINTS QUEUE (Fixes visibility immediately after submission & refresh) */}
          <div className="rounded-3xl border border-sky-200 bg-white p-5 shadow-xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <Activity className="w-4 h-4 text-blue-600" />
                <span>{t('community.openQueueTitle')} ({visibleOpenComplaints.length})</span>
              </h2>
              <div className="flex items-center gap-2">
                {selectedComplaintIds.length > 0 && (
                  <button
                    type="button"
                    onClick={() => void handleConfirmIncident(selectedComplaintIds)}
                    className="px-4 py-1.5 rounded-full bg-blue-600 hover:bg-blue-700 text-xs font-semibold text-white shadow-xs"
                  >
                    {t('community.createFromSelected')} ({selectedComplaintIds.length})
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setActiveTab('submit')}
                  className="px-3.5 py-1.5 rounded-full border border-sky-200 bg-sky-50 hover:bg-sky-100 text-xs font-semibold text-blue-800"
                >
                  + {t('community.tabSubmit')}
                </button>
              </div>
            </div>

            {visibleOpenComplaints.length === 0 ? (
              <p className="text-xs text-slate-500 py-2">
                {isAr
                  ? 'لا توجد بلاغات مفتوحة حالياً (كل البلاغات تم تصعيدها لحوادث أو لم يُسجل بلاغ بعد).'
                  : 'No open unlinked reports right now.'}
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-start border-collapse">
                  <thead>
                    <tr className="border-b border-sky-200 text-slate-500">
                      <th className="py-2 px-2 text-start w-8"></th>
                      <th className="py-2 px-3 text-start">{isAr ? 'المرجع' : 'Ref'}</th>
                      <th className="py-2 px-3 text-start">{isAr ? 'القرية' : 'Zone'}</th>
                      <th className="py-2 px-3 text-start">{isAr ? 'التصنيف' : 'Category'}</th>
                      <th className="py-2 px-3 text-start">{isAr ? 'الأولوية' : 'Priority'}</th>
                      <th className="py-2 px-3 text-start">{isAr ? 'الوصف' : 'Description'}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sky-100">
                    {visibleOpenComplaints.map((c) => (
                      <tr key={c.id} className="hover:bg-sky-50/50">
                        <td className="py-2.5 px-2">
                          <input
                            type="checkbox"
                            checked={selectedComplaintIds.includes(c.id)}
                            onChange={() => toggleComplaintSelection(c.id)}
                            className="accent-blue-600 rounded"
                          />
                        </td>
                        <td className="py-2.5 px-3 font-mono font-bold text-blue-800">{c.complaint_ref}</td>
                        <td className="py-2.5 px-3 font-semibold text-slate-800">{c.village_label.split('–')[0]}</td>
                        <td className="py-2.5 px-3">{c.category}</td>
                        <td className="py-2.5 px-3">
                          <span className="px-2 py-0.5 rounded-full bg-sky-100 text-blue-800 font-semibold text-[11px]">
                            {c.suggested_priority}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-slate-600">{c.description}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: LOG INCOMING REPORT */}
      {activeTab === 'submit' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <form onSubmit={handleSubmitComplaint} className="lg:col-span-7 rounded-3xl border border-sky-200 bg-white p-6 shadow-xs space-y-4">
            <h2 className="text-sm font-bold text-slate-900">{t('community.submitTitle')}</h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">{t('community.villageLabel')}</label>
                <select
                  value={villageCode}
                  onChange={(e) => setVillageCode(e.target.value)}
                  className="w-full rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-2 text-sm text-slate-800"
                >
                  <option value="zone_a">{isAr ? 'قرية النور – نطاق أ' : 'Al-Noor Village – Zone A'}</option>
                  <option value="zone_b">{isAr ? 'قرية الأمل – نطاق ب' : 'Al-Amal Village – Zone B'}</option>
                  <option value="zone_c">{isAr ? 'قرية السلام – نطاق ج' : 'Al-Salam Village – Zone C'}</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">{t('community.categoryLabel')}</label>
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-2 text-sm text-slate-800"
                >
                  {CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>
                      {isAr ? c.labelAr : c.labelEn}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">{t('community.householdsLabel')}</label>
              <input
                type="number"
                min={1}
                value={households}
                onChange={(e) => setHouseholds(e.target.value)}
                placeholder="e.g. 15"
                className="w-full sm:w-48 rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-2 text-sm text-slate-800"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">{t('community.descriptionLabel')}</label>
              <textarea
                required
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder={isAr ? 'اكتب وصف المشكلة الملاحظة في المياه...' : 'Describe the observed water quality or pressure issue...'}
                className="w-full rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-2 text-sm text-slate-800"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="px-5 py-2.5 rounded-full bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 text-sm font-semibold text-white shadow-sm disabled:opacity-60"
            >
              {submitting ? t('community.submittingBtn') : t('community.submitBtn')}
            </button>
          </form>

          {/* Receipt & Human-Confirmed Grouping Panel */}
          <div className="lg:col-span-5 rounded-3xl border border-sky-200 bg-white p-6 shadow-xs space-y-4">
            {lastReceipt ? (
              <>
                <div className="flex items-center gap-2 text-emerald-700 font-bold text-sm">
                  <CheckCircle2 className="w-5 h-5" />
                  <span>{lastReceipt.complaint.complaint_ref}</span>
                </div>
                <div className="text-xs text-slate-600 space-y-1">
                  <div><strong>{isAr ? 'الأولوية المقترحة:' : 'Suggested Priority:'}</strong> {lastReceipt.complaint.suggested_priority}</div>
                  <div>{lastReceipt.complaint.priority_reason}</div>
                </div>

                {lastReceipt.similar_complaints.length > 0 ? (
                  <div className="rounded-2xl border border-blue-200 bg-blue-50/70 p-4 space-y-3">
                    <div className="text-xs font-bold text-blue-900">{t('community.similarDetected')}</div>
                    <ul className="space-y-1 text-xs text-slate-700 list-disc list-inside">
                      {lastReceipt.similar_complaints.map((s) => (
                        <li key={s.id}>
                          <span className="font-mono font-semibold">{s.complaint_ref}</span> — {s.description}
                        </li>
                      ))}
                    </ul>
                    <button
                      type="button"
                      onClick={() =>
                        void handleConfirmIncident([
                          lastReceipt.complaint.id,
                          ...lastReceipt.similar_complaints.map((s) => s.id),
                        ])
                      }
                      className="w-full py-2 rounded-full bg-blue-600 hover:bg-blue-700 text-xs font-semibold text-white"
                    >
                      {t('community.confirmGroupBtn')} ({1 + lastReceipt.similar_complaints.length})
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => void handleConfirmIncident([lastReceipt.complaint.id])}
                    className="w-full py-2 rounded-full border border-blue-300 bg-sky-50 hover:bg-sky-100 text-xs font-semibold text-blue-800"
                  >
                    {t('community.createSingleBtn')}
                  </button>
                )}
              </>
            ) : (
              <div className="text-xs text-slate-500">
                {isAr
                  ? 'بعد تسجيل البلاغ سيظهر هنا الرقم المرجعي وتقييم الأولوية، وإذا وُجدت بلاغات متشابهة في نفس القرية سيتم اقتراح تجميعها في حادث واحد.'
                  : 'Submit a report on the left to receive a reference number, deterministic priority triage, and similar-report clustering.'}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: INCIDENTS, LAB PLANNER, TIMELINE & REPORTS */}
      {activeTab === 'incidents' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-4 rounded-3xl border border-sky-200 bg-white p-4 shadow-xs space-y-2.5">
            <h2 className="text-xs font-bold text-slate-900 px-1">{t('community.incidentsTitle')}</h2>
            {incidents.length === 0 ? (
              <p className="text-xs text-slate-500 p-2">{t('community.noIncidents')}</p>
            ) : (
              incidents.map((inc) => (
                <button
                  key={inc.id}
                  type="button"
                  onClick={() => setSelectedIncidentId(inc.id)}
                  className={`w-full text-start rounded-2xl border p-3 transition-all ${
                    selectedIncident?.id === inc.id
                      ? 'border-blue-400 bg-sky-50 shadow-xs'
                      : 'border-sky-100 hover:bg-sky-50/50'
                  }`}
                >
                  <div className="flex items-center justify-between text-xs font-bold text-blue-900">
                    <span className="font-mono">{inc.incident_ref}</span>
                    <span className="px-2 py-0.5 rounded-full bg-white border border-sky-200 text-[10px]">
                      {inc.priority}
                    </span>
                  </div>
                  <div className="text-xs font-semibold text-slate-800 mt-1">{inc.village_label}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5">
                    {inc.status} • {inc.complaints.length} {isAr ? 'بلاغ' : 'report(s)'}
                  </div>
                </button>
              ))
            )}
          </div>

          <div className="lg:col-span-8 space-y-5">
            {selectedIncident && (
              <>
                <div className="rounded-3xl border border-sky-200 bg-white p-5 shadow-xs space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="text-xs font-mono font-bold text-blue-700">{selectedIncident.incident_ref}</div>
                      <h2 className="text-base font-bold text-slate-900">{selectedIncident.title}</h2>
                      <p className="text-xs text-slate-500 mt-0.5">{selectedIncident.priority_reason}</p>
                      {selectedIncident.engineer_approval && (
                        <div data-testid="approved-by-badge" className="inline-flex items-center gap-1.5 mt-1.5 px-2.5 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-[11px] font-semibold text-emerald-800">
                          <span>{isAr ? 'معتمد من:' : 'Approved by:'}</span>
                          <span>{selectedIncident.engineer_approval}</span>
                        </div>
                      )}
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => handleOpenInSimulator(selectedIncident)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700 shadow-xs"
                      >
                        <FlaskConical className="w-3.5 h-3.5" />
                        <span>{isAr ? 'تحليل هندسي في المحاكي' : 'Simulate Fix'}</span>
                      </button>
                      <a
                        href={`/api/v1/community/incidents/${selectedIncident.id}/report?format=html`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-blue-600 text-white text-xs font-semibold hover:bg-blue-700"
                      >
                        <Printer className="w-3.5 h-3.5" />
                        <span>{t('community.reportHtml')}</span>
                      </a>
                      <a
                        href={`/api/v1/community/incidents/${selectedIncident.id}/report?format=csv`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-sky-200 bg-sky-50 text-blue-800 text-xs font-semibold hover:bg-sky-100"
                      >
                        <FileText className="w-3.5 h-3.5" />
                        <span>{t('community.reportCsv')}</span>
                      </a>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-3 border-t border-sky-100">
                    <select
                      value={nextStatus}
                      onChange={(e) => setNextStatus(e.target.value)}
                      className="rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-1.5 text-xs text-slate-800"
                    >
                      {INCIDENT_STATUSES.map((st) => (
                        <option key={st} value={st}>{st}</option>
                      ))}
                    </select>
                    <input
                      type="text"
                      value={engineerApproval}
                      onChange={(e) => setEngineerApproval(e.target.value)}
                      placeholder={isAr ? 'اسم المهندس المعتمد' : 'Approving Engineer Name'}
                      className="rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-1.5 text-xs text-slate-800"
                    />
                    <button
                      type="button"
                      onClick={() => void handleStatusUpdate()}
                      className="rounded-full bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold px-4 py-1.5"
                    >
                      {t('community.updateStatusBtn')}
                    </button>
                  </div>
                </div>

                {/* Lab Test Planner */}
                <div className="rounded-3xl border border-sky-200 bg-white p-5 shadow-xs space-y-3">
                  <h3 className="text-xs font-bold text-slate-900 flex items-center gap-2">
                    <FlaskConical className="w-4 h-4 text-blue-600" />
                    <span>{t('community.labPlannerTitle')}</span>
                  </h3>
                  <div className="space-y-3">
                    {selectedIncident.lab_tests.map((test) => {
                      const edit = labEdits[test.id] ?? {
                        status: test.status,
                        result_value: test.result_value ?? '',
                        result_unit: test.result_unit ?? '',
                        engineer_decision: test.engineer_decision,
                        responsible_person: test.responsible_person ?? '',
                      };
                      return (
                        <div key={test.id} className="rounded-2xl border border-sky-100 bg-sky-50/40 p-3.5 space-y-2.5 text-xs">
                          <div className="flex flex-wrap justify-between gap-2">
                            <span className="font-bold text-slate-900">{test.test_name}</span>
                            <span className="text-[11px] font-semibold text-blue-700">{test.test_scope} • {test.priority}</span>
                          </div>
                          <p className="text-[11px] text-slate-600">{test.reason}</p>
                          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                            <select
                              value={edit.status}
                              onChange={(e) => setLabEdits({ ...labEdits, [test.id]: { ...edit, status: e.target.value } })}
                              className="rounded-lg border border-sky-200 bg-white px-2 py-1 text-xs"
                            >
                              {['Suggested', 'Requested', 'Sample Collected', 'Result Received', 'Reviewed'].map((s) => (
                                <option key={s} value={s}>{s}</option>
                              ))}
                            </select>
                            <input
                              type="text"
                              placeholder="Result value"
                              value={edit.result_value}
                              onChange={(e) => setLabEdits({ ...labEdits, [test.id]: { ...edit, result_value: e.target.value } })}
                              className="rounded-lg border border-sky-200 bg-white px-2 py-1 text-xs"
                            />
                            <input
                              type="text"
                              placeholder="Unit (e.g. NTU)"
                              value={edit.result_unit}
                              onChange={(e) => setLabEdits({ ...labEdits, [test.id]: { ...edit, result_unit: e.target.value } })}
                              className="rounded-lg border border-sky-200 bg-white px-2 py-1 text-xs"
                            />
                            <select
                              value={edit.engineer_decision}
                              onChange={(e) => setLabEdits({ ...labEdits, [test.id]: { ...edit, engineer_decision: e.target.value } })}
                              className="rounded-lg border border-sky-200 bg-white px-2 py-1 text-xs"
                            >
                              <option value="Pending">Pending</option>
                              <option value="Accepted">Accepted</option>
                              <option value="Rejected">Rejected</option>
                            </select>
                            <button
                              type="button"
                              onClick={() => void handleSaveLabTest(test.id)}
                              className="rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold px-2.5 py-1 text-xs"
                            >
                              {t('community.saveTestBtn')}
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Optional Stage 3-5 Links */}
                <div className="rounded-3xl border border-sky-200 bg-white p-5 shadow-xs space-y-3">
                  <h3 className="text-xs font-bold text-slate-900">{t('community.linksTitle')}</h3>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                    <input
                      type="text"
                      placeholder="Water Quality Assessment Ref"
                      value={linkAssessment}
                      onChange={(e) => setLinkAssessment(e.target.value)}
                      className="rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-1.5"
                    />
                    <input
                      type="text"
                      placeholder="Treatment Scenario Ref"
                      value={linkSimulation}
                      onChange={(e) => setLinkSimulation(e.target.value)}
                      className="rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-1.5"
                    />
                    <input
                      type="text"
                      placeholder="Dosage Forecast Ref"
                      value={linkForecast}
                      onChange={(e) => setLinkForecast(e.target.value)}
                      className="rounded-xl border border-sky-200 bg-sky-50/50 px-3 py-1.5"
                    />
                  </div>
                  <div className="flex items-center justify-end">
                    <button
                      type="button"
                      onClick={() => void handleSaveLinks()}
                      className="rounded-full border border-blue-300 bg-sky-50 hover:bg-sky-100 px-3.5 py-1.5 text-xs font-semibold text-blue-800"
                    >
                      {t('community.saveLinksBtn')}
                    </button>
                  </div>
                </div>

                {/* Chronological Timeline */}
                <div className="rounded-3xl border border-sky-200 bg-white p-5 shadow-xs space-y-3">
                  <h3 className="text-xs font-bold text-slate-900 flex items-center gap-2">
                    <Clock className="w-4 h-4 text-blue-600" />
                    <span>{t('community.timelineTitle')}</span>
                  </h3>
                  <ul className="space-y-2 text-xs">
                    {selectedIncident.timeline.map((ev) => (
                      <li key={ev.id} className="rounded-xl border border-sky-100 bg-sky-50/40 px-3 py-2">
                        <div className="flex justify-between text-[11px] text-slate-500 font-mono">
                          <span>{ev.event_type}</span>
                          <span>{new Date(ev.occurred_at).toLocaleString()}</span>
                        </div>
                        <div className="text-slate-800 mt-0.5">{ev.description}</div>
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: COMPACT LAB SCHEDULE */}
      {activeTab === 'schedule' && (
        <div className="rounded-3xl border border-sky-200 bg-white p-5 shadow-xs overflow-x-auto">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-4">
            <ClipboardList className="w-4 h-4 text-blue-600" />
            <span>{t('community.tabSchedule')}</span>
          </h2>
          <table className="w-full text-xs text-start border-collapse">
            <thead>
              <tr className="border-b border-sky-200 text-slate-500">
                <th className="py-2 px-3 text-start">Incident</th>
                <th className="py-2 px-3 text-start">Zone</th>
                <th className="py-2 px-3 text-start">Test</th>
                <th className="py-2 px-3 text-start">Sampling Point</th>
                <th className="py-2 px-3 text-start">Status</th>
                <th className="py-2 px-3 text-start">Result</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sky-100">
              {labSchedule.map((row) => (
                <tr key={row.id}>
                  <td className="py-2 px-3 font-mono font-semibold text-blue-800">{row.incident_ref}</td>
                  <td className="py-2 px-3">{row.village_label}</td>
                  <td className="py-2 px-3 font-semibold">{row.test_name}</td>
                  <td className="py-2 px-3 text-slate-600">{row.sampling_point}</td>
                  <td className="py-2 px-3">{row.status}</td>
                  <td className="py-2 px-3 font-mono">{row.result_value ? `${row.result_value} ${row.result_unit ?? ''}` : 'Pending'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};


