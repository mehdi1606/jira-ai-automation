from abc import ABC, abstractmethod
from datetime import date
from typing import List, Optional
from app.domain.entities.jira_ticket import JiraTicket
from app.domain.value_objects.cycle_info import CycleInfo, SprintConfig, AIDecision


class JiraRepository(ABC):

    @abstractmethod
    def get_tickets_by_status(self, issue_type: str, status: str) -> List[JiraTicket]:
        """Fetch tickets of a given type and status."""
        pass

    @abstractmethod
    def get_ticket_by_key(self, key: str) -> Optional[JiraTicket]:
        """Fetch a single ticket by its key."""
        pass

    @abstractmethod
    def update_uat_date(self, ticket_key: str, uat_date: date) -> bool:
        """Update the UAT Date field on a Jira ticket."""
        pass

    @abstractmethod
    def update_label(self, ticket_key: str, label: str) -> bool:
        """Add a cycle label to a Jira ticket."""
        pass

    @abstractmethod
    def get_tickets_by_label(self, label: str) -> List[JiraTicket]:
        """Get all tickets having a specific label."""
        pass

    @abstractmethod
    def get_tickets_by_uat_date(self, uat_date: date) -> List[JiraTicket]:
        """Get all tickets with a given UAT Date."""
        pass

    @abstractmethod
    def create_sprint(self, sprint_config: SprintConfig) -> Optional[str]:
        """Create a Sprint in the Engineering board. Returns sprint ID."""
        pass

    @abstractmethod
    def sprint_exists(self, cycle_name: str) -> bool:
        """Check if a sprint for the given cycle already exists."""
        pass

    @abstractmethod
    def create_epic(self, ticket: JiraTicket, sprint_id: str, decision: AIDecision) -> Optional[str]:
        """Create an Epic in Engineering Space. Returns epic key."""
        pass

    @abstractmethod
    def create_story(self, epic_key: str, ticket: JiraTicket, sprint_id: str, decision: AIDecision) -> Optional[str]:
        """Create a Story under the Epic. Returns story key."""
        pass

    @abstractmethod
    def create_subtask(self, story_key: str, team: str, assignee: Optional[str],
                       start_date: date, due_date: date, workload_days: float) -> Optional[str]:
        """Create a Subtask under the Story. Returns subtask key."""
        pass

    @abstractmethod
    def get_current_cycle_load(self, cycle_name: str) -> CycleInfo:
        """Return current workload load for each team in a cycle."""
        pass
