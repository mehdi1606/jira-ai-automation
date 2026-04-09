import json
from typing import List
import anthropic
from app.application.services.ai_service import AIService
from app.domain.entities.jira_ticket import JiraTicket
from app.domain.value_objects.cycle_info import AIDecision, CycleInfo, SubtaskDecision
from app.infrastructure.config.settings import get_settings
from app.shared.logger import setup_logger
from datetime import date

logger = setup_logger(__name__)

ROLE_PROMPT = (
    "Tu es un assistant de coordination Agile chez Carta Worldwide. "
    "Tu analyses les tickets Jira et prends des décisions de planification "
    "basées sur les règles métier. Tu dois retourner UNIQUEMENT un JSON valide, "
    "sans texte avant ou après."
)

WEEK_ALLOWANCE_TEXT = """
Règles de Week Allowance (capacité par semaine de cycle) :
- Semaine 1 : 4 man-days (travail principal uniquement)
- Semaine 2 : 3 man-days + assistance équipe
- Semaine 3 : 2 man-days + assistance + temps MTP/MTS
- Semaine 4 : 1 à 2 man-days (fermeture sprint, revue, corrections)
"""

PRIORITY_RULES = """
Règles de priorité pour les Defects :
- P1 Critical : cycle suivant OBLIGATOIREMENT, même si proche capacité max
- P2 High : cycle suivant fortement recommandé, sauf si déjà plein
- P3 Medium : premier cycle avec capacité suffisante
- P4 Low : premier cycle disponible sans contrainte
"""

PARALLEL_RULES = """
Règles PS/Gateway/QA :
- PS + Gateway : travail en PARALLÈLE (mêmes dates, mêmes subtasks simultanées)
- QA : SÉQUENTIEL — commence après la fin de PS et Gateway
- Si assignee vide : laisser TBD
"""

OUTPUT_SCHEMA = """{
  "trigger_type": "cr_schedule" | "defect_approved" | "sprint_creation",
  "ticket_key": "<key>",
  "decision": {
    "cycle_name": "<Cycle-XX>",
    "uat_date": "<YYYY-MM-DD>",
    "label": "<Cycle-XX>",
    "sprint_name": "<Engineering Sprint N - cycle XX>",
    "cycle_start_date": "<YYYY-MM-DD>",
    "cycle_end_date": "<YYYY-MM-DD>",
    "reasoning": "<explication>",
    "subtasks": [
      {
        "team": "<PS|Gateway|QA>",
        "assignee": "<name or TBD>",
        "start_date": "<YYYY-MM-DD>",
        "due_date": "<YYYY-MM-DD>",
        "workload_days": <float>
      }
    ]
  }
}"""


def _cycles_context(available_cycles: List[CycleInfo]) -> str:
    lines = ["Cycles disponibles :"]
    for c in available_cycles:
        lines.append(
            f"- {c.cycle_name}: {c.start_date} → {c.end_date} | "
            f"Charge PS={c.current_load_ps}md, GW={c.current_load_gateway}md, QA={c.current_load_qa}md"
        )
    return "\n".join(lines)


def _ticket_context(ticket: JiraTicket) -> str:
    return (
        f"Ticket : {ticket.key}\n"
        f"Type : {ticket.issue_type}\n"
        f"Résumé : {ticket.summary}\n"
        f"Priorité : {ticket.priority}\n"
        f"Équipes assignées : {', '.join(ticket.team_assignment) or 'non spécifié'}\n"
        f"Charge PS : {ticket.ps_workload} man-days\n"
        f"Charge Gateway : {ticket.gateway_workload} man-days\n"
        f"Charge QA : {ticket.qa_workload} man-days\n"
        f"Timeline source : {ticket.timeline_start} → {ticket.timeline_end}\n"
    )


def _parse_ai_response(raw: str, trigger_type: str, ticket_key: str) -> AIDecision:
    data = json.loads(raw)
    decision_data = data.get("decision", data)
    subtasks = [
        SubtaskDecision(
            team=s["team"],
            assignee=s.get("assignee"),
            start_date=date.fromisoformat(s["start_date"]),
            due_date=date.fromisoformat(s["due_date"]),
            workload_days=float(s["workload_days"]),
        )
        for s in decision_data.get("subtasks", [])
    ]
    return AIDecision(
        trigger_type=trigger_type,
        ticket_key=ticket_key,
        cycle_name=decision_data["cycle_name"],
        uat_date=date.fromisoformat(decision_data["uat_date"]),
        label=decision_data["label"],
        sprint_name=decision_data["sprint_name"],
        cycle_start_date=date.fromisoformat(decision_data["cycle_start_date"]),
        cycle_end_date=date.fromisoformat(decision_data["cycle_end_date"]),
        reasoning=decision_data.get("reasoning", ""),
        subtasks=subtasks,
    )


class ClaudeService(AIService):

    def __init__(self, use_test_model: bool = False):
        settings = get_settings()
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self._model = settings.claude_model_test if use_test_model else settings.claude_model_prod
        logger.info("ClaudeService initialized with model %s", self._model)

    def _call_claude(self, user_message: str) -> str:
        logger.debug("Sending prompt to Claude (%s chars)", len(user_message))
        response = self._client.messages.create(
            model=self._model,
            max_tokens=2048,
            system=ROLE_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        content = response.content[0].text
        logger.debug("Claude response (%s chars): %s", len(content), content[:200])
        return content

    def decide_cr_schedule(self, ticket: JiraTicket, available_cycles: List[CycleInfo]) -> AIDecision:
        prompt = (
            f"{_ticket_context(ticket)}\n\n"
            f"{_cycles_context(available_cycles)}\n\n"
            f"{WEEK_ALLOWANCE_TEXT}\n\n"
            f"{PARALLEL_RULES}\n\n"
            f"Ce ticket CR vient de passer en statut 'Schedule'.\n"
            f"Identifie le cycle le plus proche pouvant absorber la charge totale.\n"
            f"Calcule la UAT Date (fin du cycle identifié) et les subtasks par équipe.\n\n"
            f"Retourne UNIQUEMENT ce JSON :\n{OUTPUT_SCHEMA}"
        )
        raw = self._call_claude(prompt)
        decision = _parse_ai_response(raw, "cr_schedule", ticket.key)
        logger.info("CR Schedule decision for %s: %s", ticket.key, decision.cycle_name)
        return decision

    def decide_defect_approved(self, ticket: JiraTicket, available_cycles: List[CycleInfo]) -> AIDecision:
        prompt = (
            f"{_ticket_context(ticket)}\n\n"
            f"{_cycles_context(available_cycles)}\n\n"
            f"{WEEK_ALLOWANCE_TEXT}\n\n"
            f"{PRIORITY_RULES}\n\n"
            f"{PARALLEL_RULES}\n\n"
            f"Ce ticket Defect vient de passer en statut 'Approved'.\n"
            f"Applique les règles de priorité P1-P4 pour sélectionner le cycle.\n"
            f"Calcule la UAT Date et les subtasks.\n\n"
            f"Retourne UNIQUEMENT ce JSON :\n{OUTPUT_SCHEMA}"
        )
        raw = self._call_claude(prompt)
        decision = _parse_ai_response(raw, "defect_approved", ticket.key)
        logger.info("Defect Approved decision for %s: %s (priority=%s)", ticket.key, decision.cycle_name, ticket.priority)
        return decision

    def decide_sprint_creation(self, tickets: List[JiraTicket], cycle_info: CycleInfo) -> AIDecision:
        tickets_summary = "\n".join(
            f"- {t.key}: {t.summary} (PS={t.ps_workload}md, GW={t.gateway_workload}md, QA={t.qa_workload}md)"
            for t in tickets
        )
        prompt = (
            f"Cycle : {cycle_info.cycle_name}\n"
            f"Période : {cycle_info.start_date} → {cycle_info.end_date}\n\n"
            f"Tickets du cycle :\n{tickets_summary}\n\n"
            f"{WEEK_ALLOWANCE_TEXT}\n\n"
            f"{PARALLEL_RULES}\n\n"
            f"Crée la structure Sprint → Epic → Story → Subtask pour ce cycle.\n"
            f"Le sprint name doit suivre le format: 'Engineering Sprint N - cycle XX'.\n\n"
            f"Retourne UNIQUEMENT ce JSON :\n{OUTPUT_SCHEMA}"
        )
        raw = self._call_claude(prompt)
        decision = _parse_ai_response(raw, "sprint_creation", cycle_info.cycle_name)
        logger.info("Sprint creation decision for cycle %s", cycle_info.cycle_name)
        return decision
