from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from app.presentation.dependencies.container import get_cr_use_case, get_defect_use_case
from app.infrastructure.config.settings import get_settings
from app.shared.logger import setup_logger

logger = setup_logger(__name__)


def run_polling():
    """Run all trigger checks: CR + Defect."""
    logger.info("Scheduler: starting polling run")
    try:
        cr_use_case = get_cr_use_case()
        cr_count = cr_use_case.execute()
        logger.info("Scheduler: CR polling done (%d processed)", cr_count)
    except Exception as exc:
        logger.error("Scheduler: CR polling error: %s", exc)

    try:
        defect_use_case = get_defect_use_case()
        defect_count = defect_use_case.execute()
        logger.info("Scheduler: Defect polling done (%d processed)", defect_count)
    except Exception as exc:
        logger.error("Scheduler: Defect polling error: %s", exc)


def create_scheduler() -> BackgroundScheduler:
    settings = get_settings()
    scheduler = BackgroundScheduler(timezone="Europe/Paris")

    scheduler.add_job(
        run_polling,
        CronTrigger(hour=settings.polling_hour_1, minute=0),
        id="polling_morning",
        name=f"Morning polling at {settings.polling_hour_1}:00",
        replace_existing=True,
    )
    scheduler.add_job(
        run_polling,
        CronTrigger(hour=settings.polling_hour_2, minute=0),
        id="polling_afternoon",
        name=f"Afternoon polling at {settings.polling_hour_2}:00",
        replace_existing=True,
    )

    logger.info(
        "Scheduler configured: polling at %02d:00 and %02d:00 (Europe/Paris)",
        settings.polling_hour_1,
        settings.polling_hour_2,
    )
    return scheduler
