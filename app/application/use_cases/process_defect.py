from typing import List
from app.domain.repositories.jira_repository import JiraRepository
from app.application.services.ai_service import AIService
from app.domain.value_objects.cycle_info import CycleInfo
from app.shared.logger import setup_logger

logger = setup_logger(__name__)


class ProcessDefectApprovedUseCase:
    """
    Trigger 2: A Defect ticket moves to status 'Approved'.
    Priority has stronger weighting (P1 = mandatory next cycle).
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
        tickets = self._jira.get_tickets_by_status("Defect", "Approved")
        processed = 0

        for ticket in tickets:
            logger.info("Processing Defect ticket %s (priority=%s)", ticket.key, ticket.priority)
            try:
                decision = self._ai.decide_defect_approved(ticket, self._cycles)

                uat_ok = self._jira.update_uat_date(ticket.key, decision.uat_date)
                label_ok = self._jira.update_label(ticket.key, decision.label)

                if uat_ok and label_ok:
                    logger.info(
                        "Defect %s → cycle=%s, UAT=%s [OK]",
                        ticket.key, decision.cycle_name, decision.uat_date,
                    )
                    processed += 1
                else:
                    logger.error("Partial update failure for Defect %s", ticket.key)

            except Exception as exc:
                logger.error("Error processing Defect ticket %s: %s", ticket.key, exc)

        logger.info("ProcessDefectApproved: %d tickets processed", processed)
        return processed
