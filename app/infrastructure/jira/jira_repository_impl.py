from datetime import date
from typing import List, Optional
from jira import JIRA
from app.domain.entities.jira_ticket import JiraTicket
from app.domain.repositories.jira_repository import JiraRepository
from app.domain.value_objects.cycle_info import CycleInfo, SprintConfig, AIDecision
from app.infrastructure.config.settings import get_settings
from app.shared.logger import setup_logger

logger = setup_logger(__name__)


class JiraRepositoryImpl(JiraRepository):

    def __init__(self):
        settings = get_settings()
        self._client = JIRA(
            server=settings.jira_url,
            token_auth=settings.jira_token,
        )
        self._project_key = settings.jira_project_key
        logger.info("Jira client initialized for project %s", self._project_key)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _map_issue_to_ticket(self, issue) -> JiraTicket:
        fields = issue.fields
        team_assignment = []
        ps_wl = 0.0
        gw_wl = 0.0
        qa_wl = 0.0

        # Try to read custom fields — adjust field IDs to your Jira instance
        try:
            team_raw = getattr(fields, "customfield_team_assignment", None)
            if team_raw:
                team_assignment = [t.value for t in team_raw] if isinstance(team_raw, list) else [team_raw.value]
        except Exception:
            pass

        try:
            ps_wl = float(getattr(fields, "customfield_ps_workload", 0) or 0)
        except Exception:
            pass

        try:
            gw_wl = float(getattr(fields, "customfield_gateway_workload", 0) or 0)
        except Exception:
            pass

        try:
            qa_wl = float(getattr(fields, "customfield_qa_workload", 0) or 0)
        except Exception:
            pass

        timeline_start = None
        timeline_end = None
        try:
            start_raw = getattr(fields, "customfield_timeline_start", None)
            if start_raw:
                timeline_start = date.fromisoformat(str(start_raw)[:10])
        except Exception:
            pass

        try:
            end_raw = getattr(fields, "customfield_timeline_end", None)
            if end_raw:
                timeline_end = date.fromisoformat(str(end_raw)[:10])
        except Exception:
            pass

        uat_date = None
        try:
            uat_raw = getattr(fields, "customfield_uat_date", None)
            if uat_raw:
                uat_date = date.fromisoformat(str(uat_raw)[:10])
        except Exception:
            pass

        assignee_name = None
        try:
            if fields.assignee:
                assignee_name = fields.assignee.displayName
        except Exception:
            pass

        labels = list(fields.labels) if fields.labels else []

        linked = []
        try:
            for link in fields.issuelinks:
                if hasattr(link, "outwardIssue"):
                    linked.append(link.outwardIssue.key)
                elif hasattr(link, "inwardIssue"):
                    linked.append(link.inwardIssue.key)
        except Exception:
            pass

        return JiraTicket(
            key=issue.key,
            summary=fields.summary,
            issue_type=fields.issuetype.name,
            status=fields.status.name,
            priority=fields.priority.name if fields.priority else "P4",
            team_assignment=team_assignment,
            ps_workload=ps_wl,
            gateway_workload=gw_wl,
            qa_workload=qa_wl,
            timeline_start=timeline_start,
            timeline_end=timeline_end,
            uat_date=uat_date,
            labels=labels,
            assignee=assignee_name,
            description=fields.description or "",
            linked_issues=linked,
        )

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def get_tickets_by_status(self, issue_type: str, status: str) -> List[JiraTicket]:
        jql = (
            f'project = "{self._project_key}" '
            f'AND issuetype = "{issue_type}" '
            f'AND status = "{status}" '
            f'ORDER BY created ASC'
        )
        logger.info("JQL query: %s", jql)
        issues = self._client.search_issues(jql, maxResults=100)
        tickets = [self._map_issue_to_ticket(i) for i in issues]
        logger.info("Found %d tickets (type=%s, status=%s)", len(tickets), issue_type, status)
        return tickets

    def get_ticket_by_key(self, key: str) -> Optional[JiraTicket]:
        try:
            issue = self._client.issue(key)
            ticket = self._map_issue_to_ticket(issue)
            logger.info("Fetched ticket %s", key)
            return ticket
        except Exception as exc:
            logger.error("Failed to fetch ticket %s: %s", key, exc)
            return None

    def get_tickets_by_label(self, label: str) -> List[JiraTicket]:
        jql = f'project = "{self._project_key}" AND labels = "{label}" ORDER BY created ASC'
        issues = self._client.search_issues(jql, maxResults=200)
        return [self._map_issue_to_ticket(i) for i in issues]

    def get_tickets_by_uat_date(self, uat_date: date) -> List[JiraTicket]:
        jql = (
            f'project = "{self._project_key}" '
            f'AND "UAT Date" = "{uat_date.isoformat()}" '
            f'ORDER BY created ASC'
        )
        issues = self._client.search_issues(jql, maxResults=200)
        return [self._map_issue_to_ticket(i) for i in issues]

    def get_current_cycle_load(self, cycle_name: str) -> CycleInfo:
        tickets = self.get_tickets_by_label(cycle_name)
        total_ps = sum(t.ps_workload for t in tickets)
        total_gw = sum(t.gateway_workload for t in tickets)
        total_qa = sum(t.qa_workload for t in tickets)
        # Minimal CycleInfo; dates should come from cycle config
        return CycleInfo(
            cycle_name=cycle_name,
            cycle_number=0,
            start_date=date.today(),
            end_date=date.today(),
            current_load_ps=total_ps,
            current_load_gateway=total_gw,
            current_load_qa=total_qa,
        )

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def update_uat_date(self, ticket_key: str, uat_date: date) -> bool:
        try:
            issue = self._client.issue(ticket_key)
            # Replace "customfield_uat_date" with actual Jira custom field ID
            issue.update(fields={"customfield_uat_date": uat_date.isoformat()})
            logger.info("Updated UAT Date on %s to %s", ticket_key, uat_date)
            return True
        except Exception as exc:
            logger.error("Failed to update UAT Date on %s: %s", ticket_key, exc)
            return False

    def update_label(self, ticket_key: str, label: str) -> bool:
        try:
            issue = self._client.issue(ticket_key)
            existing = list(issue.fields.labels or [])
            if label not in existing:
                existing.append(label)
            issue.update(fields={"labels": existing})
            logger.info("Updated label on %s: added '%s'", ticket_key, label)
            return True
        except Exception as exc:
            logger.error("Failed to update label on %s: %s", ticket_key, exc)
            return False

    # ------------------------------------------------------------------
    # Sprint / Epic / Story / Subtask
    # ------------------------------------------------------------------

    def sprint_exists(self, cycle_name: str) -> bool:
        try:
            boards = self._client.boards(projectKeyOrID=self._project_key, type="scrum")
            for board in boards:
                sprints = self._client.sprints(board.id, state="future,active")
                for sprint in sprints:
                    if cycle_name.lower() in sprint.name.lower():
                        logger.info("Sprint for %s already exists: %s", cycle_name, sprint.name)
                        return True
            return False
        except Exception as exc:
            logger.error("Error checking sprint existence for %s: %s", cycle_name, exc)
            return False

    def create_sprint(self, sprint_config: SprintConfig) -> Optional[str]:
        try:
            boards = self._client.boards(projectKeyOrID=self._project_key, type="scrum")
            if not boards:
                logger.error("No scrum board found for project %s", self._project_key)
                return None
            board_id = boards[0].id
            sprint = self._client.create_sprint(
                name=sprint_config.sprint_name,
                board_id=board_id,
                startDate=sprint_config.start_date.isoformat(),
                endDate=sprint_config.end_date.isoformat(),
            )
            logger.info("Created sprint '%s' (id=%s)", sprint_config.sprint_name, sprint.id)
            return str(sprint.id)
        except Exception as exc:
            logger.error("Failed to create sprint '%s': %s", sprint_config.sprint_name, exc)
            return None

    def create_epic(self, ticket: JiraTicket, sprint_id: str, decision: AIDecision) -> Optional[str]:
        try:
            summary = f"[MTP] {ticket.summary}" if ticket.is_mtp else ticket.summary
            fields = {
                "project": {"key": self._project_key},
                "summary": summary,
                "issuetype": {"name": "Epic"},
                "customfield_sprint": int(sprint_id),
            }
            if ticket.timeline_start:
                fields["customfield_timeline_start"] = ticket.timeline_start.isoformat()
            if ticket.timeline_end:
                fields["customfield_timeline_end"] = ticket.timeline_end.isoformat()

            epic = self._client.create_issue(fields=fields)
            logger.info("Created Epic %s for ticket %s", epic.key, ticket.key)
            return epic.key
        except Exception as exc:
            logger.error("Failed to create Epic for %s: %s", ticket.key, exc)
            return None

    def create_story(self, epic_key: str, ticket: JiraTicket, sprint_id: str, decision: AIDecision) -> Optional[str]:
        try:
            summary = f"[MTP] {ticket.summary}" if ticket.is_mtp else ticket.summary
            last_subtask = decision.subtasks[-1] if decision.subtasks else None
            due_date = last_subtask.due_date if last_subtask else decision.cycle_end_date

            fields = {
                "project": {"key": self._project_key},
                "summary": summary,
                "issuetype": {"name": "Story"},
                "customfield_sprint": int(sprint_id),
                "customfield_epic_link": epic_key,
            }
            if ticket.timeline_start:
                fields["customfield_timeline_start"] = ticket.timeline_start.isoformat()
            fields["customfield_timeline_end"] = due_date.isoformat()

            story = self._client.create_issue(fields=fields)
            logger.info("Created Story %s under Epic %s", story.key, epic_key)
            return story.key
        except Exception as exc:
            logger.error("Failed to create Story under %s: %s", epic_key, exc)
            return None

    def create_subtask(
        self,
        story_key: str,
        team: str,
        assignee: Optional[str],
        start_date: date,
        due_date: date,
        workload_days: float,
    ) -> Optional[str]:
        try:
            fields = {
                "project": {"key": self._project_key},
                "summary": f"{team} - Work",
                "issuetype": {"name": "Sub-task"},
                "parent": {"key": story_key},
                "customfield_timeline_start": start_date.isoformat(),
                "customfield_timeline_end": due_date.isoformat(),
            }
            if assignee:
                fields["assignee"] = {"name": assignee}

            subtask = self._client.create_issue(fields=fields)
            logger.info(
                "Created Subtask %s (team=%s, %s→%s, %.1f md)",
                subtask.key, team, start_date, due_date, workload_days,
            )
            return subtask.key
        except Exception as exc:
            logger.error("Failed to create Subtask under %s: %s", story_key, exc)
            return None
