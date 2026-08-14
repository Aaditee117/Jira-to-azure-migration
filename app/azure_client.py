"""
Thin async client around the Azure DevOps REST API for creating work items.

Docs: https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/work-items/create
Auth: HTTP Basic auth with an empty username and a Personal Access Token
      (PAT) as the password. The PAT needs "Work Items: Read & Write" scope.
"""

from typing import Any, Dict, List, Optional
from urllib.parse import quote

import httpx

from app.models import AzureConfig

API_VERSION = "7.1"


class AzureClientError(Exception):
    """Raised when the Azure DevOps API returns an error response."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


def _build_create_url(config: AzureConfig, work_item_type: str) -> str:
    org = quote(config.organization, safe="")
    project = quote(config.project, safe="")
    # Work item type must be prefixed with '$' and URL-encoded (e.g. "User Story" -> "%24User%20Story")
    encoded_type = quote(f"${work_item_type}", safe="")
    return (
        f"https://dev.azure.com/{org}/{project}/_apis/wit/workitems/"
        f"{encoded_type}?api-version={API_VERSION}"
    )


def _build_patch_document(
    title: str,
    description: str = "",
    state: Optional[str] = None,
    priority: Optional[int] = None,
    tags: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    patch: List[Dict[str, Any]] = [
        {"op": "add", "path": "/fields/System.Title", "value": title},
    ]
    if description:
        patch.append(
            {"op": "add", "path": "/fields/System.Description", "value": description}
        )
    if state:
        patch.append({"op": "add", "path": "/fields/System.State", "value": state})
    if priority is not None:
        patch.append(
            {
                "op": "add",
                "path": "/fields/Microsoft.VSTS.Common.Priority",
                "value": priority,
            }
        )
    if tags:
        patch.append(
            {"op": "add", "path": "/fields/System.Tags", "value": "; ".join(tags)}
        )
    return patch


async def create_work_item(
    config: AzureConfig,
    work_item_type: str,
    title: str,
    description: str = "",
    state: Optional[str] = None,
    priority: Optional[int] = None,
    tags: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Create a single work item in Azure DevOps. Returns a dict with
    'id' and 'url' (the human-viewable work item URL) on success.
    """
    url = _build_create_url(config, work_item_type)
    patch_document = _build_patch_document(title, description, state, priority, tags)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            url,
            json=patch_document,
            auth=("", config.pat),
            headers={"Content-Type": "application/json-patch+json"},
        )

        if response.status_code == 401:
            raise AzureClientError(
                "Azure DevOps authentication failed. Check the PAT and its scopes.", 401
            )
        if response.status_code == 404:
            raise AzureClientError(
                "Azure DevOps organization/project not found. Check the org and project names.",
                404,
            )
        if response.status_code >= 400:
            raise AzureClientError(
                f"Azure DevOps API error ({response.status_code}): {response.text}",
                response.status_code,
            )

        data = response.json()
        web_url = data.get("_links", {}).get("html", {}).get("href")
        return {"id": data.get("id"), "url": web_url}
