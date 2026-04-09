# Jira AI Automation — Carta Worldwide

Automated Jira workflow system that monitors Jira tickets and reacts to status changes using Claude AI.

## Flow

```
Jira → Python (polling) → Claude LLM → Jira
```

## Triggers

| # | Ticket Type | Status Change | Action |
|---|-------------|---------------|--------|
| 1 | Change Request | → Schedule | Calculate cycle + UAT Date |
| 2 | Defect | → Approved | Priority-weighted cycle assignment |
| 3 | Sprint start | (manual/scheduled) | Create Sprint → Epic → Story → Subtask |

## Setup

1. Copy `.env.example` to `.env` and fill in your credentials
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `python main.py`

## API Endpoints

- `GET /api/v1/health` — Health check
- `POST /api/v1/trigger/cr-schedule` — Manual CR trigger
- `POST /api/v1/trigger/defect-approved` — Manual Defect trigger
- `POST /api/v1/trigger/create-sprint` — Manual Sprint creation

## Scheduling

Polling runs automatically at 09:00 and 17:00 (Europe/Paris timezone).

## Tests

```bash
pytest tests/ -v
```
