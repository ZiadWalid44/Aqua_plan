"""Canonical Parameter & Unit Registry with explicit conversion semantics and per-dataset domains."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Literal


@dataclass(frozen=True)
class UnitConversionSpec:
    canonical_unit: str
    rule_name: str
    formula_text: str
    assumption_note: str
    classification: Literal["EXACT", "CONDITIONAL"]
    convert: Callable[[float], float]


@dataclass(frozen=True)
class DatasetDomainEnvelope:
    dataset_code: str
    sampling_points: tuple[str, ...]
    min_val: float
    max_val: float
    citation: str


@dataclass(frozen=True)
class ParameterSpec:
    parameter_code: str
    display_name_en: str
    display_name_ar: str
    canonical_unit: str
    accepted_units: dict[str, UnitConversionSpec]
    prohibited_units: dict[str, str]
    physical_min: float
    physical_max: float
    dataset_domains: tuple[DatasetDomainEnvelope, ...]
    applicable_sampling_points: tuple[str, ...]
    stage2_raw_column: str | None
    stage2_treated_column: str | None
    scientific_limitations_en: str
    scientific_limitations_ar: str


PARAMETER_REGISTRY: dict[str, ParameterSpec] = {
    "turbidity": ParameterSpec(
        parameter_code="turbidity",
        display_name_en="Turbidity",
        display_name_ar="العكارة",
        canonical_unit="NTU",
        accepted_units={
            "NTU": UnitConversionSpec("NTU", "identity_NTU", "v_out = v_in", "Exact nephelometric identity (US EPA 180.1 white-light 90-deg scatter).", "EXACT", lambda v: v),
            "ntu": UnitConversionSpec("NTU", "identity_NTU", "v_out = v_in", "Exact nephelometric identity (US EPA 180.1 white-light 90-deg scatter).", "EXACT", lambda v: v),
            "FNU": UnitConversionSpec(
                "NTU",
                "FNU_numerical_1to1_method_distinct",
                "v_out = v_in (numerical 1:1; optical method distinct)",
                "Numerical 1:1 equivalence applies on formazin calibration standards when documented as ISO 7027 90-deg nephelometry (860 nm); optical method comparability with US EPA 180.1 (white light) is not guaranteed on colored or coarse suspensions.",
                "CONDITIONAL",
                lambda v: v,
            ),
        },
        prohibited_units={
            "FAU": "Formazin Attenuation Units (FAU, transmitted-light attenuation rather than 90-degree nephelometric scatter) are prohibited from interchange with NTU/FNU.",
            "fau": "Formazin Attenuation Units (FAU, transmitted-light attenuation rather than 90-degree nephelometric scatter) are prohibited from interchange with NTU/FNU.",
            "mg/L": "Gravimetric suspended solids (mg/L) cannot be converted to optical NTU without site-specific sediment calibration.",
            "ppm": "Mass concentration (ppm) cannot be converted to optical NTU.",
        },
        physical_min=0.0,
        physical_max=10_000.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-001", ("raw_intake",), 7.20, 43.71, "DS-001 full-scale raw intake range (7.20-43.71 NTU)"),
            DatasetDomainEnvelope("DS-001", ("clarified_outlet",), 0.35, 1.85, "DS-001 sedimentation effluent range (0.35-1.85 NTU)"),
            DatasetDomainEnvelope("DS-001", ("filtered_outlet",), 0.05, 0.19, "DS-001 sand filter effluent range (0.05-0.19 NTU)"),
            DatasetDomainEnvelope("DS-005", ("raw_intake",), 1.0, 1_200.0, "DS-005 Baghdad stations raw turbidity range"),
            DatasetDomainEnvelope("DS-005", ("treated_outlet", "distribution_network"), 0.1, 25.0, "DS-005 Baghdad stations final turbidity range"),
        ),
        applicable_sampling_points=("raw_intake", "clarified_outlet", "filtered_outlet", "treated_outlet", "distribution_network", "jar_test_beaker"),
        stage2_raw_column="raw_turbidity_ntu",
        stage2_treated_column="final_turbidity_ntu",
        scientific_limitations_en="Optical surrogate for suspended particulates; does not measure pathogen viability or dissolved contaminants. ISO 7027 FNU numerical 1:1 equivalence is distinct from cross-instrument optical comparability; FAU is excluded.",
        scientific_limitations_ar="مؤشر بصري للمواد العالقة ولا يقيس الكائنات الممرضة أو الملوثات الذائبة. التكافؤ العددي 1:1 لوحدة FNU (ISO 7027) يختلف عن تطابق الاستجابة البصرية للأجهزة، ووحدة FAU مرفوضة.",
    ),
    "ph": ParameterSpec(
        parameter_code="ph",
        display_name_en="pH",
        display_name_ar="الأس الهيدروجيني (pH)",
        canonical_unit="pH_units",
        accepted_units={
            "pH_units": UnitConversionSpec("pH_units", "identity_pH", "v_out = v_in", "Exact hydrogen-ion activity scale.", "EXACT", lambda v: v),
            "pH": UnitConversionSpec("pH_units", "identity_pH", "v_out = v_in", "Exact hydrogen-ion activity scale.", "EXACT", lambda v: v),
            "SU": UnitConversionSpec("pH_units", "identity_pH_SU", "v_out = v_in", "Standard Units (pH) exact identity.", "EXACT", lambda v: v),
        },
        prohibited_units={},
        physical_min=0.0,
        physical_max=14.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-001", ("raw_intake",), 7.59, 8.28, "DS-001 raw intake pH range (7.59-8.28)"),
            DatasetDomainEnvelope("DS-005", ("raw_intake", "treated_outlet", "distribution_network"), 6.5, 8.6, "DS-005 Baghdad stations pH range"),
            DatasetDomainEnvelope("DS-009", ("raw_intake",), 7.4, 8.5, "DS-009 Nile baseline pH range (mean 8.05)"),
        ),
        applicable_sampling_points=("raw_intake", "clarified_outlet", "filtered_outlet", "treated_outlet", "distribution_network", "jar_test_beaker"),
        stage2_raw_column="raw_ph",
        stage2_treated_column="final_ph",
        scientific_limitations_en="Logarithmic hydrogen-ion activity; governs dilute aqueous HOCl/OCl- equilibrium approximation and metal-salt hydrolysis, but does not measure buffering capacity without alkalinity.",
        scientific_limitations_ar="يقيس نشاط أيون الهيدروجين ويتحكم في تقريب توازن الكلور والترويب، لكنه لا يحدد السعة التنظيمية دون قياس القلوية.",
    ),
    "temperature": ParameterSpec(
        parameter_code="temperature",
        display_name_en="Water Temperature",
        display_name_ar="درجة حرارة المياه",
        canonical_unit="C",
        accepted_units={
            "C": UnitConversionSpec("C", "identity_Celsius", "T_C = T_in", "Exact Celsius identity.", "EXACT", lambda v: v),
            "°C": UnitConversionSpec("C", "identity_Celsius", "T_C = T_in", "Exact Celsius identity.", "EXACT", lambda v: v),
            "degC": UnitConversionSpec("C", "identity_Celsius", "T_C = T_in", "Exact Celsius identity.", "EXACT", lambda v: v),
            "K": UnitConversionSpec("C", "kelvin_to_celsius", "T_C = T_K - 273.15", "Exact thermodynamic Kelvin offset.", "EXACT", lambda v: v - 273.15),
            "F": UnitConversionSpec("C", "fahrenheit_to_celsius", "T_C = (T_F - 32) * 5 / 9", "Exact linear Fahrenheit conversion.", "EXACT", lambda v: (v - 32.0) * 5.0 / 9.0),
        },
        prohibited_units={},
        physical_min=-2.0,
        physical_max=50.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-001", ("raw_intake",), 4.0, 32.2, "DS-001 observed water temperature range (4.0-32.2 C)"),
            DatasetDomainEnvelope("DS-005", ("raw_intake", "treated_outlet"), 8.0, 35.0, "DS-005 Baghdad stations temperature range"),
        ),
        applicable_sampling_points=("raw_intake", "clarified_outlet", "filtered_outlet", "treated_outlet", "distribution_network"),
        stage2_raw_column="raw_temperature_c",
        stage2_treated_column=None,
        scientific_limitations_en="Influences viscosity, hydrolysis kinetics, HOCl pKa, and chlorine decay continuously; DS-001 temperature unit is inferred_unverified.",
        scientific_limitations_ar="تؤثر على اللزوجة وحركية التفاعلات وثابت تفكك الكلور بشكل مستمر؛ وحدة الحرارة في DS-001 مصنفة كـ inferred_unverified.",
    ),
    "tds": ParameterSpec(
        parameter_code="tds",
        display_name_en="Total Dissolved Solids (TDS)",
        display_name_ar="إجمالي الأملاح الذائبة (TDS)",
        canonical_unit="mg/L",
        accepted_units={
            "mg/L": UnitConversionSpec("mg/L", "identity_mg_L", "v_out = v_in", "Exact mass-per-volume identity.", "EXACT", lambda v: v),
            "g/L": UnitConversionSpec("mg/L", "g_L_to_mg_L", "v_out = v_in * 1000", "Exact SI metric prefix scaling.", "EXACT", lambda v: v * 1000.0),
            "ppm": UnitConversionSpec(
                "mg/L",
                "ppm_to_mg_L_dilute_aqueous",
                "v_out = v_in * 1.0 (dilute aqueous)",
                "Conditional on dilute aqueous density rho ~ 1.000 kg/L; diverges in high-salinity waters where rho > 1.005 kg/L.",
                "CONDITIONAL",
                lambda v: v,
            ),
        },
        prohibited_units={
            "uS/cm": "Electrical conductivity (uS/cm) cannot be converted to TDS (mg/L) without a site-calibrated empirical factor.",
            "mS/cm": "Electrical conductivity (mS/cm) cannot be converted to TDS (mg/L) without a site-calibrated empirical factor.",
        },
        physical_min=0.0,
        physical_max=50_000.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-005", ("raw_intake", "treated_outlet", "distribution_network"), 150.0, 1_500.0, "DS-005 Baghdad stations TDS range"),
            DatasetDomainEnvelope("DS-009", ("raw_intake",), 120.0, 320.0, "DS-009 Nile baseline TDS range (mean 188.9 mg/L)"),
        ),
        applicable_sampling_points=("raw_intake", "treated_outlet", "distribution_network"),
        stage2_raw_column="raw_tds_mg_l",
        stage2_treated_column="final_tds_mg_l",
        scientific_limitations_en="Bulk dissolved solids metric (gravimetric evaporation residue vs. probe-calculated); cannot distinguish specific ions or regulatory compliance.",
        scientific_limitations_ar="مقياس إجمالي للأملاح الذائبة (وزني بالتبخير أو محسوب بالمسبار) ولا يميز الأيونات الفردية أو المطابقة التنظيمية.",
    ),
    "conductivity": ParameterSpec(
        parameter_code="conductivity",
        display_name_en="Electrical Conductivity",
        display_name_ar="التوصيلية الكهربائية",
        canonical_unit="uS/cm",
        accepted_units={
            "uS/cm": UnitConversionSpec("uS/cm", "identity_uS_cm", "v_out = v_in", "Exact SI conductance per cm identity.", "EXACT", lambda v: v),
            "µS/cm": UnitConversionSpec("uS/cm", "identity_uS_cm", "v_out = v_in", "Exact SI conductance per cm identity.", "EXACT", lambda v: v),
            "mS/cm": UnitConversionSpec("uS/cm", "mS_cm_to_uS_cm", "v_out = v_in * 1000", "Exact SI metric prefix scaling (1 mS/cm = 1000 uS/cm).", "EXACT", lambda v: v * 1000.0),
        },
        prohibited_units={
            "mg/L": "Mass concentration (mg/L TDS) cannot be converted to electrical conductivity (uS/cm) without site-specific calibration.",
            "ppm": "Mass concentration (ppm) cannot be converted to electrical conductivity (uS/cm).",
        },
        physical_min=0.0,
        physical_max=100_000.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-005", ("raw_intake", "treated_outlet", "distribution_network"), 220.0, 2_500.0, "DS-005 Baghdad stations conductivity range"),
        ),
        applicable_sampling_points=("raw_intake", "treated_outlet", "distribution_network"),
        stage2_raw_column="raw_conductivity_us_cm",
        stage2_treated_column="final_conductivity_us_cm",
        scientific_limitations_en="Measures temperature-dependent bulk ionic conductance (typically referenced to 25 C); never converted automatically to TDS without site calibration.",
        scientific_limitations_ar="تقيس التوصيل الأيوني الكلي المعتمد على الحرارة (عادة المرجعة إلى 25 °م) ولا تُحوّل تلقائياً إلى TDS بدون معايرة موقعية.",
    ),
    "ammonia_nitrogen": ParameterSpec(
        parameter_code="ammonia_nitrogen",
        display_name_en="Ammonia Nitrogen (NH3-N)",
        display_name_ar="النيتروجين الأمونيومي (NH3-N)",
        canonical_unit="mg/L_as_N",
        accepted_units={
            "mg/L_as_N": UnitConversionSpec("mg/L_as_N", "identity_mg_L_N", "v_out = v_in", "Exact nitrogen-basis identity.", "EXACT", lambda v: v),
            "mg/L": UnitConversionSpec(
                "mg/L_as_N",
                "bare_mg_L_assumed_as_N",
                "v_out = v_in (assumed N-basis)",
                "Conditional: bare 'mg/L' is interpreted as mg/L as N per DS-001 convention; do not pass mg/L as NH3 under bare 'mg/L'.",
                "CONDITIONAL",
                lambda v: v,
            ),
            "ug/L_as_N": UnitConversionSpec("mg/L_as_N", "ug_L_N_to_mg_L_N", "v_out = v_in * 0.001", "Exact metric scaling on nitrogen basis.", "EXACT", lambda v: v * 0.001),
            "ug/L": UnitConversionSpec(
                "mg/L_as_N",
                "bare_ug_L_assumed_as_N",
                "v_out = v_in * 0.001 (assumed N-basis)",
                "Conditional: bare 'ug/L' scaled assuming nitrogen basis (as N).",
                "CONDITIONAL",
                lambda v: v * 0.001,
            ),
            "mg/L_as_NH3": UnitConversionSpec(
                "mg/L_as_N",
                "molecular_NH3_to_NH3_N",
                "v_N = v_NH3 * (14.007 / 17.031)",
                "Exact stoichiometric conversion from molecular NH3 mass (17.031 g/mol) to elemental N mass (14.007 g/mol).",
                "EXACT",
                lambda v: v * (14.007 / 17.031),
            ),
        },
        prohibited_units={},
        physical_min=0.0,
        physical_max=100.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-001", ("raw_intake",), 0.04, 0.63, "DS-001 raw intake Ammonia Nitrogen range (0.04-0.63 mg/L inferred_unverified)"),
        ),
        applicable_sampling_points=("raw_intake", "treated_outlet"),
        stage2_raw_column="raw_ammonia_n_mg_l",
        stage2_treated_column=None,
        scientific_limitations_en="Reported strictly as elemental nitrogen (mg/L as N = 0.82244 * mg/L as NH3). Potential chloramine interaction applies when chlorine is present or applied; does not compute chlorine demand or breakpoint dose.",
        scientific_limitations_ar="يُقاس على أساس النيتروجين العنصري؛ التفاعل المحتمل مع الكلور مشروط بوجود أو إضافة الكلور ولا يحسب طلب الكلور أو جرعة الكلورة الحدية.",
    ),
    "alkalinity": ParameterSpec(
        parameter_code="alkalinity",
        display_name_en="Total Alkalinity",
        display_name_ar="القلوية الكلية",
        canonical_unit="mg/L_as_CaCO3",
        accepted_units={
            "mg/L_as_CaCO3": UnitConversionSpec("mg/L_as_CaCO3", "identity_mg_L_CaCO3", "v_out = v_in", "Exact CaCO3 equivalent basis.", "EXACT", lambda v: v),
            "mg/L": UnitConversionSpec(
                "mg/L_as_CaCO3",
                "bare_mg_L_assumed_as_CaCO3",
                "v_out = v_in (assumed CaCO3 basis)",
                "Conditional: bare 'mg/L' interpreted as mg/L as CaCO3 per DS-005 standard water-treatment convention.",
                "CONDITIONAL",
                lambda v: v,
            ),
        },
        prohibited_units={
            "meq/L": "Milliequivalents per liter (meq/L) requires explicit 50.04 mg CaCO3/meq conversion rule not yet enabled.",
        },
        physical_min=0.0,
        physical_max=2_000.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-005", ("raw_intake", "treated_outlet"), 60.0, 350.0, "DS-005 Baghdad stations alkalinity range"),
        ),
        applicable_sampling_points=("raw_intake", "clarified_outlet", "treated_outlet"),
        stage2_raw_column="raw_alkalinity_mg_l",
        stage2_treated_column="final_alkalinity_mg_l",
        scientific_limitations_en="Provides acid-neutralizing buffering capacity during metal-salt coagulation; insufficient alkalinity causes pH depression.",
        scientific_limitations_ar="توفر السعة التنظيمية لمعادلة الحموضة أثناء الترويب بالأملاح المعدنية؛ نقصها يؤدي لانخفاض pH.",
    ),
    "aluminum": ParameterSpec(
        parameter_code="aluminum",
        display_name_en="Residual Aluminum",
        display_name_ar="الألومنيوم المتبقي",
        canonical_unit="mg/L",
        accepted_units={
            "mg/L": UnitConversionSpec("mg/L", "identity_mg_L", "v_out = v_in", "Exact mass concentration.", "EXACT", lambda v: v),
            "ug/L": UnitConversionSpec("mg/L", "ug_L_to_mg_L", "v_out = v_in * 0.001", "Exact SI metric scaling.", "EXACT", lambda v: v * 0.001),
        },
        prohibited_units={},
        physical_min=0.0,
        physical_max=20.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-005", ("raw_intake", "treated_outlet", "distribution_network"), 0.0, 0.5, "DS-005 Baghdad stations aluminum range"),
        ),
        applicable_sampling_points=("raw_intake", "filtered_outlet", "treated_outlet", "distribution_network"),
        stage2_raw_column=None,
        stage2_treated_column="residual_aluminum_mg_l",
        scientific_limitations_en="Elevated treated aluminum may reflect coagulation pH mismatch or floc carryover; Decree 182/2025 limit is PENDING_OCR_VERIFICATION.",
        scientific_limitations_ar="ارتفاع الألومنيوم المعالج قد يعكس عدم ضبط pH الترويب أو تسرب الندف؛ حد القرار 182/2025 في حالة PENDING_OCR_VERIFICATION.",
    ),
    "chlorine_residual": ParameterSpec(
        parameter_code="chlorine_residual",
        display_name_en="Free Residual Chlorine (HOCl + OCl-)",
        display_name_ar="الكلور المتبقي الحر",
        canonical_unit="mg/L",
        accepted_units={
            "mg/L": UnitConversionSpec("mg/L", "identity_mg_L", "v_out = v_in", "Exact free residual chlorine as Cl2.", "EXACT", lambda v: v),
            "ppm": UnitConversionSpec(
                "mg/L",
                "ppm_to_mg_L_dilute_aqueous",
                "v_out = v_in * 1.0 (dilute aqueous)",
                "Conditional on dilute aqueous density rho ~ 1.000 kg/L.",
                "CONDITIONAL",
                lambda v: v,
            ),
        },
        prohibited_units={},
        physical_min=0.0,
        physical_max=25.0,
        dataset_domains=(
            DatasetDomainEnvelope("DS-005", ("treated_outlet", "distribution_network"), 0.0, 5.0, "DS-005 Baghdad stations final free chlorine range"),
        ),
        applicable_sampling_points=("treated_outlet", "distribution_network"),
        stage2_raw_column=None,
        stage2_treated_column="free_chlorine_mg_l",
        scientific_limitations_en="Strictly free residual chlorine (HOCl + OCl-); never interchangeable with applied chlorine dose or combined chloramines. Decree 182/2025 limit is PENDING_OCR_VERIFICATION.",
        scientific_limitations_ar="يمثل الكلور المتبقي الحر فقط ولا يُخلط بجرعة الكلور المضافة أو الكلورامينات؛ حد القرار 182/2025 في حالة PENDING_OCR_VERIFICATION.",
    ),
}

STAGE2_TO_ASSESSMENT_MAP: dict[str, tuple[str, str, str]] = {
    "raw_turbidity_ntu": ("turbidity", "raw_intake", "raw_turbidity_ntu"),
    "clarified_turbidity_ntu": ("turbidity", "clarified_outlet", "clarified_turbidity_ntu"),
    "filtered_turbidity_ntu": ("turbidity", "filtered_outlet", "filtered_turbidity_ntu"),
    "final_turbidity_ntu": ("turbidity", "treated_outlet", "final_turbidity_ntu"),
    "raw_ph": ("ph", "raw_intake", "raw_ph"),
    "final_ph": ("ph", "treated_outlet", "final_ph"),
    "raw_temperature_c": ("temperature", "raw_intake", "raw_temperature_c"),
    "raw_tds_mg_l": ("tds", "raw_intake", "raw_tds_mg_l"),
    "final_tds_mg_l": ("tds", "treated_outlet", "final_tds_mg_l"),
    "raw_conductivity_us_cm": ("conductivity", "raw_intake", "raw_conductivity_us_cm"),
    "final_conductivity_us_cm": ("conductivity", "treated_outlet", "final_conductivity_us_cm"),
    "raw_ammonia_n_mg_l": ("ammonia_nitrogen", "raw_intake", "raw_ammonia_n_mg_l"),
    "raw_alkalinity_mg_l": ("alkalinity", "raw_intake", "raw_alkalinity_mg_l"),
    "final_alkalinity_mg_l": ("alkalinity", "treated_outlet", "final_alkalinity_mg_l"),
    "residual_aluminum_mg_l": ("aluminum", "treated_outlet", "residual_aluminum_mg_l"),
    "free_chlorine_mg_l": ("chlorine_residual", "treated_outlet", "free_chlorine_mg_l"),
}