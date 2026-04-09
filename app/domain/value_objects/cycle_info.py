from datetime import date
from typing import Optional, List
from pydantic import BaseModel


class WeekAllowance(BaseModel):
    week_number: int  # 1 to 4
    max_capacity_days: float
    description: str


class SprintConfig(BaseModel):
    sprint_name: str
    cycle_name: str
    start_date: date
    end_date: date
    board_id: Optional[int] = None
    sprint_id: Optional[int] = None


class SubtaskDecision(BaseModel):
    team: str
    assignee: Optional[str] = None
    start_date: date
    due_date: date
    workload_days: float


class AIDecision(BaseModel):
    trigger_type: str  # "cr_schedule", "defect_approved", "sprint_creation"
    ticket_key: str
    cycle_name: str
    uat_date: date
    label: str
    sprint_name: str
    cycle_start_date: date
    cycle_end_date: date
    reasoning: str
    subtasks: List[SubtaskDecision] = []


class CycleInfo(BaseModel):
    cycle_name: str
    cycle_number: int
    start_date: date
    end_date: date
    current_load_ps: float = 0.0
    current_load_gateway: float = 0.0
    current_load_qa: float = 0.0
    max_capacity_per_week: List[WeekAllowance] = []

    @property
    def is_available(self) -> bool:
        week1 = 4.0
        week2 = 3.0
        week3 = 2.0
        week4 = 1.5
        total_capacity = week1 + week2 + week3 + week4
        return self.current_load_ps < total_capacity

    @property
    def available_ps_days(self) -> float:
        total_capacity = 4.0 + 3.0 + 2.0 + 1.5
        return max(0.0, total_capacity - self.current_load_ps)

    @property
    def available_gateway_days(self) -> float:
        total_capacity = 4.0 + 3.0 + 2.0 + 1.5
        return max(0.0, total_capacity - self.current_load_gateway)

    @property
    def available_qa_days(self) -> float:
        total_capacity = 4.0 + 3.0 + 2.0 + 1.5
        return max(0.0, total_capacity - self.current_load_qa)


DEFAULT_WEEK_ALLOWANCES = [
    WeekAllowance(week_number=1, max_capacity_days=4.0, description="Travail principal uniquement"),
    WeekAllowance(week_number=2, max_capacity_days=3.0, description="3j principal + 1j assistance équipe"),
    WeekAllowance(week_number=3, max_capacity_days=2.0, description="2j principal + assistance + temps MTP/MTS"),
    WeekAllowance(week_number=4, max_capacity_days=1.5, description="Fermeture sprint, revue, corrections"),
]
