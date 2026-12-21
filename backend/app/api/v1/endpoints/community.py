"""Stage 7 /api/v1/community/* endpoints for offline Sharqia complaint & incident simulation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from backend.app.database.base import get_db
from backend.app.database.stage7_models import CommunityComplaint, CommunityIncident, IncidentLabTest
from backend.app.services.stage7_incidents import (
    build_incident_report_data,
    create_complaint_record,
    create_confirmed_incident,
    get_operations_dashboard,
    link_stage_references,
    render_incident_report_csv,
    render_incident_report_html,
    serialize_complaint,
    serialize_incident_detail,
    serialize_lab_test,
    transition_incident_status,
    update_lab_test,
)

router = APIRouter(prefix="/community", tags=["stage7-community-simulation"])


class CreateComplaintRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    village_code: str = Field(..., min_length=2, max_length=24)
    category: str = Field(..., min_length=2, max_length=40)
    description: str = Field(..., min_length=3, max_length=2000)
    affected_households: int | None = Field(default=None, ge=1, le=50000)
    observed_at: datetime | None = None
    similarity_window_hours: int = Field(default=24, ge=1, le=168)


class ConfirmIncidentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    complaint_ids: list[int] = Field(..., min_length=1)
    title: str | None = Field(default=None, max_length=200)
    reviewer_note: str | None = Field(default=None, max_length=1000)


class StatusUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    note: str | None = Field(default=None, max_length=1000)
    engineer_approval: str | None = Field(default=None, max_length=120)


class LabTestUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str | None = None
    scheduled_for: datetime | None = None
    result_value: str | None = Field(default=None, max_length=64)
    result_unit: str | None = Field(default=None, max_length=32)
    test_method: str | None = Field(default=None, max_length=120)
    engineer_decision: str | None = None
    decision_reason: str | None = Field(default=None, max_length=1000)
    responsible_person: str | None = Field(default=None, max_length=120)


class LinkStagesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    linked_assessment_ref: str | None = Field(default=None, max_length=120)
    linked_simulation_scenario: str | None = Field(default=None, max_length=120)
    linked_forecast_ref: str | None = Field(default=None, max_length=120)
    engineering_notes: str | None = Field(default=None, max_length=2000)


@router.get("/dashboard")
def community_dashboard(db: Session = Depends(get_db)) -> dict[str, Any]:
    return get_operations_dashboard(db)


@router.post("/complaints")
def submit_complaint(req: CreateComplaintRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return create_complaint_record(
            db=db,
            village_code=req.village_code,
            category=req.category,
            description=req.description,
            affected_households=req.affected_households,
            observed_at=req.observed_at,
            similarity_window_hours=req.similarity_window_hours,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/complaints")
def list_complaints(
    village_code: str | None = None,
    open_only: bool = False,
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    q = db.query(CommunityComplaint).order_by(CommunityComplaint.created_at.desc())
    if village_code:
        q = q.filter(CommunityComplaint.village_code == village_code)
    if open_only:
        q = q.filter(CommunityComplaint.incident_id.is_(None))
    return [serialize_complaint(c) for c in q.all()]


@router.post("/incidents")
def create_incident(req: ConfirmIncidentRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return create_confirmed_incident(
            db=db,
            complaint_ids=req.complaint_ids,
            title=req.title,
            reviewer_note=req.reviewer_note,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/incidents")
def list_incidents(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.query(CommunityIncident).order_by(CommunityIncident.created_at.desc()).all()
    return [serialize_incident_detail(db, inc) for inc in rows]


@router.get("/incidents/{incident_id}")
def get_incident(incident_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    inc = db.get(CommunityIncident, incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")
    return serialize_incident_detail(db, inc)


@router.patch("/incidents/{incident_id}/status")
def patch_incident_status(
    incident_id: int,
    req: StatusUpdateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return transition_incident_status(
            db=db,
            incident_id=incident_id,
            new_status=req.status,
            note=req.note,
            engineer_approval=req.engineer_approval,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.patch("/incidents/{incident_id}/links")
def patch_incident_links(
    incident_id: int,
    req: LinkStagesRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return link_stage_references(
            db=db,
            incident_id=incident_id,
            linked_assessment_ref=req.linked_assessment_ref,
            linked_simulation_scenario=req.linked_simulation_scenario,
            linked_forecast_ref=req.linked_forecast_ref,
            engineering_notes=req.engineering_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/lab-schedule")
def get_lab_schedule(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = (
        db.query(IncidentLabTest, CommunityIncident)
        .join(CommunityIncident, IncidentLabTest.incident_id == CommunityIncident.id)
        .order_by(IncidentLabTest.id.desc())
        .all()
    )
    return [
        {
            **serialize_lab_test(test),
            "incident_ref": inc.incident_ref,
            "village_label": inc.village_label,
        }
        for test, inc in rows
    ]


@router.patch("/lab-tests/{test_id}")
def patch_lab_test(
    test_id: int,
    req: LabTestUpdateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return update_lab_test(
            db=db,
            test_id=test_id,
            status=req.status,
            scheduled_for=req.scheduled_for,
            result_value=req.result_value,
            result_unit=req.result_unit,
            test_method=req.test_method,
            engineer_decision=req.engineer_decision,
            decision_reason=req.decision_reason,
            responsible_person=req.responsible_person,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/incidents/{incident_id}/report")
def export_incident_report(
    incident_id: int,
    format: str = Query(default="json", pattern="^(json|html|csv)$"),
    db: Session = Depends(get_db),
):
    try:
        report = build_incident_report_data(db, incident_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if format == "html":
        return HTMLResponse(content=render_incident_report_html(report))
    if format == "csv":
        return PlainTextResponse(content=render_incident_report_csv(report), media_type="text/csv")
    return report
