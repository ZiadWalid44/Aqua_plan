import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { WaterQualityAssessmentView } from "../components/WaterQualityAssessmentView";

describe("WaterQualityAssessmentView Bilingual RTL/LTR & Partial Compliance Safety", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              report_id: "RPT-TEST123456",
              sample_code: "SMP-TEST123456",
              assessment_state: "PARTIALLY_ASSESSED",
              regulatory_scope_statement_en: "Compliance could only be assessed for the verified parameters listed below. This is not a complete drinking-water safety determination.",
              regulatory_scope_statement_ar: "تم تقييم المطابقة فقط للمعاملات الموثقة المدرجة أدناه. لا يمثل هذا التقييم حكماً شاملاً على سلامة مياه الشرب.",
              measurement_validation: [],
              regulatory_assessment: [
                {
                  parameter_code: "final_ph",
                  parameter_name_en: "pH (Treated Potable Water)",
                  parameter_name_ar: "الأس الهيدروجيني لمياه الشرب",
                  status: "COMPLIANT",
                  verification_status: "VERIFIED_FROM_GAZETTE_TEXT",
                  explanation_en: "pH = 7.4 within [6.5, 8.5]",
                  explanation_ar: "مطابق",
                },
              ],
              engineering_interpretations: [],
              missing_evidence_and_uncertainty: [
                {
                  code: "ABSTAIN_PATHOGEN_REMOVAL",
                  description_en: "No paired microbiological data.",
                  description_ar: "لا تتوفر بيانات ميكروبيولوجية.",
                },
              ],
            }),
        })
      )
    );
  });

  it("renders Arabic RTL assessment workflow and partial-compliance disclaimer", async () => {
    const { container } = render(<WaterQualityAssessmentView lang="ar" />);
    expect(container.firstChild).toHaveAttribute("dir", "rtl");
    expect(screen.getByText(/محرك تقييم جودة المياه/)).toBeInTheDocument();
    fireEvent.click(screen.getByText(/تشغيل التقييم الهندسي والتنظيمي/));
    expect(await screen.findByText(/PARTIALLY_ASSESSED/)).toBeInTheDocument();
  });

  it("renders English LTR assessment workflow", async () => {
    const { container } = render(<WaterQualityAssessmentView lang="en" />);
    expect(container.firstChild).toHaveAttribute("dir", "ltr");
    expect(screen.getByText(/Water Quality Assessment Engine/)).toBeInTheDocument();
  });
});
