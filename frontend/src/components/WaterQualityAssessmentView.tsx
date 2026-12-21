import React, { useState } from "react";

type Lang = "ar" | "en";

interface MeasurementDraft {
  parameter_code: string;
  value: string;
  unit: string;
  sampling_point: string;
}

const COPY = {
  ar: {
    title: "محرك تقييم جودة المياه — AquaPlan (المرحلة الثالثة)",
    disclaimer: "تقييم لدعم القرار الهندسي فقط: لا يمثل شهادة سلامة لمياه الشرب أو وصفة جرعات كيميائية أو بديلاً عن التحليل المعملي المعتمد.",
    stationLabel: "معرف المحطة / الموقع",
    spLabel: "نقطة أخذ العينة",
    addRowBtn: "+ إضافة معامل قياس",
    evaluateBtn: "تشغيل التقييم الهندسي والتنظيمي",
    valTitle: "1. التحقق من صحة القياسات وتوحيد الوحدات",
    regTitle: "2. تقييم المطابقة التنظيمية (قرار وزير الصحة 182 لسنة 2025)",
    engTitle: "3. التفسير الهندسي المبني على القواعد والمراجع",
    uncTitle: "4. الأدلة المفقودة وحدود عدم اليقين (Abstention)",
    stateLabel: "حالة التقييم:",
  },
  en: {
    title: "Water Quality Assessment Engine — AquaPlan (Stage 3)",
    disclaimer: "Decision-Support Assessment Only: Not a certified drinking-water safety determination, chemical dosing optimizer, or substitute for accredited laboratory testing.",
    stationLabel: "Station / Site ID",
    spLabel: "Sampling Point",
    addRowBtn: "+ Add Parameter",
    evaluateBtn: "Run Engineering & Regulatory Assessment",
    valTitle: "1. Measurement Validation & Unit Normalization",
    regTitle: "2. Egyptian Regulatory Assessment (Decree 182/2025)",
    engTitle: "3. Rule-Based Engineering Interpretations",
    uncTitle: "4. Missing Evidence & Uncertainty (Explicit Abstention)",
    stateLabel: "Assessment State:",
  },
};

export const WaterQualityAssessmentView: React.FC<{ lang?: Lang }> = ({ lang = "ar" }) => {
  const t = COPY[lang];
  const dir = lang === "ar" ? "rtl" : "ltr";

  const [stationId, setStationId] = useState("egypt_pilot_plant_01");
  const [samplingPoint, setSamplingPoint] = useState("treated_outlet");
  const [rows, setRows] = useState<MeasurementDraft[]>([
    { parameter_code: "ph", value: "7.4", unit: "pH_units", sampling_point: "treated_outlet" },
    { parameter_code: "turbidity", value: "0.45", unit: "NTU", sampling_point: "treated_outlet" },
    { parameter_code: "chlorine_residual", value: "1.2", unit: "mg/L", sampling_point: "treated_outlet" },
  ]);
  const [report, setReport] = useState<any>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleEvaluate = async () => {
    setErrorMsg(null);
    const payload = {
      sample: {
        station_id: stationId,
        sampling_point: samplingPoint,
        source_reference: "ui_manual_sample",
        measurements: rows.map((r) => ({
          parameter_code: r.parameter_code,
          value: r.value === "" ? null : Number(r.value),
          unit: r.unit || null,
          sampling_point: r.sampling_point,
        })),
      },
      regulatory_profile: "EGY_DECREE_182_2025",
    };

    const res = await fetch("/api/v1/assessment/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      setErrorMsg(data.detail ?? "Evaluation error");
      return;
    }
    setReport(data);
  };

  return (
    <div dir={dir} className="space-y-6 p-6 bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p className="mt-2 text-xs font-medium text-amber-900 bg-amber-50 border border-amber-300 rounded-lg p-3">
          {t.disclaimer}
        </p>
      </header>

      <section className="bg-white rounded-xl border border-slate-200 p-4 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <label className="text-sm">
            <span className="block font-medium mb-1">{t.stationLabel}</span>
            <input
              value={stationId}
              onChange={(e) => setStationId(e.target.value)}
              className="w-full border border-slate-300 rounded px-3 py-1.5"
            />
          </label>
          <label className="text-sm">
            <span className="block font-medium mb-1">{t.spLabel}</span>
            <select
              value={samplingPoint}
              onChange={(e) => setSamplingPoint(e.target.value)}
              className="w-full border border-slate-300 rounded px-3 py-1.5"
            >
              <option value="raw_intake">raw_intake</option>
              <option value="clarified_outlet">clarified_outlet</option>
              <option value="filtered_outlet">filtered_outlet</option>
              <option value="treated_outlet">treated_outlet</option>
              <option value="distribution_network">distribution_network</option>
            </select>
          </label>
        </div>

        <div className="space-y-2">
          {rows.map((r, idx) => (
            <div key={idx} className="grid grid-cols-4 gap-2">
              <input
                value={r.parameter_code}
                onChange={(e) => {
                  const next = [...rows];
                  next[idx].parameter_code = e.target.value;
                  setRows(next);
                }}
                className="border border-slate-300 rounded px-2 py-1 text-sm font-mono"
              />
              <input
                value={r.value}
                onChange={(e) => {
                  const next = [...rows];
                  next[idx].value = e.target.value;
                  setRows(next);
                }}
                className="border border-slate-300 rounded px-2 py-1 text-sm font-mono"
              />
              <input
                value={r.unit}
                onChange={(e) => {
                  const next = [...rows];
                  next[idx].unit = e.target.value;
                  setRows(next);
                }}
                className="border border-slate-300 rounded px-2 py-1 text-sm font-mono"
              />
              <input
                value={r.sampling_point}
                onChange={(e) => {
                  const next = [...rows];
                  next[idx].sampling_point = e.target.value;
                  setRows(next);
                }}
                className="border border-slate-300 rounded px-2 py-1 text-sm font-mono"
              />
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() =>
              setRows([...rows, { parameter_code: "temperature", value: "22.0", unit: "C", sampling_point: samplingPoint }])
            }
            className="px-3 py-1.5 rounded border border-slate-300 text-sm"
          >
            {t.addRowBtn}
          </button>
          <button
            type="button"
            onClick={handleEvaluate}
            className="px-4 py-1.5 rounded bg-sky-700 text-white text-sm font-medium"
          >
            {t.evaluateBtn}
          </button>
        </div>
        {errorMsg && <div className="text-sm text-rose-700">{errorMsg}</div>}
      </section>

      {report && (
        <div className="space-y-4">
          {/* Partial assessment banner - never green "safe" badge */}
          <div className="p-4 rounded-xl bg-amber-50 border border-amber-300 text-amber-950 text-sm">
            <div className="font-bold">
              {t.stateLabel} <span className="font-mono">{report.assessment_state}</span> ({report.report_id})
            </div>
            <p className="mt-1">{lang === "ar" ? report.regulatory_scope_statement_ar : report.regulatory_scope_statement_en}</p>
          </div>

          {/* 1. Measurement Validation */}
          <section className="bg-white rounded-xl border border-slate-200 p-4">
            <h2 className="font-semibold mb-2">{t.valTitle}</h2>
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-slate-100">
                  <th className="p-2 text-start">Parameter</th>
                  <th className="p-2 text-start">Normalized</th>
                  <th className="p-2 text-start">Status</th>
                  <th className="p-2 text-start">Evidence</th>
                </tr>
              </thead>
              <tbody>
                {report.measurement_validation.map((m: any, i: number) => (
                  <tr key={i} className="border-t border-slate-100">
                    <td className="p-2 font-mono">{m.parameter_code}</td>
                    <td className="p-2 font-mono">{m.normalized_value !== null ? `${m.normalized_value} ${m.normalized_unit}` : "—"}</td>
                    <td className="p-2 font-semibold">{m.validation_status}</td>
                    <td className="p-2">{m.evidence_label}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {/* 2. Regulatory Assessment */}
          <section className="bg-white rounded-xl border border-slate-200 p-4">
            <h2 className="font-semibold mb-2">{t.regTitle}</h2>
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-slate-100">
                  <th className="p-2 text-start">Parameter</th>
                  <th className="p-2 text-start">Status</th>
                  <th className="p-2 text-start">Verification</th>
                  <th className="p-2 text-start">Explanation</th>
                </tr>
              </thead>
              <tbody>
                {report.regulatory_assessment.map((r: any, i: number) => (
                  <tr key={i} className="border-t border-slate-100">
                    <td className="p-2">{lang === "ar" ? r.parameter_name_ar : r.parameter_name_en}</td>
                    <td className="p-2 font-mono font-semibold">{r.status}</td>
                    <td className="p-2 font-mono">{r.verification_status}</td>
                    <td className="p-2">{lang === "ar" ? r.explanation_ar : r.explanation_en}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {/* 3. Engineering Interpretations */}
          <section className="bg-white rounded-xl border border-slate-200 p-4 space-y-2">
            <h2 className="font-semibold">{t.engTitle}</h2>
            {report.engineering_interpretations.map((rule: any) => (
              <div key={rule.rule_id} className="p-3 rounded border border-slate-200 text-xs space-y-1">
                <div className="font-bold">{rule.rule_id}: {lang === "ar" ? rule.title_ar : rule.title_en}</div>
                <p>{lang === "ar" ? rule.explanation_ar : rule.explanation_en}</p>
                <p className="text-slate-500">Source: {rule.evidence_source}</p>
              </div>
            ))}
          </section>

          {/* 4. Missing Evidence & Uncertainty */}
          <section className="bg-white rounded-xl border border-slate-200 p-4 space-y-2">
            <h2 className="font-semibold">{t.uncTitle}</h2>
            {report.missing_evidence_and_uncertainty.map((u: any) => (
              <div key={u.code} className="p-2 rounded bg-slate-100 text-xs">
                <span className="font-mono font-semibold">{u.code}</span>: {lang === "ar" ? u.description_ar : u.description_en}
              </div>
            ))}
          </section>
        </div>
      )}
    </div>
  );
};

export default WaterQualityAssessmentView;