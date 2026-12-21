"""Scientifically Clarified Deterministic Engineering Interpretation Rules (Stage 3 Final Closure)."""

from __future__ import annotations

from dataclasses import dataclass
from backend.app.schemas.assessment import EngineeringInterpretationItem, ValidatedMeasurementResult


@dataclass(frozen=True)
class EngineeringRuleMetadata:
    rule_id: str
    classification: str
    title_en: str
    title_ar: str
    trigger_condition_summary: str
    evidence_source: str
    limitations: str


ENGINEERING_RULES_CATALOG: list[EngineeringRuleMetadata] = [
    EngineeringRuleMetadata(
        rule_id="ENG-RAW-STAGE-001",
        classification="APPROVED",
        title_en="Raw-Water Characterization Scope Boundary",
        title_ar="حدود تفسير قياسات المياه الخام",
        trigger_condition_summary="Any valid measurement sampled at raw_intake",
        evidence_source="AquaPlan Scientific Suitability & Provenance Policy (Stage 1/2 Governance)",
        limitations="Raw-water quality characterizes influent challenge only; downstream unit-process failure cannot be inferred without outlet measurements.",
    ),
    EngineeringRuleMetadata(
        rule_id="ENG-TURB-001",
        classification="QUALITATIVE_ONLY",
        title_en="Nephelometric Turbidity Particulate Context (No Hard Step Threshold)",
        title_ar="التفسير النوعي للعكارة دون حد رقمي تعسفي",
        trigger_condition_summary="Any valid turbidity measurement present (reported with sampling-point and optical-method context)",
        evidence_source="WHO Guidelines for Drinking-water Quality (GDWQ) 4th Ed. & DS-001/DS-005 Envelope Metadata",
        limitations="Optical scattering surrogate only; does not prescribe coagulant dose or prove downstream filter breakthrough. DS-001 upper bound (43.71 NTU) is a dataset boundary, not a universal limit.",
    ),
    EngineeringRuleMetadata(
        rule_id="ENG-PH-DISINF-001",
        classification="APPROVED_WITH_LIMITATIONS",
        title_en="Dilute Aqueous HOCl / OCl- Equilibrium Estimate (Morris 1966)",
        title_ar="تقدير توازن الكلور الحر في المحاليل المخففة (Morris 1966)",
        trigger_condition_summary="Valid pH AND valid free chlorine residual (chlorine_residual) at treated_outlet or distribution_network",
        evidence_source="J.C. Morris (1966) J. Phys. Chem. 70(12):3798-3805 (dilute aqueous equilibrium approximation: pKa = 3000/T_K - 10.0686 + 0.0253*T_K)",
        limitations="Equilibrium estimate for dilute aqueous systems (ionic strength effects neglected); not a direct species measurement or disinfection-performance score. Never implies CT compliance, pathogen inactivation, or potable-water safety.",
    ),
    EngineeringRuleMetadata(
        rule_id="ENG-NH3-CHLOR-001",
        classification="APPROVED_WITH_LIMITATIONS",
        title_en="Ammonia-Nitrogen (NH3-N) Conditional Chloramine Interaction Context",
        title_ar="السياق المشروط لتفاعل النيتروجين الأمونيومي مع الكلور",
        trigger_condition_summary="Valid ammonia_nitrogen (mg/L as N) > 0.0 (qualified by whether free chlorine residual is present or absent)",
        evidence_source="AWWA Water Quality & Treatment (Chloramine Chemistry) & DS-001 (0.04-0.63 mg/L as N)",
        limitations="Indicates potential chloramine formation only when chlorine is present or applied; abstains from calculating chlorine demand or breakpoint chlorine dose.",
    ),
    EngineeringRuleMetadata(
        rule_id="ENG-TEMP-KIN-001",
        classification="QUALITATIVE_ONLY",
        title_en="Continuous Water Temperature Kinetic Context (No Binary Cutoff)",
        title_ar="التأثير الحركي المستمر لدرجة حرارة المياه",
        trigger_condition_summary="Any valid temperature measurement present (continuous kinetic context without artificial binary step)",
        evidence_source="US EPA Disinfection Profiling & Benchmarking Guidance & Morris (1966) Thermodynamic Equilibrium",
        limitations="Qualitative kinetic context only; reaction rates and chlorine decay vary continuously with temperature and require site-specific rate constants.",
    ),
    EngineeringRuleMetadata(
        rule_id="ENG-IONIC-001",
        classification="APPROVED_WITH_LIMITATIONS",
        title_en="Paired TDS / EC Optional Heuristic Diagnostic",
        title_ar="التشخيص الاستكشافي الاختياري لنسبة الأملاح الذائبة إلى التوصيلية",
        trigger_condition_summary="Paired valid tds (mg/L) and conductivity (uS/cm > 0) at same sampling point WITH documented temperature/reference temperature and TDS measurement method",
        evidence_source="APHA Standard Methods (2510 Conductivity / 2540 Solids) & WHO GDWQ 4th Ed.",
        limitations="Optional heuristic only (0.50-0.85 is NOT a universal validity, safety, or compliance threshold; measurements outside it remain valid). Abstains from quantitative ratio evaluation if temperature/reference temperature or TDS method metadata is missing.",
    ),
]


def _compute_hocl_equilibrium_estimate(ph_val: float, temp_c: float) -> tuple[float, float, float]:
    """
    Morris (1966) dilute aqueous equilibrium approximation using absolute temperature in Kelvin:
    T_K = temp_c + 273.15
    pKa(T_K) = 3000.00 / T_K - 10.0686 + 0.0253 * T_K
    f_HOCl_est = 1 / (1 + 10^(pH - pKa))
    """
    temp_k = round(temp_c + 273.15, 2)
    pka = (3000.00 / temp_k) - 10.0686 + (0.0253 * temp_k)
    f_hocl = 1.0 / (1.0 + (10.0 ** (ph_val - pka)))
    return temp_k, round(pka, 4), round(f_hocl, 4)


def evaluate_engineering_rules(
    validated_measurements: list[ValidatedMeasurementResult],
) -> list[EngineeringInterpretationItem]:
    usable = [m for m in validated_measurements if m.validation_status in {"VALID", "WARNING"} and m.normalized_value is not None]
    by_code: dict[str, list[ValidatedMeasurementResult]] = {}
    for m in usable:
        by_code.setdefault(m.parameter_code, []).append(m)

    interpretations: list[EngineeringInterpretationItem] = []

    # 1. ENG-RAW-STAGE-001 (APPROVED)
    raw_items = [m for m in usable if m.sampling_point == "raw_intake"]
    if raw_items:
        interpretations.append(
            EngineeringInterpretationItem(
                rule_id="ENG-RAW-STAGE-001",
                title_en="Raw-Water Characterization Scope Boundary",
                title_ar="حدود تفسير قياسات المياه الخام",
                triggering_measurements={m.parameter_code: f"{m.normalized_value} {m.normalized_unit}" for m in raw_items},
                evidence_source="AquaPlan Scientific Suitability Policy & Stage 2 Data Governance",
                evidence_classification="ENGINEERING_REFERENCE",
                explanation_en=(
                    "Measurements were recorded at raw_intake. They characterize influent water quality only; "
                    "no treatment-stage failure or post-treatment safety conclusion can be inferred from raw-water data alone."
                ),
                explanation_ar=(
                    "تم رصد القياسات عند مأخذ المياه الخام (raw_intake)، وهي تصف جودة المياه الداخلة فقط؛ "
                    "لا يمكن الاستدلال منها وحدها على فشل أي مرحلة معالجة أو سلامة المياه المنتجة."
                ),
                limitations_en="Requires paired clarified, filtered, and treated outlet measurements to evaluate stage performance.",
                limitations_ar="يتطلب قياسات مقترنة بعد الترويق والترشيح ومخرج المحطة لتقييم أداء مراحل المعالجة.",
                suggested_additional_measurements=["clarified_outlet turbidity", "filtered_outlet turbidity", "treated_outlet pH"],
            )
        )

    # 2. ENG-TURB-001 (QUALITATIVE_ONLY — no arbitrary numeric threshold)
    for t_meas in by_code.get("turbidity", []):
        interpretations.append(
            EngineeringInterpretationItem(
                rule_id="ENG-TURB-001",
                title_en="Nephelometric Turbidity Particulate Context (Qualitative)",
                title_ar="التفسير النوعي للعكارة (مؤشر المواد العالقة)",
                triggering_measurements={
                    "turbidity": f"{t_meas.normalized_value} {t_meas.normalized_unit} ({t_meas.sampling_point})",
                    "original_unit": t_meas.original_unit,
                    "measurement_method": t_meas.measurement_method or "unspecified",
                },
                evidence_source="WHO GDWQ 4th Ed. & AquaPlan Dataset Domain Metadata",
                evidence_classification=t_meas.evidence_label,
                explanation_en=(
                    f"Measured turbidity is {t_meas.normalized_value} NTU at '{t_meas.sampling_point}'. "
                    "Turbidity reflects optical light scattering by suspended particles and informs particulate loading context; "
                    "any dataset operating-domain boundary (such as DS-001 raw max 43.71 NTU) is reported separately as a dataset domain check rather than a universal limit."
                ),
                explanation_ar=(
                    f"قيمة العكارة المقاسة هي {t_meas.normalized_value} NTU عند '{t_meas.sampling_point}'. "
                    "تعكس العكارة التشتت الضوئي للمواد العالقة وتصف الحمل العالق نوعياً، بينما تُعالج حدود قواعد البيانات (مثل 43.71 NTU في DS-001) كنطاق بيانات وليس كحد هندسي عام."
                ),
                limitations_en="Does not recommend a coagulant dose, confirm pathogen absence, or prove downstream treatment failure.",
                limitations_ar="لا يوصي بجرعة مروّب ولا يثبت خلو المياه من الممرضات أو فشل مرحلة معالجة.",
                suggested_additional_measurements=["paired upstream/downstream turbidity", "alkalinity", "jar-test evaluation"],
            )
        )

    # 3. ENG-PH-DISINF-001 (APPROVED_WITH_LIMITATIONS — dilute aqueous equilibrium estimate in Kelvin)
    ph_items = by_code.get("ph", [])
    cl_items = by_code.get("chlorine_residual", [])
    temp_items = by_code.get("temperature", [])
    for p_meas in ph_items:
        if p_meas.sampling_point in {"treated_outlet", "distribution_network"} and cl_items:
            matching_cl = [c for c in cl_items if c.sampling_point == p_meas.sampling_point] or cl_items
            cl_meas = matching_cl[0]
            matching_temp = [t for t in temp_items if t.sampling_point == p_meas.sampling_point] or temp_items
            if matching_temp:
                temp_c_used = float(matching_temp[0].normalized_value)
                temp_basis = f"measured {temp_c_used} C ({round(temp_c_used + 273.15, 2)} K)"
            else:
                temp_c_used = 25.0
                temp_basis = "assumed reference 25.0 C (298.15 K; no temperature measurement provided)"

            temp_k, pka, f_hocl = _compute_hocl_equilibrium_estimate(float(p_meas.normalized_value), temp_c_used)
            hocl_est_mg_l = round(float(cl_meas.normalized_value) * f_hocl, 4)
            ocl_est_mg_l = round(float(cl_meas.normalized_value) * (1.0 - f_hocl), 4)

            interpretations.append(
                EngineeringInterpretationItem(
                    rule_id="ENG-PH-DISINF-001",
                    title_en="Dilute Aqueous HOCl / OCl- Equilibrium Estimate (Morris 1966)",
                    title_ar="تقدير توازن الكلور الحر في المحاليل المخففة (Morris 1966)",
                    triggering_measurements={
                        "ph": f"{p_meas.normalized_value} {p_meas.normalized_unit} ({p_meas.sampling_point})",
                        "chlorine_residual": f"{cl_meas.normalized_value} {cl_meas.normalized_unit} ({cl_meas.sampling_point})",
                        "absolute_temperature_K": temp_k,
                        "temperature_basis": temp_basis,
                    },
                    evidence_source="Morris (1966) J. Phys. Chem. 70(12):3798-3805 (dilute aqueous acid-ionization approximation)",
                    evidence_classification="ENGINEERING_REFERENCE",
                    explanation_en=(
                        f"Using the Morris (1966) dilute aqueous equilibrium approximation at T = {temp_k} K ({temp_basis}, pKa = {pka}) "
                        f"and pH {p_meas.normalized_value}, the estimated undissociated HOCl fraction is {round(f_hocl * 100, 1)}% "
                        f"(estimated {hocl_est_mg_l} mg/L HOCl and {ocl_est_mg_l} mg/L OCl- out of {cl_meas.normalized_value} mg/L free chlorine residual). "
                        "This is a theoretical equilibrium estimate rather than a direct species measurement or disinfection-performance score."
                    ),
                    explanation_ar=(
                        f"باستخدام تقريب التوازن للمحاليل المخففة (Morris 1966) عند درجة حرارة مطلقة {temp_k} كلفن ({temp_basis}، pKa = {pka}) "
                        f"وأس هيدروجيني {p_meas.normalized_value}، فإن النسبة التقديرية لحمض الهيبوكلوروز HOCl هي {round(f_hocl * 100, 1)}% "
                        f"(تقدير {hocl_est_mg_l} mg/L من HOCl و{ocl_est_mg_l} mg/L من OCl-). هذا تقدير نظري وليس قياساً مباشراً أو تقييماً لأداء التعقيم."
                    ),
                    limitations_en="Equilibrium approximation for dilute aqueous systems (ionic strength ignored); does not measure species directly and never implies CT compliance, pathogen inactivation, or potable-water safety.",
                    limitations_ar="تقريب توازن للمحاليل المخففة (يهمل القوة الأيونية)؛ ليس قياساً مباشراً ولا يثبت مطابقة CT أو إزالة الممرضات أو سلامة مياه الشرب.",
                    suggested_additional_measurements=["contact_time_min", "baffling_factor_t10", "microbiological pathogen panel"],
                )
            )

    # 4. ENG-NH3-CHLOR-001 (APPROVED_WITH_LIMITATIONS — conditional on chlorine presence/application; no demand/breakpoint calculation)
    for nh3_meas in by_code.get("ammonia_nitrogen", []):
        nh3_n = float(nh3_meas.normalized_value)
        if nh3_n > 0.0:
            nh3_mol = round(nh3_n * (17.031 / 14.007), 4)
            has_chlorine_evidence = len(cl_items) > 0
            chlorine_context_en = (
                f"Free chlorine residual ({cl_items[0].normalized_value} mg/L at {cl_items[0].sampling_point}) is present in this sample; "
                "ammonia-nitrogen can react with free chlorine to form combined chloramines."
                if has_chlorine_evidence
                else "No free chlorine residual or chlorine application record is present in this sample; "
                "potential chloramine interaction applies conditionally only if chlorination is practiced downstream."
            )
            chlorine_context_ar = (
                f"يتوفر قياس الكلور المتبقي الحر ({cl_items[0].normalized_value} mg/L عند {cl_items[0].sampling_point})؛ "
                "قد يتفاعل النيتروجين الأمونيومي مع الكلور الحر مكوناً الكلورامينات المرتبطة."
                if has_chlorine_evidence
                else "لا يتوفر قياس للكلور المتبقي الحر أو سجل إضافة كلور في هذه العينة؛ "
                "التفاعل المحتمل لتكوين الكلورامينات مشروط فقط بوجود مرحلة كلورة لاحقة."
            )
            interpretations.append(
                EngineeringInterpretationItem(
                    rule_id="ENG-NH3-CHLOR-001",
                    title_en="Ammonia-Nitrogen (NH3-N) Conditional Chloramine Interaction Context",
                    title_ar="السياق المشروط لتفاعل النيتروجين الأمونيومي مع الكلور",
                    triggering_measurements={
                        "ammonia_nitrogen_as_N": f"{nh3_n} mg/L_as_N ({nh3_meas.sampling_point})",
                        "stoichiometric_molecular_NH3_equiv": f"{nh3_mol} mg/L_as_NH3",
                        "chlorine_evidence_present": has_chlorine_evidence,
                    },
                    evidence_source="AWWA Water Quality & Treatment (Chloramine Chemistry) & DS-001 (0.04-0.63 mg/L as N)",
                    evidence_classification=nh3_meas.evidence_label,
                    explanation_en=(
                        f"Measured ammonia nitrogen is {nh3_n} mg/L as N (stoichiometric molecular equivalent {nh3_mol} mg/L as NH3). "
                        f"{chlorine_context_en}"
                    ),
                    explanation_ar=(
                        f"تركيز النيتروجين الأمونيومي المقاس هو {nh3_n} mg/L as N (المكافئ الجزيئي {nh3_mol} mg/L as NH3). "
                        f"{chlorine_context_ar}"
                    ),
                    limitations_en="Does not calculate chlorine demand or breakpoint chlorine dose; free residual chlorine, applied chlorine dose, and combined chlorine remain strictly distinct.",
                    limitations_ar="لا يحسب طلب الكلور أو جرعة الكلورة الحدية؛ ويظل الكلور المتبقي الحر والجرعة المضافة والكلور المرتبط كميات منفصلة تماماً.",
                    suggested_additional_measurements=["chlorine_residual (free)", "combined_chlorine (lab)", "laboratory chlorine demand test"],
                )
            )

    # 5. ENG-TEMP-KIN-001 (QUALITATIVE_ONLY — continuous contextual observation without binary thresholds)
    for t_meas in temp_items:
        tval = float(t_meas.normalized_value)
        interpretations.append(
            EngineeringInterpretationItem(
                rule_id="ENG-TEMP-KIN-001",
                title_en="Continuous Water Temperature Kinetic Context",
                title_ar="التأثير الحركي المستمر لدرجة حرارة المياه",
                triggering_measurements={"temperature": f"{tval} C ({round(tval + 273.15, 2)} K, {t_meas.sampling_point})"},
                evidence_source="US EPA Disinfection Profiling Guidance & Morris (1966) Thermodynamic Equilibrium",
                evidence_classification="ENGINEERING_REFERENCE",
                explanation_en=(
                    f"Measured water temperature is {tval} C ({round(tval + 273.15, 2)} K) at '{t_meas.sampling_point}'. "
                    "Lower temperatures continuously increase fluid viscosity, slow coagulation/flocculation kinetics, and require higher CT for disinfection, "
                    "whereas higher temperatures accelerate residual chlorine decay and shift HOCl pKa slightly downward."
                ),
                explanation_ar=(
                    f"درجة حرارة المياه المقاسة هي {tval} °م ({round(tval + 273.15, 2)} كلفن) عند '{t_meas.sampling_point}'. "
                    "انخفاض الحرارة يزيد اللزوجة ويبطئ حركية الترويب ويرفع متطلبات CT للتعقيم بشكل مستمر، بينما ارتفاعها يسرّع تحلل الكلور المتبقي."
                ),
                limitations_en="Contextual kinetic observation without arbitrary binary cutoffs; does not compute site-specific decay rate constant k.",
                limitations_ar="ملاحظة حركية سياقية بدون حدود ثنائية تعسفية ولا تحسب ثابت معدل التحلل الخاص بالشبكة.",
                suggested_additional_measurements=["chlorine_residual", "ph"],
            )
        )

    # 6. ENG-IONIC-001 (APPROVED_WITH_LIMITATIONS — paired TDS/EC optional heuristic requiring documented temp/ref temp & TDS method)
    tds_items = by_code.get("tds", [])
    cond_items = by_code.get("conductivity", [])
    for tds_m in tds_items:
        paired_ec = [c for c in cond_items if c.sampling_point == tds_m.sampling_point and float(c.normalized_value) > 0.0]
        if paired_ec:
            ec_m = paired_ec[0]
            same_sp_temp = [t for t in temp_items if t.sampling_point == tds_m.sampling_point]
            has_temp_metadata = (
                ec_m.reference_temperature_c is not None
                or tds_m.reference_temperature_c is not None
                or len(same_sp_temp) > 0
            )
            has_tds_method = bool(tds_m.measurement_method and tds_m.measurement_method.strip())

            if not (has_temp_metadata and has_tds_method):
                missing_meta: list[str] = []
                if not has_temp_metadata:
                    missing_meta.append("measurement/reference temperature (e.g., 25 C)")
                if not has_tds_method:
                    missing_meta.append("TDS measurement method (e.g., gravimetric APHA 2540C vs. EC-derived probe)")
                interpretations.append(
                    EngineeringInterpretationItem(
                        rule_id="ENG-IONIC-001",
                        title_en="Paired TDS / EC Diagnostic (Quantitative Ratio Abstained — Missing Metadata)",
                        title_ar="تشخيص الأملاح الذائبة والتوصيلية (امتناع عن حساب النسبة لغياب البيانات الوصفية)",
                        triggering_measurements={
                            "tds": f"{tds_m.normalized_value} mg/L ({tds_m.sampling_point})",
                            "conductivity": f"{ec_m.normalized_value} uS/cm ({ec_m.sampling_point})",
                            "missing_metadata": missing_meta,
                        },
                        evidence_source="APHA Standard Methods (2510 Conductivity / 2540 Solids) & WHO GDWQ 4th Ed.",
                        evidence_classification="INSUFFICIENT_EVIDENCE",
                        explanation_en=(
                            f"Paired TDS ({tds_m.normalized_value} mg/L) and electrical conductivity ({ec_m.normalized_value} uS/cm) were recorded at '{tds_m.sampling_point}', "
                            f"but quantitative TDS/EC ratio interpretation is withheld because {', '.join(missing_meta)} is undocumented. "
                            "Probe-derived TDS already embeds a fixed multiplier, whereas uncompensated EC varies ~2% per degC."
                        ),
                        explanation_ar=(
                            f"تم رصد قراءتين مقترنتين لـ TDS ({tds_m.normalized_value} mg/L) والتوصيلية ({ec_m.normalized_value} uS/cm) عند '{tds_m.sampling_point}'، "
                            f"ولكن تم الامتناع عن حساب النسبة الكمية لغياب: {', '.join(missing_meta)}."
                        ),
                        limitations_en="Quantitative TDS/EC heuristic requires documented temperature/reference temperature and TDS measurement method; neither parameter identifies specific ions or regulatory compliance.",
                        limitations_ar="يتطلب التفسير الكمي للنسبة توثيق درجة الحرارة/الحرارة المرجعية وطريقة قياس TDS؛ ولا يكشف أي منهما هوية الأيونات أو المطابقة التنظيمية.",
                        suggested_additional_measurements=["reference_temperature_c", "tds measurement_method", "ion-specific laboratory panel"],
                    )
                )
            else:
                ratio = round(float(tds_m.normalized_value) / float(ec_m.normalized_value), 4)
                in_optional_heuristic = 0.50 <= ratio <= 0.85
                temp_desc = (
                    f"ref {ec_m.reference_temperature_c} C"
                    if ec_m.reference_temperature_c is not None
                    else (
                        f"ref {tds_m.reference_temperature_c} C"
                        if tds_m.reference_temperature_c is not None
                        else f"measured {same_sp_temp[0].normalized_value} C"
                    )
                )
                heuristic_note_en = (
                    "falls within the optional 0.50-0.85 dilute-bicarbonate freshwater heuristic band."
                    if in_optional_heuristic
                    else "falls outside the optional 0.50-0.85 freshwater heuristic band (which can occur naturally in high-silica, organic-rich, or high-sulfate/chloride waters; the measurements remain valid)."
                )
                heuristic_note_ar = (
                    "تقع ضمن النطاق الاستكشافي الاختياري (0.50-0.85) للمياه العذبة البيكربوناتية."
                    if in_optional_heuristic
                    else "تقع خارج النطاق الاستكشافي الاختياري (0.50-0.85) وقد يحدث ذلك طبيعياً في المياه الغنية بالسيليكا أو الكبريتات/الكلوريدات؛ القياسات تظل صالحة علمياً."
                )
                interpretations.append(
                    EngineeringInterpretationItem(
                        rule_id="ENG-IONIC-001",
                        title_en="Paired TDS / EC Optional Heuristic Diagnostic",
                        title_ar="التشخيص الاستكشافي الاختياري لنسبة الأملاح الذائبة إلى التوصيلية",
                        triggering_measurements={
                            "tds": f"{tds_m.normalized_value} mg/L ({tds_m.sampling_point})",
                            "tds_method": tds_m.measurement_method,
                            "conductivity": f"{ec_m.normalized_value} uS/cm ({ec_m.sampling_point})",
                            "temperature_basis": temp_desc,
                            "optional_heuristic_tds_to_ec_ratio": ratio,
                            "within_optional_0_50_to_0_85_heuristic": in_optional_heuristic,
                        },
                        evidence_source="APHA Standard Methods (2510 Conductivity / 2540 Solids) & WHO GDWQ 4th Ed.",
                        evidence_classification="ENGINEERING_REFERENCE",
                        explanation_en=(
                            f"At '{tds_m.sampling_point}' ({temp_desc}; TDS method: {tds_m.measurement_method}), "
                            f"paired TDS ({tds_m.normalized_value} mg/L) and conductivity ({ec_m.normalized_value} uS/cm) "
                            f"yield an empirical ratio of {ratio}, which {heuristic_note_en} "
                            "0.50-0.85 is an optional heuristic rather than a universal validity, safety, or compliance threshold."
                        ),
                        explanation_ar=(
                            f"عند '{tds_m.sampling_point}' ({temp_desc}؛ طريقة TDS: {tds_m.measurement_method})، "
                            f"تعطي قراءتا TDS ({tds_m.normalized_value} mg/L) والتوصيلية ({ec_m.normalized_value} uS/cm) "
                            f"نسبة تجريبية {ratio} وهي {heuristic_note_ar} هذا النطاق مؤشر استكشافي اختياري وليس معيار صلاحية أو أمان."
                        ),
                        limitations_en="Optional heuristic only; never converts conductivity to TDS automatically, never invalidates measurements outside 0.50-0.85, and never infers dissolved-ion identity or regulatory compliance.",
                        limitations_ar="مؤشر استكشافي اختياري فقط؛ لا يحوّل التوصيلية إلى TDS تلقائياً ولا يبطل القياسات خارج 0.50-0.85 ولا يحدد هوية الأيونات أو المطابقة التنظيمية.",
                        suggested_additional_measurements=["alkalinity", "ion-specific laboratory panel"],
                    )
                )

    return interpretations