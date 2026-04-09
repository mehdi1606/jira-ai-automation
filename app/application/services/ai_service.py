from abc import ABC, abstractmethod
from app.domain.entities.jira_ticket import JiraTicket
from app.domain.value_objects.cycle_info import AIDecision, CycleInfo
from typing import List


class AIService(ABC):

    @abstractmethod
    def decide_cr_schedule(self, ticket: JiraTicket, available_cycles: List[CycleInfo]) -> AIDecision:
        """
        Trigger 1: Given a CR ticket that moved to 'Schedule',
        decide which cycle to assign and calculate UAT date + subtask breakdown.
        """
        pass

    @abstractmethod
    def decide_defect_approved(self, ticket: JiraTicket, available_cycles: List[CycleInfo]) -> AIDecision:
        """
        Trigger 2: Given a Defect ticket that moved to 'Approved',
        decide cycle assignment with priority weighting (P1 = mandatory next cycle).
        """
        pass

    @abstractmethod
    def decide_sprint_creation(self, tickets: List[JiraTicket], cycle_info: CycleInfo) -> AIDecision:
        """
        Trigger 3: Given all tickets for a cycle, decide Sprint + Epic/Story/Subtask structure.
        """
        pass
