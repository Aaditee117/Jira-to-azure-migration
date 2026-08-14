"""
Pydantic models used to validate incoming requests and shape outgoing
responses for the migration API.

Note: credentials submitted here are used only for the duration of a
single request (to call the Jira / Azure DevOps REST APIs) and are
never written to disk, logged, or persisted anywhere.
"""

from typing import List, Optional
from pydantic import BaseModel, Field, HttpUrl


class JiraConfig(BaseModel):
    base_url: str = Field(..., description="e.g. https://yourcompany.atlassian.net")
    email: str = Field(..., description="Jira account email used to generate the API token")
    api_token: str = Field(..., description="Jira API token (Account Settings -> Security -> API tokens)")
    project_key: str = Field(..., description="Jira project key, e.g. PROJ")
    jql: Optional[str] = Field(
        default=None,
        description="Optional custom JQL. If omitted, defaults to project = <project_key>",
    )
    max_results: int = Field(default=50, ge=1, le=200)


class AzureConfig(BaseModel):
    organization: str = Field(..., description="Azure DevOps organization name, e.g. contoso")
    project: str = Field(..., description="Azure DevOps project name")
    pat: str = Field(..., description="Azure DevOps Personal Access Token with Work Items Read & Write scope")


class MigrationRequest(BaseModel):
    jira: JiraConfig
    azure: AzureConfig
    dry_run: bool = Field(
        default=False,
        description="If true, fetch and map issues but do not create work items in Azure DevOps",
    )


class PreviewRequest(BaseModel):
    jira: JiraConfig


class JiraIssuePreview(BaseModel):
    key: str
    summary: str
    issue_type: str
    status: str
    priority: Optional[str] = None


class PreviewResponse(BaseModel):
    total: int
    issues: List[JiraIssuePreview]


class MigratedItemResult(BaseModel):
    jira_key: str
    summary: str
    status: str  # "success" | "failed" | "skipped"
    azure_work_item_id: Optional[int] = None
    azure_work_item_url: Optional[str] = None
    error: Optional[str] = None


class MigrationResponse(BaseModel):
    total: int
    succeeded: int
    failed: int
    results: List[MigratedItemResult]
