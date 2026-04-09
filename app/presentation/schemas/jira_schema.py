from datetime import date
from typing import Optional, List
from pydantic import BaseModel


class TriggerCRRequest(BaseModel):
    ticket_key: str


class TriggerDefectRequest(BaseModel):
    ticket_key: str


class TriggerSprintRequest(BaseModel):
    cycle_name: str
    cycle_number: int
    start_date: date
    end_date: date


class TicketResponse(BaseModel):
    key: str
    summary: str
    status: str
    uat_date: Optional[date] = None
    labels: List[str] = []


class ProcessingResult(BaseModel):
    success: bool
    message: str
    tickets_processed: int = 0
    errors: List[str] = []
