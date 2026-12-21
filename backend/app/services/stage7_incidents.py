"""Stage 7: Offline Community Complaints & Incident Response Simulation Engine.

Strictly simulated demonstration for:
- Station: Sharqia Central Water Treatment Station (Sharqia, Egypt)
- Villages: Al-Noor (Zone A), Al-Amal (Zone B), Al-Salam (Zone C)
No real GIS coordinates, no external APIs, no ML models, no automatic merging.
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
import html
import io
from typing import Any
import uuid

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.database.stage7_models import (
    CommunityComplaint,
    CommunityIncident,
    IncidentLabTest,
    IncidentTimelineEvent,
)

STATION_INFO = {
    "station_name": "Sharqia Central Water Treatment Station",
    "governorate": "Sharqia, Egypt",
    "is_simulated": True,
    "simulation_notice": "Official Operations & Quality Control Incident Record — Sharqia Central Water Treatment Station",
}

SIMULATED_VILLAGES: dict[str, dict[str, Any]] = {
    "zone_a": {
        "code": "zone_a",
        "name_en": "Al-Noor Village – Service Zone A",
        "name_ar": "قرية النور – نطاق خدمة أ",
        "pipe_label": "Main Feeder North (Simulated)",
        "is_simulated": True,
    },
    "zone_b": {
        "code": "zone_b",
        "name_en": "Al-Amal Village – Service Zone B",
        "name_ar": "قرية الأمل – نطاق خدمة ب",
        "pipe_label": "Central Trunk Line (Simulated)",
        "is_simulated": True,
    },
    "zone_c": {
        "code": "zone_c",
        "name_en": "Al-Salam Village – Service Zone C",
        "name_ar": "قرية السلام – نطاق خدمة ج",
        "pipe_label": "South Branch Line (Simulated)",
        "is_simulated": True,
    },
}

ALLOWED_CATEGORIES = {
    "discoloration",
    "odor",
    "taste",
    "turbidity",
    "contamination",
    "interruption_pressure",
    "other",
}

INCIDENT_STATUSES = [
    "New",
    "Under Review",
    "Laboratory Tests Requested",
    "Awaiting Results",
    "Engineering Assessment",
    "Resolved",
    "Closed",
]

ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "New": {"Under Review", "Engineering Assessment", "Resolved", "Closed"},
    "Under Review": {"Laboratory Tests Requested", "Engineering Assessment", "Resolved", "Closed"},
    "Laboratory Tests Requested": {"Awaiting Results", "Engineering Assessment", "Resolved", "Closed"},
    "Awaiting Results": {"Engineering Assessment", "Resolved", "Closed"},
    "Engineering Assessment": {"Laboratory Tests Requested", "Resolved", "Closed"},
    "Resolved": {"Closed", "Under Review"},
    "Closed": set(),
}

ALLOWED_LAB_STATUSES = {
    "Suggested",
    "Requested",
    "Sample Collected",
    "Result Received",
    "Reviewed",
}

DS001_DISCLAIMER = (
    "DS-001 historical dosage predictions are NOT optimal dosages, NOT Egypt-specific validation, "
    "and CANNOT be used as proof of potability, microbiological safety, or regulatory compliance."
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return _utcnow()
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def evaluate_triage_priority(
    category: str,
    affected_households: int | None,
    description: str,
) -> tuple[str, str]:
    """Deterministic local rules engine for suggested complaint priority."""
    households = affected_households or 0
    desc_lower = description.lower()

    if category == "contamination":
        return (
            "Critical",
            "Suspected contamination requires urgent human review and targeted microbiological/chemical confirmation.",
        )

    if category in {"discoloration", "turbidity"}:
        if households >= 25 or any(k in desc_lower for k in ("hospital", "school", "مستشفى", "مدرسة")):
            return (
                "High",
                f"Visible {category} affecting {households or 'sensitive'} households/sites warrants expedited field screening.",
            )
        return (
            "Medium",
            f"Localized {category} report; review raw/filtered turbidity and schedule field screening.",
        )

    if category in {"odor", "taste"}:
        if households >= 40:
            return (
                "High",
                f"Widespread {category} complaint ({households} households); investigate source water and disinfection residual.",
            )
        return (
            "Medium",
            f"Reported {category} anomaly; check pH, residual disinfectant, and context-relevant parameters.",
        )

    if category == "interruption_pressure":
        if households >= 30:
            return (
                "High",
                f"Low pressure/interruption across {households} households; prioritize distribution hydraulic & valve checks.",
            )
        return (
            "Medium",
            "Distribution pressure/flow complaint; route to hydraulic pressure check rather than water-quality lab panels.",
        )

    if households >= 25:
        return ("Medium", f"General complaint affecting {households} households; requires operator review.")
    return ("Low", "General or isolated report; log for routine operator review.")


def find_similar_complaints(
    db: Session,
    village_code: str,
    category: str,
    observed_at: datetime,
    exclude_complaint_id: int | None = None,
    window_hours: int = 24,
) -> list[dict[str, Any]]:
    """Find open/unmerged complaints in the same village & category within the configured time window."""
    obs = _ensure_utc(observed_at)
    start_dt = obs - timedelta(hours=window_hours)
    end_dt = obs + timedelta(hours=window_hours)

    q = (
        db.query(CommunityComplaint)
        .filter(
            CommunityComplaint.village_code == village_code,
            CommunityComplaint.category == category,
            CommunityComplaint.incident_id.is_(None),
            CommunityComplaint.observed_at >= start_dt,
            CommunityComplaint.observed_at <= end_dt,
        )
        .order_by(CommunityComplaint.observed_at.desc())
    )
    if exclude_complaint_id is not None:
        q = q.filter(CommunityComplaint.id != exclude_complaint_id)

    matches = q.all()
    return [
        {
            "id": c.id,
            "complaint_ref": c.complaint_ref,
            "village_code": c.village_code,
            "category": c.category,
            "observed_at": c.observed_at.isoformat(),
            "affected_households": c.affected_households,
            "description": c.description,
            "match_reason": f"Same village ({village_code}) and category ({category}) within ±{window_hours}h window.",
        }
        for c in matches
    ]


def generate_suggested_lab_tests(
    incident: CommunityIncident,
    categories: set[str],
    combined_descriptions: str,
) -> list[IncidentLabTest]:
    """Generate deterministic simulation test recommendations without inventing limits or results."""
    desc_lower = combined_descriptions.lower()
    sampling_point = f"{incident.village_label} – Distribution Tap & Feeder Point (Simulated)"
    suggestions: list[IncidentLabTest] = []

    def _add(name: str, scope: str, reason: str, priority: str) -> None:
        if any(s.test_name == name for s in suggestions):
            return
        suggestions.append(
            IncidentLabTest(
                incident_id=incident.id,
                test_name=name,
                test_scope=scope,
                reason=reason,
                sampling_point=sampling_point,
                priority=priority,
                status="Suggested",
                engineer_decision="Pending",
                is_simulated=True,
            )
        )

    if "discoloration" in categories or "turbidity" in categories:
        _add(
            "Turbidity (Field Nephelometer)",
            "field_screening",
            "Rapid field screening for suspended particulates causing discoloration/turbidity.",
            "High",
        )
        _add(
            "Apparent & True Color + pH",
            "laboratory_confirmation",
            "Confirm visual discoloration characteristics and pH stability in laboratory.",
            "Medium",
        )
        if any(k in desc_lower for k in ("rust", "brown", "red", "yellow", "metallic", "صدأ", "بني", "أصفر")):
            _add(
                "Total Iron & Manganese (Targeted)",
                "laboratory_confirmation",
                "Targeted metallic check prompted by rust/brownish discoloration description.",
                "Medium",
            )

    if "odor" in categories or "taste" in categories:
        _add(
            "Threshold Odor / Taste & pH Screening",
            "field_screening",
            "Initial sensory and pH screening at affected distribution zone.",
            "Medium",
        )
        if any(k in desc_lower for k in ("ammonia", "sewage", "rotten", "chlorine", "أمونيا", "كلور", "كريهة")):
            _add(
                "Ammonia-Nitrogen (NH3-N) & Free Residual Chlorine",
                "laboratory_confirmation",
                "Targeted chemical confirmation based on reported odor/taste context.",
                "High",
            )

    if "contamination" in categories:
        _add(
            "Urgent Field Screening (Residual Disinfectant, pH, Turbidity)",
            "field_screening",
            "Immediate field indicators while awaiting microbiological laboratory confirmation.",
            "Critical",
        )
        _add(
            "Targeted Microbiological Confirmation (Total Coliform / E. coli)",
            "laboratory_confirmation",
            "Laboratory microbiological confirmation required for suspected contamination report.",
            "Critical",
        )

    if "interruption_pressure" in categories:
        _add(
            "Distribution Line Pressure & Flow Check",
            "hydraulic_check",
            "Hydraulic pressure and valve/pump verification; water-quality lab panel not triggered by pressure alone.",
            "High",
        )

    if not suggestions:
        _add(
            "Basic Field Water-Quality Screening (pH, Turbidity)",
            "field_screening",
            "Baseline field screening pending operator review of general complaint.",
            "Low",
        )

    return suggestions


def add_timeline_event(
    db: Session,
    incident_id: int,
    event_type: str,
    description: str,
    detail_note: str | None = None,
) -> IncidentTimelineEvent:
    ev = IncidentTimelineEvent(
        incident_id=incident_id,
        event_type=event_type,
        description=description,
        detail_note=detail_note,
        occurred_at=_utcnow(),
    )
    db.add(ev)
    return ev


def create_complaint_record(
    db: Session,
    village_code: str,
    category: str,
    description: str,
    affected_households: int | None = None,
    observed_at: datetime | None = None,
    similarity_window_hours: int = 24,
) -> dict[str, Any]:
    if village_code not in SIMULATED_VILLAGES:
        raise ValueError(f"Unsupported village_code '{village_code}'. Choose one of {list(SIMULATED_VILLAGES)}.")
    if category not in ALLOWED_CATEGORIES:
        raise ValueError(f"Unsupported category '{category}'.")

    village = SIMULATED_VILLAGES[village_code]
    obs = _ensure_utc(observed_at)
    priority, reason = evaluate_triage_priority(category, affected_households, description)
    ref = f"CMP-SHQ-{uuid.uuid4().hex[:6].upper()}"

    complaint = CommunityComplaint(
        complaint_ref=ref,
        village_code=village_code,
        village_label=village["name_en"],
        category=category,
        description=description.strip(),
        affected_households=affected_households,
        observed_at=obs,
        suggested_priority=priority,
        priority_reason=reason,
        status="Open",
        is_simulated=True,
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)

    similar = find_similar_complaints(
        db=db,
        village_code=village_code,
        category=category,
        observed_at=obs,
        exclude_complaint_id=complaint.id,
        window_hours=similarity_window_hours,
    )

    return {
        "complaint": serialize_complaint(complaint),
        "similar_complaints": similar,
        "grouping_requires_human_confirmation": True,
        "simulation_notice": STATION_INFO["simulation_notice"],
    }


def create_confirmed_incident(
    db: Session,
    complaint_ids: list[int],
    title: str | None = None,
    reviewer_note: str | None = None,
) -> dict[str, Any]:
    """Create an incident only after explicit human confirmation of selected complaints."""
    if not complaint_ids:
        raise ValueError("At least one complaint_id must be confirmed to create an incident.")

    complaints = (
        db.query(CommunityComplaint)
        .filter(CommunityComplaint.id.in_(complaint_ids))
        .order_by(CommunityComplaint.observed_at.asc())
        .all()
    )
    if len(complaints) != len(set(complaint_ids)):
        raise ValueError("One or more specified complaint IDs were not found.")

    already_linked = [c.complaint_ref for c in complaints if c.incident_id is not None]
    if already_linked:
        raise ValueError(f"Complaints already linked to an incident: {', '.join(already_linked)}")

    villages = {c.village_code for c in complaints}
    if len(villages) > 1:
        raise ValueError("Cannot group complaints from different villages into a single village incident.")

    village_code = complaints[0].village_code
    village_label = complaints[0].village_label

    priority_rank = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    top_complaint = max(complaints, key=lambda c: priority_rank.get(c.suggested_priority, 1))
    categories = {c.category for c in complaints}
    combined_desc = " ".join(c.description for c in complaints)

    inc_ref = f"INC-SHQ-{uuid.uuid4().hex[:6].upper()}"
    incident = CommunityIncident(
        incident_ref=inc_ref,
        station_name=STATION_INFO["station_name"],
        village_code=village_code,
        village_label=village_label,
        title=(title or f"{village_label} – {', '.join(sorted(categories))} Investigation").strip(),
        priority=top_complaint.suggested_priority,
        priority_reason=top_complaint.priority_reason,
        status="Under Review",
        is_simulated=True,
    )
    db.add(incident)
    db.flush()

    for c in complaints:
        c.incident_id = incident.id
        c.status = "Linked to Incident"

    add_timeline_event(
        db,
        incident.id,
        "incident_created",
        f"Incident {inc_ref} created with human confirmation from {len(complaints)} complaint(s).",
        detail_note=reviewer_note,
    )
    if len(complaints) > 1:
        add_timeline_event(
            db,
            incident.id,
            "similar_complaints_grouped",
            f"Human-confirmed grouping of complaints: {', '.join(c.complaint_ref for c in complaints)}.",
        )

    suggested_tests = generate_suggested_lab_tests(incident, categories, combined_desc)
    for test in suggested_tests:
        db.add(test)

    add_timeline_event(
        db,
        incident.id,
        "laboratory_tests_suggested",
        f"Generated {len(suggested_tests)} laboratory & field test recommendation(s) based on complaint category.",
    )

    db.commit()
    db.refresh(incident)
    return serialize_incident_detail(db, incident)


def transition_incident_status(
    db: Session,
    incident_id: int,
    new_status: str,
    note: str | None = None,
    engineer_approval: str | None = None,
) -> dict[str, Any]:
    incident = db.get(CommunityIncident, incident_id)
    if not incident:
        raise ValueError("Incident not found.")
    if new_status not in INCIDENT_STATUSES:
        raise ValueError(f"Invalid status '{new_status}'.")
    if new_status != incident.status and new_status not in ALLOWED_STATUS_TRANSITIONS.get(incident.status, set()):
        raise ValueError(f"Transition from '{incident.status}' to '{new_status}' is not permitted.")

    old_status = incident.status
    incident.status = new_status
    if engineer_approval is not None:
        incident.engineer_approval = engineer_approval.strip() or None
    incident.updated_at = _utcnow()

    if engineer_approval is not None and engineer_approval.strip():
        incident.engineer_approval = engineer_approval.strip()

    if old_status != new_status:
        add_timeline_event(
            db,
            incident.id,
            "status_changed",
            f"Incident status changed from '{old_status}' to '{new_status}'.",
            detail_note=note,
        )
    elif incident.engineer_approval:
        add_timeline_event(
            db,
            incident.id,
            "engineer_signoff",
            f"Engineer review & sign-off recorded by {incident.engineer_approval}.",
            detail_note=note,
        )
    db.commit()
    db.refresh(incident)
    return serialize_incident_detail(db, incident)


def update_lab_test(
    db: Session,
    test_id: int,
    status: str | None = None,
    scheduled_for: datetime | None = None,
    result_value: str | None = None,
    result_unit: str | None = None,
    test_method: str | None = None,
    engineer_decision: str | None = None,
    decision_reason: str | None = None,
    responsible_person: str | None = None,
) -> dict[str, Any]:
    test = db.get(IncidentLabTest, test_id)
    if not test:
        raise ValueError("Laboratory test record not found.")

    changes: list[str] = []
    if status is not None:
        if status not in ALLOWED_LAB_STATUSES:
            raise ValueError(f"Invalid lab test status '{status}'.")
        test.status = status
        changes.append(f"status={status}")

    if scheduled_for is not None:
        test.scheduled_for = _ensure_utc(scheduled_for)
        changes.append(f"scheduled={test.scheduled_for.isoformat()}")

    if result_value is not None:
        test.result_value = result_value.strip() or None
        changes.append(f"result={test.result_value}")

    if result_unit is not None:
        test.result_unit = result_unit.strip() or None

    if test_method is not None:
        test.test_method = test_method.strip() or None

    if engineer_decision is not None:
        if engineer_decision not in {"Pending", "Accepted", "Rejected"}:
            raise ValueError("engineer_decision must be Pending, Accepted, or Rejected.")
        test.engineer_decision = engineer_decision
        changes.append(f"decision={engineer_decision}")

    if decision_reason is not None:
        test.decision_reason = decision_reason.strip() or None

    if responsible_person is not None:
        test.responsible_person = responsible_person.strip() or None

    test.updated_at = _utcnow()

    add_timeline_event(
        db,
        test.incident_id,
        "lab_test_updated",
        f"Lab/field check '{test.test_name}' updated ({', '.join(changes) or 'details updated'}).",
        detail_note=test.decision_reason,
    )
    db.commit()
    db.refresh(test)
    return serialize_lab_test(test)


def link_stage_references(
    db: Session,
    incident_id: int,
    linked_assessment_ref: str | None = None,
    linked_simulation_scenario: str | None = None,
    linked_forecast_ref: str | None = None,
    engineering_notes: str | None = None,
) -> dict[str, Any]:
    incident = db.get(CommunityIncident, incident_id)
    if not incident:
        raise ValueError("Incident not found.")

    if linked_assessment_ref is not None:
        incident.linked_assessment_ref = linked_assessment_ref.strip() or None
    if linked_simulation_scenario is not None:
        incident.linked_simulation_scenario = linked_simulation_scenario.strip() or None
    if linked_forecast_ref is not None:
        incident.linked_forecast_ref = linked_forecast_ref.strip() or None
    if engineering_notes is not None:
        incident.engineering_notes = engineering_notes.strip() or None
    incident.updated_at = _utcnow()

    add_timeline_event(
        db,
        incident.id,
        "engineering_assessment_linked",
        "Updated optional engineering assessment / treatment scenario / DS-001 forecast links.",
        detail_note=incident.engineering_notes,
    )
    db.commit()
    db.refresh(incident)
    return serialize_incident_detail(db, incident)


def get_operations_dashboard(db: Session) -> dict[str, Any]:
    total_complaints = db.query(func.count(CommunityComplaint.id)).scalar() or 0
    open_complaints = (
        db.query(func.count(CommunityComplaint.id))
        .filter(CommunityComplaint.incident_id.is_(None))
        .scalar()
        or 0
    )
    active_incidents = (
        db.query(func.count(CommunityIncident.id))
        .filter(CommunityIncident.status.notin_(["Resolved", "Closed"]))
        .scalar()
        or 0
    )
    high_priority_incidents = (
        db.query(func.count(CommunityIncident.id))
        .filter(
            CommunityIncident.priority.in_(["High", "Critical"]),
            CommunityIncident.status.notin_(["Resolved", "Closed"]),
        )
        .scalar()
        or 0
    )
    pending_lab_tests = (
        db.query(func.count(IncidentLabTest.id))
        .filter(IncidentLabTest.status.in_(["Suggested", "Requested", "Sample Collected"]))
        .scalar()
        or 0
    )
    resolved_incidents = (
        db.query(func.count(CommunityIncident.id))
        .filter(CommunityIncident.status.in_(["Resolved", "Closed"]))
        .scalar()
        or 0
    )

    by_category_rows = (
        db.query(CommunityComplaint.category, func.count(CommunityComplaint.id))
        .group_by(CommunityComplaint.category)
        .all()
    )
    by_status_rows = (
        db.query(CommunityIncident.status, func.count(CommunityIncident.id))
        .group_by(CommunityIncident.status)
        .all()
    )

    villages_summary = []
    for code, meta in SIMULATED_VILLAGES.items():
        c_count = (
            db.query(func.count(CommunityComplaint.id))
            .filter(CommunityComplaint.village_code == code)
            .scalar()
            or 0
        )
        active_inc = (
            db.query(func.count(CommunityIncident.id))
            .filter(
                CommunityIncident.village_code == code,
                CommunityIncident.status.notin_(["Resolved", "Closed"]),
            )
            .scalar()
            or 0
        )
        critical_inc = (
            db.query(func.count(CommunityIncident.id))
            .filter(
                CommunityIncident.village_code == code,
                CommunityIncident.priority.in_(["High", "Critical"]),
                CommunityIncident.status.notin_(["Resolved", "Closed"]),
            )
            .scalar()
            or 0
        )
        villages_summary.append(
            {
                **meta,
                "complaint_count": int(c_count),
                "active_incidents": int(active_inc),
                "high_priority_incidents": int(critical_inc),
                "indicator": "alert" if critical_inc > 0 else ("watch" if active_inc > 0 else "normal"),
            }
        )

    return {
        "station": STATION_INFO,
        "metrics": {
            "total_complaints": int(total_complaints),
            "open_complaints": int(open_complaints),
            "active_incidents": int(active_incidents),
            "high_priority_incidents": int(high_priority_incidents),
            "pending_lab_tests": int(pending_lab_tests),
            "resolved_incidents": int(resolved_incidents),
        },
        "distribution_by_category": {cat: int(cnt) for cat, cnt in by_category_rows},
        "incident_status_summary": {st: int(cnt) for st, cnt in by_status_rows},
        "schematic_villages": villages_summary,
    }


def serialize_complaint(c: CommunityComplaint) -> dict[str, Any]:
    return {
        "id": c.id,
        "complaint_ref": c.complaint_ref,
        "village_code": c.village_code,
        "village_label": c.village_label,
        "category": c.category,
        "description": c.description,
        "affected_households": c.affected_households,
        "observed_at": c.observed_at.isoformat(),
        "suggested_priority": c.suggested_priority,
        "priority_reason": c.priority_reason,
        "status": c.status,
        "incident_id": c.incident_id,
        "is_simulated": c.is_simulated,
        "created_at": c.created_at.isoformat(),
    }


def serialize_lab_test(t: IncidentLabTest) -> dict[str, Any]:
    return {
        "id": t.id,
        "incident_id": t.incident_id,
        "test_name": t.test_name,
        "test_scope": t.test_scope,
        "reason": t.reason,
        "sampling_point": t.sampling_point,
        "priority": t.priority,
        "scheduled_for": t.scheduled_for.isoformat() if t.scheduled_for else None,
        "status": t.status,
        "result_value": t.result_value,
        "result_unit": t.result_unit,
        "test_method": t.test_method,
        "engineer_decision": t.engineer_decision,
        "decision_reason": t.decision_reason,
        "responsible_person": t.responsible_person,
        "is_simulated": t.is_simulated,
        "updated_at": t.updated_at.isoformat(),
    }


def serialize_incident_detail(db: Session, inc: CommunityIncident) -> dict[str, Any]:
    complaints = (
        db.query(CommunityComplaint)
        .filter(CommunityComplaint.incident_id == inc.id)
        .order_by(CommunityComplaint.observed_at.asc())
        .all()
    )
    lab_tests = (
        db.query(IncidentLabTest)
        .filter(IncidentLabTest.incident_id == inc.id)
        .order_by(IncidentLabTest.id.asc())
        .all()
    )
    timeline = (
        db.query(IncidentTimelineEvent)
        .filter(IncidentTimelineEvent.incident_id == inc.id)
        .order_by(IncidentTimelineEvent.occurred_at.asc(), IncidentTimelineEvent.id.asc())
        .all()
    )

    return {
        "id": inc.id,
        "incident_ref": inc.incident_ref,
        "station_name": inc.station_name,
        "village_code": inc.village_code,
        "village_label": inc.village_label,
        "title": inc.title,
        "priority": inc.priority,
        "priority_reason": inc.priority_reason,
        "status": inc.status,
        "linked_assessment_ref": inc.linked_assessment_ref,
        "linked_simulation_scenario": inc.linked_simulation_scenario,
        "linked_forecast_ref": inc.linked_forecast_ref,
        "engineering_notes": inc.engineering_notes,
        "engineer_approval": inc.engineer_approval,
        "is_simulated": inc.is_simulated,
        "created_at": inc.created_at.isoformat(),
        "updated_at": inc.updated_at.isoformat(),
        "complaints": [serialize_complaint(c) for c in complaints],
        "lab_tests": [serialize_lab_test(t) for t in lab_tests],
        "timeline": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "description": e.description,
                "detail_note": e.detail_note,
                "occurred_at": e.occurred_at.isoformat(),
            }
            for e in timeline
        ],
        "ds001_disclaimer": DS001_DISCLAIMER,
    }


def build_incident_report_data(db: Session, incident_id: int) -> dict[str, Any]:
    inc = db.get(CommunityIncident, incident_id)
    if not inc:
        raise ValueError("Incident not found.")
    detail = serialize_incident_detail(db, inc)

    missing_items: list[str] = []
    if not any(t["result_value"] for t in detail["lab_tests"]):
        missing_items.append("No laboratory/field test results have been entered yet.")
    if not detail["linked_assessment_ref"]:
        missing_items.append("Raw-water quality assessment link: Additional measurements or verified inputs required.")
    if not detail["linked_simulation_scenario"]:
        missing_items.append("Treatment simulation/cost link: Additional measurements or verified inputs required.")
    if not detail["engineer_approval"]:
        missing_items.append("Engineer review/approval signature is still pending.")

    return {
        "simulation_banner": STATION_INFO["simulation_notice"],
        "station": STATION_INFO,
        "incident": detail,
        "missing_information": missing_items,
        "generated_at": _utcnow().isoformat(),
    }


def render_incident_report_html(report: dict[str, Any]) -> str:
    inc = report["incident"]
    esc = html.escape
    complaint_rows = "".join(
        f"<tr><td>{esc(c['complaint_ref'])}</td><td>{esc(c['category'])}</td>"
        f"<td>{esc(str(c['affected_households'] if c['affected_households'] is not None else 'Missing'))}</td>"
        f"<td>{esc(c['description'])}</td></tr>"
        for c in inc["complaints"]
    )
    lab_rows = "".join(
        f"<tr><td>{esc(t['test_name'])}</td><td>{esc(t['test_scope'])}</td><td>{esc(t['status'])}</td>"
        f"<td>{esc(t['result_value'] or 'Missing')} {esc(t['result_unit'] or '')}</td>"
        f"<td>{esc(t['engineer_decision'])}</td></tr>"
        for t in inc["lab_tests"]
    )
    timeline_rows = "".join(
        f"<li><strong>{esc(e['occurred_at'])}</strong> [{esc(e['event_type'])}]: {esc(e['description'])}</li>"
        for e in inc["timeline"]
    )
    missing_rows = "".join(f"<li>{esc(m)}</li>" for m in report["missing_information"]) or "<li>None</li>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>AquaPlan Incident Report - {esc(inc['incident_ref'])}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; color: #0f172a; }}
    .banner {{ background: #fef3c7; border: 1px solid #f59e0b; padding: 10px; border-radius: 6px; font-weight: bold; margin-bottom: 16px; }}
    h1, h2 {{ color: #0369a1; }}
    table {{ width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 13px; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 8px; text-align: left; }}
    th {{ background: #e0f2fe; }}
    .note {{ font-size: 12px; color: #475569; }}
  </style>
</head>
<body>
  <div class="banner" style="background:#e0f2fe;border-color:#0284c7;color:#0c4a6e;">{esc(report['simulation_banner'])}</div>
  <h1>Incident Response Report: {esc(inc['incident_ref'])}</h1>
  <p><strong>Station:</strong> {esc(inc['station_name'])} | <strong>Village:</strong> {esc(inc['village_label'])}</p>
  <p><strong>Priority:</strong> {esc(inc['priority'])} ({esc(inc['priority_reason'])}) | <strong>Status:</strong> {esc(inc['status'])}</p>

  <h2>Linked Complaints ({len(inc['complaints'])})</h2>
  <table>
    <thead><tr><th>Ref</th><th>Category</th><th>Affected Households</th><th>Description</th></tr></thead>
    <tbody>{complaint_rows}</tbody>
  </table>

  <h2>Laboratory &amp; Field Checks</h2>
  <table>
    <thead><tr><th>Test</th><th>Scope</th><th>Status</th><th>Result</th><th>Engineer Decision</th></tr></thead>
    <tbody>{lab_rows}</tbody>
  </table>

  <h2>Engineering Integration &amp; Disclosures</h2>
  <p><strong>Raw-Water Assessment Ref:</strong> {esc(inc['linked_assessment_ref'] or 'Additional measurements or verified inputs required.')}</p>
  <p><strong>Treatment Simulation Ref:</strong> {esc(inc['linked_simulation_scenario'] or 'Additional measurements or verified inputs required.')}</p>
  <p><strong>DS-001 Forecast Ref:</strong> {esc(inc['linked_forecast_ref'] or 'Not linked')}</p>
  <p class="note">{esc(inc['ds001_disclaimer'])}</p>

  <h2>Investigation Timeline</h2>
  <ul>{timeline_rows}</ul>

  <h2>Missing Information &amp; Unresolved Questions</h2>
  <ul>{missing_rows}</ul>

  <h2>Engineer Review &amp; Approval</h2>
  <p><strong>Approval / Reviewer:</strong> {esc(inc['engineer_approval'] or 'Pending human engineer sign-off')}</p>
  <p class="note">Generated locally at {esc(report['generated_at'])}</p>
</body>
</html>"""


def render_incident_report_csv(report: dict[str, Any]) -> str:
    inc = report["incident"]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Section", "Field", "Value"])
    writer.writerow(["Simulation", "Notice", report["simulation_banner"]])
    writer.writerow(["Incident", "Reference", inc["incident_ref"]])
    writer.writerow(["Incident", "Station", inc["station_name"]])
    writer.writerow(["Incident", "Village", inc["village_label"]])
    writer.writerow(["Incident", "Priority", inc["priority"]])
    writer.writerow(["Incident", "Status", inc["status"]])
    writer.writerow(["Incident", "Linked Complaints", len(inc["complaints"])])
    for t in inc["lab_tests"]:
        writer.writerow(["Lab Test", t["test_name"], f"{t['status']} | Result: {t['result_value'] or 'Missing'} {t['result_unit'] or ''}"])
    for m in report["missing_information"]:
        writer.writerow(["Missing Info", "Item", m])
    return buf.getvalue()

