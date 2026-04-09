from datetime import date
from unittest.mock import MagicMock
import pytest
from app.application.use_cases.process_cr_schedule import ProcessCRScheduleUseCase
from app.application.use_cases.process_defect import ProcessDefectApprovedUseCase
from app.domain.entities.jira_ticket import JiraTicket
from app.domain.value_objects.cycle_info import CycleInfo, AIDecision, SubtaskDecision


def _make_ticket(key="CR-001", issue_type="Change Request", priority="P3"):
    return JiraTicket(
        key=key,
        summary="Test ticket",
        issue_type=issue_type,
        status="Schedule",
        priority=priority,
        team_assignment=["PS"],
        ps_workload=4.0,
        qa_workload=2.0,
    )


def _make_decision():
    return AIDecision(
        trigger_type="cr_schedule",
        ticket_key="CR-001",
        cycle_name="Cycle-33",
        uat_date=date(2026, 4, 30),
        label="Cycle-33",
        sprint_name="Engineering Sprint 6 - cycle 33",
        cycle_start_date=date(2026, 4, 7),
        cycle_end_date=date(2026, 4, 30),
        reasoning="Fits in Cycle-33",
        subtasks=[
            SubtaskDecision(team="PS", start_date=date(2026, 4, 7), due_date=date(2026, 4, 11), workload_days=4.0),
        ],
    )


def test_cr_schedule_use_case_processes_tickets():
    mock_repo = MagicMock()
    mock_repo.get_tickets_by_status.return_value = [_make_ticket()]
    mock_repo.update_uat_date.return_value = True
    mock_repo.update_label.return_value = True

    mock_ai = MagicMock()
    mock_ai.decide_cr_schedule.return_value = _make_decision()

    cycles = [CycleInfo(cycle_name="Cycle-33", cycle_number=33, start_date=date(2026, 4, 7), end_date=date(2026, 4, 30))]
    use_case = ProcessCRScheduleUseCase(mock_repo, mock_ai, cycles)
    count = use_case.execute()

    assert count == 1
    mock_repo.update_uat_date.assert_called_once_with("CR-001", date(2026, 4, 30))
    mock_repo.update_label.assert_called_once_with("CR-001", "Cycle-33")


def test_cr_schedule_use_case_no_tickets():
    mock_repo = MagicMock()
    mock_repo.get_tickets_by_status.return_value = []

    mock_ai = MagicMock()
    cycles = []
    use_case = ProcessCRScheduleUseCase(mock_repo, mock_ai, cycles)
    count = use_case.execute()

    assert count == 0


def test_defect_approved_use_case_p1():
    mock_repo = MagicMock()
    mock_repo.get_tickets_by_status.return_value = [_make_ticket(issue_type="Defect", priority="P1")]
    mock_repo.update_uat_date.return_value = True
    mock_repo.update_label.return_value = True

    mock_ai = MagicMock()
    mock_ai.decide_defect_approved.return_value = _make_decision()

    cycles = [CycleInfo(cycle_name="Cycle-33", cycle_number=33, start_date=date(2026, 4, 7), end_date=date(2026, 4, 30))]
    use_case = ProcessDefectApprovedUseCase(mock_repo, mock_ai, cycles)
    count = use_case.execute()

    assert count == 1
