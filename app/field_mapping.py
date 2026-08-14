"""
Mapping rules between Jira concepts and Azure DevOps (Agile process
template) concepts.

These mappings are intentionally simple defaults. Every team's Jira
workflow and ADO process customization differs, so treat this as a
sensible starting point rather than a universal truth. Adjust the
dictionaries below to match your own workflow if needed.
"""

from typing import Any, Dict, Optional

# Jira issue type name (lowercased) -> Azure DevOps work item type
# Assumes the Azure DevOps project uses the Agile process template.
ISSUE_TYPE_MAP: Dict[str, str] = {
    "epic": "Epic",
    "story": "User Story",
    "task": "Task",
    "sub-task": "Task",
    "subtask": "Task",
    "bug": "Bug",
}
DEFAULT_WORK_ITEM_TYPE = "Task"

# Jira status name (lowercased) -> Azure DevOps state
# Covers common default Jira workflow statuses.
STATUS_MAP: Dict[str, str] = {
    "to do": "New",
    "open": "New",
    "backlog": "New",
    "selected for development": "New",
    "in progress": "Active",
    "in review": "Active",
    "in development": "Active",
    "done": "Closed",
    "closed": "Closed",
    "resolved": "Closed",
}
DEFAULT_STATE = "New"

# Jira priority name (lowercased) -> Azure DevOps priority (1-4)
PRIORITY_MAP: Dict[str, int] = {
    "highest": 1,
    "high": 2,
    "medium": 3,
    "low": 4,
    "lowest": 4,
}
DEFAULT_PRIORITY = 3


def map_work_item_type(jira_issue_type: str) -> str:
    return ISSUE_TYPE_MAP.get(jira_issue_type.strip().lower(), DEFAULT_WORK_ITEM_TYPE)


def map_state(jira_status: str) -> str:
    return STATUS_MAP.get(jira_status.strip().lower(), DEFAULT_STATE)


def map_priority(jira_priority: Optional[str]) -> int:
    if not jira_priority:
        return DEFAULT_PRIORITY
    return PRIORITY_MAP.get(jira_priority.strip().lower(), DEFAULT_PRIORITY)


def extract_summary(jira_fields: Dict[str, Any]) -> str:
    return jira_fields.get("summary") or "(no summary)"


def extract_issue_type(jira_fields: Dict[str, Any]) -> str:
    return (jira_fields.get("issuetype") or {}).get("name", "Task")


def extract_status(jira_fields: Dict[str, Any]) -> str:
    return (jira_fields.get("status") or {}).get("name", "")


def extract_priority(jira_fields: Dict[str, Any]) -> Optional[str]:
    priority = jira_fields.get("priority")
    return priority.get("name") if priority else None
