"""Stage 7 ORM models for offline Sharqia community complaints & incident response simulation."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CommunityIncident(Base):
    """Simulated water-quality or distribution incident for Sharqia demo station."""

    __tablename__ = "community_incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    station_name: Mapped[str] = mapped_column(
        String(120),
        default="AquaPlan - Sharqia Demonstration Station",
        nullable=False,
    )
    village_code: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    village_label: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    priority: Mapped[str] = mapped_column(String(24), nullable=False)
    priority_reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="New", nullable=False, index=True)
    linked_assessment_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)
    linked_simulation_scenario: Mapped[str | None] = mapped_column(String(120), nullable=True)
    linked_forecast_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)
    engineering_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    engineer_approval: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    complaints: Mapped[list["CommunityComplaint"]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan",
    )
    lab_tests: Mapped[list["IncidentLabTest"]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan",
    )
    timeline_events: Mapped[list["IncidentTimelineEvent"]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan",
    )


class CommunityComplaint(Base):
    """Simulated citizen complaint submitted for Al-Noor, Al-Amal, or Al-Salam village."""

    __tablename__ = "community_complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    complaint_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    village_code: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    village_label: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    affected_households: Mapped[int | None] = mapped_column(Integer, nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    suggested_priority: Mapped[str] = mapped_column(String(24), nullable=False)
    priority_reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Open", nullable=False)
    incident_id: Mapped[int | None] = mapped_column(ForeignKey("community_incidents.id"), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    incident: Mapped[CommunityIncident | None] = relationship(back_populates="complaints")


class IncidentLabTest(Base):
    """Suggested, scheduled, or completed laboratory/field check for a simulated incident."""

    __tablename__ = "incident_lab_tests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("community_incidents.id"), nullable=False, index=True)
    test_name: Mapped[str] = mapped_column(String(140), nullable=False)
    test_scope: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    sampling_point: Mapped[str] = mapped_column(String(160), nullable=False)
    priority: Mapped[str] = mapped_column(String(24), nullable=False)
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="Suggested", nullable=False)
    result_value: Mapped[str | None] = mapped_column(String(64), nullable=True)
    result_unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    test_method: Mapped[str | None] = mapped_column(String(120), nullable=True)
    engineer_decision: Mapped[str] = mapped_column(String(24), default="Pending", nullable=False)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    responsible_person: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    incident: Mapped[CommunityIncident] = relationship(back_populates="lab_tests")


class IncidentTimelineEvent(Base):
    """Chronological audit trail entry for incident actions."""

    __tablename__ = "incident_timeline_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("community_incidents.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    detail_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    incident: Mapped[CommunityIncident] = relationship(back_populates="timeline_events")
