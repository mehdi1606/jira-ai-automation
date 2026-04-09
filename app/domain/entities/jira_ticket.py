from datetime import date
from typing import Optional, List
from pydantic import BaseModel, Field


class JiraTicket(BaseModel):
    key: str
    summary: str
    issue_type: str  # "Change Request", "Defect", "MTP Scripts"
    status: str
    priority: str  # P1, P2, P3, P4
    team_assignment: List[str] = Field(default_factory=list)  # ["PS", "Gateway", "QA"]
    ps_workload: float = 0.0  # man-days
    gateway_workload: float = 0.0  # man-days
    qa_workload: float = 0.0  # man-days
    timeline_start: Optional[date] = None
    timeline_end: Optional[date] = None
    uat_date: Optional[date] = None
    labels: List[str] = Field(default_factory=list)
    assignee: Optional[str] = None
    description: Optional[str] = None
    linked_issues: List[str] = Field(default_factory=list)

    @property
    def total_workload(self) -> float:
        return self.ps_workload + self.gateway_workload + self.qa_workload

    @property
    def is_cr(self) -> bool:
        return self.issue_type == "Change Request"

    @property
    def is_defect(self) -> bool:
        return self.issue_type == "Defect"

    @property
    def is_mtp(self) -> bool:
        return self.issue_type == "MTP Scripts"
