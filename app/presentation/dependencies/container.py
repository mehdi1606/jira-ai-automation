from functools import lru_cache
from app.infrastructure.jira.jira_repository_impl import JiraRepositoryImpl
from app.infrastructure.ai.claude_service import ClaudeService
from app.domain.repositories.jira_repository import JiraRepository
from app.application.services.ai_service import AIService
from app.application.use_cases.process_cr_schedule import ProcessCRScheduleUseCase
from app.application.use_cases.process_defect import ProcessDefectApprovedUseCase
from app.application.use_cases.create_sprint import CreateSprintUseCase
from app.domain.value_objects.cycle_info import CycleInfo
from datetime import date
from typing import List


def _default_cycles() -> List[CycleInfo]:
    """
    Placeholder: return a list of upcoming cycles.
    In production, this should be loaded from a config file or Jira.
    """
    return [
        CycleInfo(
            cycle_name="Cycle-33",
            cycle_number=33,
            start_date=date(2026, 4, 7),
            end_date=date(2026, 4, 30),
        ),
        CycleInfo(
            cycle_name="Cycle-34",
            cycle_number=34,
            start_date=date(2026, 5, 4),
            end_date=date(2026, 5, 28),
        ),
    ]


@lru_cache()
def get_jira_repository() -> JiraRepository:
    return JiraRepositoryImpl()


@lru_cache()
def get_ai_service() -> AIService:
    return ClaudeService(use_test_model=False)


def get_cr_use_case() -> ProcessCRScheduleUseCase:
    return ProcessCRScheduleUseCase(
        jira_repo=get_jira_repository(),
        ai_service=get_ai_service(),
        available_cycles=_default_cycles(),
    )


def get_defect_use_case() -> ProcessDefectApprovedUseCase:
    return ProcessDefectApprovedUseCase(
        jira_repo=get_jira_repository(),
        ai_service=get_ai_service(),
        available_cycles=_default_cycles(),
    )


def get_sprint_use_case() -> CreateSprintUseCase:
    return CreateSprintUseCase(
        jira_repo=get_jira_repository(),
        ai_service=get_ai_service(),
    )
