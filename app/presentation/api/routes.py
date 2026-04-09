from fastapi import APIRouter, HTTPException
from app.presentation.schemas.jira_schema import (
    TriggerCRRequest, TriggerDefectRequest, TriggerSprintRequest, ProcessingResult
)
from app.presentation.dependencies.container import (
    get_cr_use_case, get_defect_use_case, get_sprint_use_case
)
from app.domain.value_objects.cycle_info import CycleInfo
from app.shared.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter(prefix="/api/v1", tags=["triggers"])


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "jira-ai-automation"}


@router.post("/trigger/cr-schedule", response_model=ProcessingResult)
def trigger_cr_schedule(body: TriggerCRRequest):
    """Manually trigger processing of CR tickets in 'Schedule' status."""
    try:
        use_case = get_cr_use_case()
        count = use_case.execute()
        return ProcessingResult(
            success=True,
            message=f"Processed {count} CR tickets",
            tickets_processed=count,
        )
    except Exception as exc:
        logger.error("CR trigger failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/trigger/defect-approved", response_model=ProcessingResult)
def trigger_defect_approved(body: TriggerDefectRequest):
    """Manually trigger processing of Defect tickets in 'Approved' status."""
    try:
        use_case = get_defect_use_case()
        count = use_case.execute()
        return ProcessingResult(
            success=True,
            message=f"Processed {count} Defect tickets",
            tickets_processed=count,
        )
    except Exception as exc:
        logger.error("Defect trigger failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/trigger/create-sprint", response_model=ProcessingResult)
def trigger_create_sprint(body: TriggerSprintRequest):
    """Manually trigger Sprint/Epic/Story/Subtask creation for a cycle."""
    try:
        cycle_info = CycleInfo(
            cycle_name=body.cycle_name,
            cycle_number=body.cycle_number,
            start_date=body.start_date,
            end_date=body.end_date,
        )
        use_case = get_sprint_use_case()
        success = use_case.execute(cycle_info)
        return ProcessingResult(
            success=success,
            message="Sprint created successfully" if success else "Sprint already exists or no tickets found",
        )
    except Exception as exc:
        logger.error("Sprint trigger failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
