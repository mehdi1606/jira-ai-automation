from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI
from app.presentation.api.routes import router
from scheduler import create_scheduler
from app.shared.logger import setup_logger

logger = setup_logger("main")

_scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _scheduler
    logger.info("Starting Jira AI Automation service...")
    _scheduler = create_scheduler()
    _scheduler.start()
    logger.info("Scheduler started.")
    yield
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")


app = FastAPI(
    title="Jira AI Automation",
    description="Automated Jira workflow for Carta Worldwide — powered by Claude AI",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
