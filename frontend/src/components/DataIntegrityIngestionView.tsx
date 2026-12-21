import React, { useEffect, useState } from "react";

type Lang = "ar" | "en";

interface DatasetInventoryItem {
  dataset_code: string;
  station_id: string;
  path: string;
  exists: boolean;
  size_bytes: number;
  file_sha256: string | null;
  provenance_class: string;
  coagulant_family: string;
  filtration_technology: string;
  ingested: boolean;
  accepted_rows: number;
}

interface IngestionRunItem {
  id: number;
  dataset_code: string;
  source_filename: string;
  sheet_name: string;
  file_sha256: string;
  provenance_class: string;
  coagulant_family: string;
  filtration_technology: string;
  status: string;
  total_rows: number;
  accepted_rows: number;
  warning_rows: number;
  error_rows: number;
}

interface RegulatoryItem {
  id: number;
  standard_code: string;
  is_active_default: boolean;
  effective_date: string;
  parameter_code: string;
  parameter_name_en: string;
  parameter_name_ar: string;
  unit: string;
  min_limit: number | null;
  max_limit: number | null;
  sampling_context: string;
  source_citation: string;
  validation_status: string;
}

const COPY = {
  ar: {
    title: "بوابة سلامة البيانات والاستيراد المرحلي — AquaPlan (Stage 2)",
    subtitle: "فصل صارم بين القياسات التشغيلية، تجارب المعمل، والمواصفة المصرية قرار 182 لسنة 2025",
    bootstrapBtn: "استيراد وفحص البيانات المحلية المعتمدة",
    inventoryTitle: "مخزون البيانات وحالة البصمة الرقمية (SHA-256)",
    historyTitle: "سجل الاستيراد ونتائج التحقق (Staging -> Normalized)",
    regTitle: "حالة المعايير التنظيمية المصرية (قرار 182 لسنة 2025)",
    colDataset: "المعرف",
    colStation: "المحطة / المصدر",
    colIntegrity: "سلامة الملف",
    colDomain: "تصنيف التقنية والمروّب",
    colRows: "الصفوف المقبولة / التحذيرات / الأخطاء",
    verified: "متحقق SHA-256",
    missing: "ملف مفقود",
    pendingOcr: "بانتظار استخراج نص الجدول من PDF",
    verifiedGazette: "موثق من الجريدة الرسمية",
    historical: "مرجع تاريخي ملغى (458/2007)",
  },
  en: {
    title: "Data Integrity Gate & Staging Ingestion — AquaPlan (Stage 2)",
    subtitle: "Strict isolation of full-scale operations, jar tests, and Egyptian Decree 182/2025 benchmarks",
    bootstrapBtn: "Ingest & Validate Local Portfolio",
    inventoryTitle: "Dataset Inventory & Cryptographic Integrity (SHA-256)",
    historyTitle: "Import History & Validation Counts (Staging -> Normalized)",
    regTitle: "Egyptian Regulatory Benchmark Status (Decree 182/2025)",
    colDataset: "Dataset",
    colStation: "Station / Source",
    colIntegrity: "File Integrity",
    colDomain: "Technology & Coagulant Isolation",
    colRows: "Accepted / Warnings / Errors",
    verified: "SHA-256 Verified",
    missing: "Missing File",
    pendingOcr: "Pending PDF Table Extraction",
    verifiedGazette: "Verified from Gazette Text",
    historical: "Historical Superseded (458/2007)",
  },
};

export const DataIntegrityIngestionView: React.FC<{ lang?: Lang }> = ({ lang = "ar" }) => {
  const t = COPY[lang];
  const dir = lang === "ar" ? "rtl" : "ltr";

  const [inventory, setInventory] = useState<DatasetInventoryItem[]>([]);
  const [runs, setRuns] = useState<IngestionRunItem[]>([]);
  const [benchmarks, setBenchmarks] = useState<RegulatoryItem[]>([]);
  const [loading, setLoading] = useState(false);

  const loadAll = async () => {
    const [invRes, runRes, regRes] = await Promise.all([
      fetch("/api/v1/ingestion/inventory").then((r) => r.json()),
      fetch("/api/v1/ingestion/runs").then((r) => r.json()),
      fetch("/api/v1/regulatory/benchmarks").then((r) => r.json()),
    ]);
    setInventory(invRes.datasets ?? []);
    setRuns(runRes.runs ?? []);
    setBenchmarks(regRes.benchmarks ?? []);
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const handleBootstrap = async () => {
    setLoading(true);
    try {
      await fetch("/api/v1/ingestion/bootstrap-local", { method: "POST" });
      await loadAll();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div dir={dir} className="space-y-6 p-6 bg-slate-50 text-slate-900">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{t.title}</h1>
          <p className="text-sm text-slate-600 mt-1">{t.subtitle}</p>
        </div>
        <button
          type="button"
          onClick={handleBootstrap}
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-sky-700 text-white font-medium hover:bg-sky-800 disabled:opacity-50"
        >
          {t.bootstrapBtn}
        </button>
      </header>

      <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
        <h2 className="text-lg font-semibold mb-3">{t.inventoryTitle}</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="bg-slate-100 text-slate-700">
                <th className="p-2 text-start">{t.colDataset}</th>
                <th className="p-2 text-start">{t.colStation}</th>
                <th className="p-2 text-start">{t.colIntegrity}</th>
                <th className="p-2 text-start">{t.colDomain}</th>
              </tr>
            </thead>
            <tbody>
              {inventory.map((item) => (
                <tr key={`${item.dataset_code}-${item.station_id}`} className="border-t border-slate-100">
                  <td className="p-2 font-mono font-semibold">{item.dataset_code}</td>
                  <td className="p-2">{item.station_id}</td>
                  <td className="p-2">
                    <span className={`px-2 py-0.5 rounded text-xs font-medium ${item.exists ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"}`}>
                      {item.exists ? t.verified : t.missing}
                    </span>
                    {item.file_sha256 && <div className="font-mono text-xs text-slate-500 mt-1">{item.file_sha256.slice(0, 16)}...</div>}
                  </td>
                  <td className="p-2 text-xs">
                    <div>{item.provenance_class}</div>
                    <div className="text-slate-500">{item.coagulant_family} | {item.filtration_technology}</div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
        <h2 className="text-lg font-semibold mb-3">{t.historyTitle}</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="bg-slate-100 text-slate-700">
                <th className="p-2 text-start">{t.colDataset}</th>
                <th className="p-2 text-start">{t.colStation}</th>
                <th className="p-2 text-start">{t.colRows}</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.id} className="border-t border-slate-100">
                  <td className="p-2 font-mono">{r.dataset_code}</td>
                  <td className="p-2">{r.source_filename} ({r.sheet_name})</td>
                  <td className="p-2 font-mono">
                    <span className="text-emerald-700 font-semibold">{r.accepted_rows}</span> /{" "}
                    <span className="text-amber-700">{r.warning_rows}</span> /{" "}
                    <span className="text-rose-700">{r.error_rows}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
        <h2 className="text-lg font-semibold mb-3">{t.regTitle}</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="bg-slate-100 text-slate-700">
                <th className="p-2 text-start">Parameter</th>
                <th className="p-2 text-start">Limit / Unit</th>
                <th className="p-2 text-start">Status</th>
              </tr>
            </thead>
            <tbody>
              {benchmarks.map((b) => (
                <tr key={b.id} className="border-t border-slate-100">
                  <td className="p-2">{lang === "ar" ? b.parameter_name_ar : b.parameter_name_en}</td>
                  <td className="p-2 font-mono">
                    {b.min_limit !== null || b.max_limit !== null ? `${b.min_limit ?? "—"} .. ${b.max_limit ?? "—"} ${b.unit}` : `N/A (${b.unit})`}
                  </td>
                  <td className="p-2 text-xs">
                    {b.validation_status === "VERIFIED_FROM_GAZETTE_TEXT" ? t.verifiedGazette : b.validation_status === "PENDING_OCR_VERIFICATION" ? t.pendingOcr : t.historical}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
};

export default DataIntegrityIngestionView;