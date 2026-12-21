"""Stage 7 tests: Offline Sharqia community complaints, triage, incidents, lab planner, timeline & reports."""

from fastapi.testclient import TestClient
from backend.app.main import app


def test_stage7_full_incident_workflow():
    client = TestClient(app)

    # 1. Submit first complaint
    c1 = client.post(
        "/api/v1/community/complaints",
        json={
            "village_code": "zone_a",
            "category": "discoloration",
            "description": "Brownish rust discoloration in morning tap water.",
            "affected_households": 18,
        },
    )
    assert c1.status_code == 200
    c1_data = c1.json()
    assert c1_data["complaint"]["complaint_ref"].startswith("CMP-SHQ-")
    assert c1_data["complaint"]["is_simulated"] is True

    # 2. Submit similar complaint in same village & category -> should detect similarity without auto-merging
    c2 = client.post(
        "/api/v1/community/complaints",
        json={
            "village_code": "zone_a",
            "category": "discoloration",
            "description": "Yellowish water from kitchen tap in Zone A.",
            "affected_households": 30,
        },
    )
    assert c2.status_code == 200
    c2_data = c2.json()
    assert len(c2_data["similar_complaints"]) >= 1
    assert c2_data["grouping_requires_human_confirmation"] is True
    assert c2_data["complaint"]["incident_id"] is None

    # 3. Human-confirmed incident creation
    inc_resp = client.post(
        "/api/v1/community/incidents",
        json={
            "complaint_ids": [c1_data["complaint"]["id"], c2_data["complaint"]["id"]],
            "reviewer_note": "Confirmed clustered discoloration in Al-Noor Village.",
        },
    )
    assert inc_resp.status_code == 200
    inc = inc_resp.json()
    assert inc["incident_ref"].startswith("INC-SHQ-")
    assert len(inc["complaints"]) == 2
    assert len(inc["lab_tests"]) >= 2
    assert len(inc["timeline"]) >= 3

    # 4. Schedule lab test & enter simulated result
    test_id = inc["lab_tests"][0]["id"]
    lab_upd = client.patch(
        f"/api/v1/community/lab-tests/{test_id}",
        json={
            "status": "Result Received",
            "scheduled_for": "2026-12-15T10:00:00Z",
            "result_value": "3.4",
            "result_unit": "NTU",
            "test_method": "Field Nephelometer (Simulated)",
            "engineer_decision": "Accepted",
            "decision_reason": "Confirmed elevated turbidity at feeder tap.",
            "responsible_person": "Eng. Demo Operator",
        },
    )
    assert lab_upd.status_code == 200
    assert lab_upd.json()["result_value"] == "3.4"

    # 5. Transition status & verify timeline
    st_resp = client.patch(
        f"/api/v1/community/incidents/{inc['id']}/status",
        json={"status": "Engineering Assessment", "note": "Reviewing clarifier performance."},
    )
    assert st_resp.status_code == 200
    assert st_resp.json()["status"] == "Engineering Assessment"

    # 6. Dashboard metrics & schematic villages
    dash = client.get("/api/v1/community/dashboard")
    assert dash.status_code == 200
    dash_data = dash.json()
    assert dash_data["metrics"]["total_complaints"] >= 2
    assert len(dash_data["schematic_villages"]) == 3

    # 7. Printable HTML & CSV reports
    html_rep = client.get(f"/api/v1/community/incidents/{inc['id']}/report?format=html")
    assert html_rep.status_code == 200
    assert inc["incident_ref"] in html_rep.text
    assert "SIMULATED DEMONSTRATION ONLY" in html_rep.text

    csv_rep = client.get(f"/api/v1/community/incidents/{inc['id']}/report?format=csv")
    assert csv_rep.status_code == 200
    assert inc["incident_ref"] in csv_rep.text
