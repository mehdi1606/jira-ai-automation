from typing import List
from app.domain.repositories.jira_repository import JiraRepository
from app.application.services.ai_service import AIService
from app.domain.value_objects.cycle_info import CycleInfo
from app.shared.logger import setup_logger

logger = setup_logger(__name__)


class ProcessCRScheduleUseCase:
    """
    Trigger 1: A Change Request ticket moves to status 'Schedule'.
    The use case reads the ticket data, asks Claude to decide the cycle,
    then updates the Jira ticket with UAT Date and cycle Label.
    """

    def __init__(
        self,
        jira_repo: JiraRepository,
        ai_service: AIService,
        available_cycles: List[CycleInfo],
    ):
        self._jira = jira_repo
        self._ai = ai_service
        self._cycles = available_cycles

    def execute(self) -> int:
        """Poll for CR tickets in status 'Schedule' and process each one."""
        tickets = self._jira.get_tickets_by_status("Change Request", "Schedule")
        processed = 0

        for ticket in tickets:
            logger.info("Processing CR ticket %s", ticket.key)
            try:
                decision = self._ai.decide_cr_schedule(ticket, self._cycles)

                uat_ok = self._jira.update_uat_date(ticket.key, decision.uat_date)
                label_ok = self._jira.update_label(ticket.key, decision.label)

                if uat_ok and label_ok:
                    logger.info(
                        "CR %s → cycle=%s, UAT=%s [OK]",
                        ticket.key, decision.cycle_name, decision.uat_date,
                    )
                    processed += 1
                else:
                    logger.error("Partial update failure for CR %s", ticket.key)

            except Exception as exc:
                logger.error("Error processing CR ticket %s: %s", ticket.key, exc)

        logger.info("ProcessCRSchedule: %d tickets processed", processed)
        return processed
