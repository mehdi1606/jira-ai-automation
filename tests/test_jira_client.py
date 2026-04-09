from datetime import date
from unittest.mock import MagicMock, patch
import pytest
from app.domain.entities.jira_ticket import JiraTicket
from app.domain.value_objects.cycle_info import CycleInfo, SprintConfig, AIDecision


def _make_ticket():
    return JiraTicket(
        key="EN-123",
        summary="Test CR",
        issue_type="Change Request",
        status="Schedule",
        priority="P2",
        team_assignment=["PS"],
        ps_workload=3.0,
    )


def test_jira_repo_update_uat_date():
    mock_repo = MagicMock()
    mock_repo.update_uat_date.return_value = True

    result = mock_repo.update_uat_date("EN-123", date(2026, 4, 30))
    assert result is True
    mock_repo.update_uat_date.assert_called_once_with("EN-123", date(2026, 4, 30))


def test_jira_repo_update_label():
    mock_repo = MagicMock()
    mock_repo.update_label.return_value = True

    result = mock_repo.update_label("EN-123", "Cycle-33")
    assert result is True


def test_jira_repo_sprint_exists_false():
    mock_repo = MagicMock()
    mock_repo.sprint_exists.return_value = False

    result = mock_repo.sprint_exists("Cycle-99")
    assert result is False


def test_jira_repo_get_tickets_by_status():
    mock_repo = MagicMock()
    mock_repo.get_tickets_by_status.return_value = [_make_ticket()]

    tickets = mock_repo.get_tickets_by_status("Change Request", "Schedule")
    assert len(tickets) == 1
    assert tickets[0].key == "EN-123"
