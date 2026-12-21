import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { DataIntegrityIngestionView } from "../components/DataIntegrityIngestionView";

describe("DataIntegrityIngestionView Bilingual RTL/LTR Rendering", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn((url: string) => {
        if (url.includes("/inventory")) {
          return Promise.resolve({
            json: () =>
              Promise.resolve({
                datasets: [
                  {
                    dataset_code: "DS-001",
                    station_id: "tongji_ds001_plant",
                    path: "data/raw/mendeley_bjcs3rsfph_v1_data.xlsx",
                    exists: true,
                    size_bytes: 118682,
                    file_sha256: "d14ca4eb737a77d2aa139f4a36f86cfffb87976dfcd15f0177f669a438c83281",
                    provenance_class: "full_scale_measured",
                    coagulant_family: "inorganic_metal_salt",
                    filtration_technology: "conventional_sand_filter",
                    ingested: true,
                    accepted_rows: 1704,
                  },
                ],
              }),
          });
        }
        return Promise.resolve({ json: () => Promise.resolve({ runs: [], benchmarks: [] }) });
      })
    );
  });

  it("renders Arabic RTL layout properly", async () => {
    const { container } = render(<DataIntegrityIngestionView lang="ar" />);
    expect(container.firstChild).toHaveAttribute("dir", "rtl");
    expect(await screen.findByText(/بوابة سلامة البيانات والاستيراد المرحلي/)).toBeInTheDocument();
  });

  it("renders English LTR layout properly", async () => {
    const { container } = render(<DataIntegrityIngestionView lang="en" />);
    expect(container.firstChild).toHaveAttribute("dir", "ltr");
    expect(await screen.findByText(/Data Integrity Gate & Staging Ingestion/)).toBeInTheDocument();
  });
});
