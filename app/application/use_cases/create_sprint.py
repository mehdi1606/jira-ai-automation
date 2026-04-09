from datetime import date
from typing import List, Optional
from app.domain.repositories.jira_repository import JiraRepository
from app.application.services.ai_service import AIService
from app.domain.value_objects.cycle_info import CycleInfo, SprintConfig
from app.shared.logger import setup_logger
from app.shared.utils import calculate_subtask_dates, calculate_story_due_date

logger = setup_logger(__name__)

WEEK_ALLOWANCES = [4.0, 3.0, 2.0, 1.5]


class CreateSprintUseCase:
    """
    Trigger 3: At the beginning of a cycle, after all tickets have a UAT Date and Label,
    create the Sprint → Epic → Story → Subtask hierarchy in Engineering Space.
    """

    def __init__(
        self,
        jira_repo: JiraRepository,
        ai_service: AIService,
    ):
        self._jira = jira_repo
        self._ai = ai_service

    def execute(self, cycle_info: CycleInfo) -> bool:
        logger.info("CreateSprint: starting for cycle %s", cycle_info.cycle_name)

        # 1. Check if sprint already exists
        if self._jira.sprint_exists(cycle_info.cycle_name):
            logger.info("Sprint for %s already exists, skipping creation", cycle_info.cycle_name)
            return False

        # 2. Fetch all tickets for this cycle
        tickets = self._jira.get_tickets_by_label(cycle_info.cycle_name)
        if not tickets:
            logger.info("No tickets found for cycle %s", cycle_info.cycle_name)
            return False

        logger.info("Found %d tickets for cycle %s", len(tickets), cycle_info.cycle_name)

        # 3. Ask AI for sprint structure
        decision = self._ai.decide_sprint_creation(tickets, cycle_info)

        # 4. Create Sprint
        sprint_config = SprintConfig(
            sprint_name=decision.sprint_name,
            cycle_name=cycle_info.cycle_name,
            start_date=decision.cycle_start_date,
            end_date=decision.cycle_end_date,
        )
        sprint_id = self._jira.create_sprint(sprint_config)
        if not sprint_id:
            logger.error("Failed to create sprint for %s", cycle_info.cycle_name)
            return False

        logger.info("Sprint created: %s (id=%s)", decision.sprint_name, sprint_id)

        # 5. For each ticket: create Epic → Story → Subtasks
        for ticket in tickets:
            self._create_hierarchy(ticket, sprint_id, decision, cycle_info)

        return True

    def _create_hierarchy(self, ticket, sprint_id: str, decision, cycle_info: CycleInfo):
        logger.info("Creating Epic/Story/Subtask for ticket %s", ticket.key)

        # Epic
        epic_key = self._jira.create_epic(ticket, sprint_id, decision)
        if not epic_key:
            logger.error("Failed to create Epic for %s", ticket.key)
            return

        # Story
        story_key = self._jira.create_story(epic_key, ticket, sprint_id, decision)
        if not story_key:
            logger.error("Failed to create Story under Epic %s", epic_key)
            return

        # Subtasks for PS and Gateway (parallel)
        ps_gw_end: Optional[date] = None
        for team_attr, wl_attr in [("PS", "ps_workload"), ("Gateway", "gateway_workload")]:
            wl = getattr(ticket, wl_attr.lower().replace(" ", "_") + "_workload", 0)
            if wl > 0:
                subtask_dates = calculate_subtask_dates(
                    cycle_info.start_date, wl, WEEK_ALLOWANCES
                )
                for start, end, days in subtask_dates:
                    self._jira.create_subtask(story_key, team_attr, None, start, end, days)
                    if ps_gw_end is None or end > ps_gw_end:
                        ps_gw_end = end

        # Subtasks for QA (sequential — starts after PS+GW)
        if ticket.qa_workload > 0:
            qa_start = cycle_info.start_date
            if ps_gw_end:
                from app.shared.utils import get_next_monday
                qa_start = get_next_monday(ps_gw_end)

            subtask_dates = calculate_subtask_dates(
                qa_start, ticket.qa_workload, WEEK_ALLOWANCES
            )
            for start, end, days in subtask_dates:
                self._jira.create_subtask(story_key, "QA", None, start, end, days)
