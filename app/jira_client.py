"""
Thin async client around the Jira Cloud REST API (v3).

Docs: https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/
Auth: HTTP Basic auth using the account email + an API token
      (https://id.atlassian.com/manage-profile/security/api-tokens)
"""

from typing import Any, Dict, List, Optional

import httpx

from app.models import JiraConfig


class JiraClientError(Exception):
    """Raised when the Jira API returns an error response."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


def _normalize_base_url(base_url: str) -> str:
    return base_url.rstrip("/")


async def fetch_issues(config: JiraConfig) -> List[Dict[str, Any]]:
    """
    Fetch issues from Jira using JQL. Returns a list of raw issue dicts
    (only the fields we care about are requested to keep payloads small).

    Uses the enhanced JQL search endpoint (POST /rest/api/3/search/jql),
    which replaced the deprecated GET /rest/api/3/search endpoint that
    Atlassian removed. This endpoint paginates with an opaque
    nextPageToken instead of startAt/total.
    """
    base_url = _normalize_base_url(config.base_url)
    jql = config.jql or f"project = {config.project_key} ORDER BY created ASC"

    url = f"{base_url}/rest/api/3/search/jql"
    fields = [
        "summary",
        "description",
        "issuetype",
        "status",
        "priority",
        "comment",
        "parent",
        "labels",
        "assignee",
    ]

    all_issues: List[Dict[str, Any]] = []
    next_page_token: Optional[str] = None

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            remaining = config.max_results - len(all_issues)
            if remaining <= 0:
                break

            body: Dict[str, Any] = {
                "jql": jql,
                "maxResults": min(remaining, 100),
                "fields": fields,
            }
            if next_page_token:
                body["nextPageToken"] = next_page_token

            response = await client.post(
                url,
                json=body,
                auth=(config.email, config.api_token),
                headers={"Accept": "application/json", "Content-Type": "application/json"},
            )

            if response.status_code == 401:
                raise JiraClientError(
                    "Jira authentication failed. Check the email and API token.", 401
                )
            if response.status_code == 404:
                raise JiraClientError(
                    "Jira project not found. Check the base URL and project key.", 404
                )
            if response.status_code >= 400:
                raise JiraClientError(
                    f"Jira API error ({response.status_code}): {response.text}",
                    response.status_code,
                )

            data = response.json()
            issues = data.get("issues", [])
            all_issues.extend(issues)

            next_page_token = data.get("nextPageToken")
            is_last = data.get("isLast", True)

            if is_last or not next_page_token or not issues:
                break

    return all_issues[: config.max_results]


def extract_plain_text_description(description_field: Any) -> str:
    """
    Jira Cloud returns the description as Atlassian Document Format (ADF),
    not plain text. This walks the ADF tree and pulls out readable text
    so it can be dropped into Azure DevOps as a plain description.
    """
    if not description_field:
        return ""

    if isinstance(description_field, str):
        return description_field

    text_parts: List[str] = []

    def walk(node: Dict[str, Any]) -> None:
        if not isinstance(node, dict):
            return
        if node.get("type") == "text" and "text" in node:
            text_parts.append(node["text"])
        for child in node.get("content", []) or []:
            walk(child)

    walk(description_field)
    return " ".join(text_parts).strip()