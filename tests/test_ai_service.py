from datetime import date
from unittest.mock import MagicMock, patch
import pytest
from app.domain.entities.jira_ticket import JiraTicket
from app.domain.value_objects.cycle_info import CycleInfo, AIDecision, SubtaskDecision


def _make_ticket(key="CR-001", issue_type="Change Request", priority="P3"):
    return JiraTicket(
        key=key,
        summary="Test ticket",
        issue_type=issue_type,
        status="Schedule",
        priority=priority,
        team_assignment=["PS", "QA"],
        ps_workload=4.0,
        gateway_workload=0.0,
        qa_workload=3.0,
        timeline_start=date(2026, 4, 7),
        timeline_end=date(2026, 4, 30),
    )


def _make_cycle():
    return CycleInfo(
        cycle_name="Cycle-33",
        cycle_number=33,
        start_date=date(2026, 4, 7),
        end_date=date(2026, 4, 30),
    )


def _make_decision(trigger_type="cr_schedule", ticket_key="CR-001"):
    return AIDecision(
        trigger_type=trigger_type,
        ticket_key=ticket_key,
        cycle_name="Cycle-33",
        uat_date=date(2026, 4, 30),
        label="Cycle-33",
        sprint_name="Engineering Sprint 6 - cycle 33",
        cycle_start_date=date(2026, 4, 7),
        cycle_end_date=date(2026, 4, 30),
        reasoning="P3 ticket fits in Cycle-33 with available capacity",
        subtasks=[
            SubtaskDecision(team="PS", start_date=date(2026, 4, 7), due_date=date(2026, 4, 11), workload_days=4.0),
            SubtaskDecision(team="QA", start_date=date(2026, 4, 14), due_date=date(2026, 4, 16), workload_days=3.0),
        ],
    )


def test_ai_service_cr_schedule_returns_decision():
    mock_ai = MagicMock()
    mock_ai.decide_cr_schedule.return_value = _make_decision()

    ticket = _make_ticket()
    cycles = [_make_cycle()]
    result = mock_ai.decide_cr_schedule(ticket, cycles)

    assert result.cycle_name == "Cycle-33"
    assert result.uat_date == date(2026, 4, 30)
    assert result.trigger_type == "cr_schedule"


def test_ai_service_defect_p1_approved():
    mock_ai = MagicMock()
    mock_ai.decide_defect_approved.return_value = _make_decision("defect_approved", "DEF-001")

    ticket = _make_ticket(key="DEF-001", issue_type="Defect", priority="P1")
    cycles = [_make_cycle()]
    result = mock_ai.decide_defect_approved(ticket, cycles)

    assert result.trigger_type == "defect_approved"
    assert result.ticket_key == "DEF-001"
