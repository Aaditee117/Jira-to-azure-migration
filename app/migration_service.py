"""
Orchestrates the end-to-end migration: fetch issues from Jira, map their
fields, and create corresponding work items in Azure DevOps.
"""

from typing import Any, Dict, List

from app import azure_client, field_mapping, jira_client
from app.azure_client import AzureClientError
from app.jira_client import JiraClientError, extract_plain_text_description
from app.models import (
    JiraIssuePreview,
    MigratedItemResult,
    MigrationRequest,
    MigrationResponse,
    PreviewRequest,
    PreviewResponse,
)


async def preview_jira_issues(request: PreviewRequest) -> PreviewResponse:
    """Fetch issues from Jira and return a lightweight preview without touching Azure DevOps."""
    raw_issues = await jira_client.fetch_issues(request.jira)

    previews: List[JiraIssuePreview] = []
    for issue in raw_issues:
        fields = issue.get("fields", {})
        previews.append(
            JiraIssuePreview(
                key=issue.get("key", "UNKNOWN"),
                summary=field_mapping.extract_summary(fields),
                issue_type=field_mapping.extract_issue_type(fields),
                status=field_mapping.extract_status(fields),
                priority=field_mapping.extract_priority(fields),
            )
        )

    return PreviewResponse(total=len(previews), issues=previews)


async def run_migration(request: MigrationRequest) -> MigrationResponse:
    """
    Fetch issues from Jira, map each to an Azure DevOps work item, and
    (unless dry_run is set) create it in Azure DevOps. Errors on
    individual issues are captured per-item so one failure doesn't
    abort the whole batch.
    """
    try:
        raw_issues = await jira_client.fetch_issues(request.jira)
    except JiraClientError as exc:
        # Surface a single failed result representing the whole batch fetch failure.
        return MigrationResponse(
            total=0,
            succeeded=0,
            failed=0,
            results=[
                MigratedItemResult(
                    jira_key="N/A",
                    summary="Failed to fetch issues from Jira",
                    status="failed",
                    error=str(exc),
                )
            ],
        )

    results: List[MigratedItemResult] = []

    for issue in raw_issues:
        jira_key = issue.get("key", "UNKNOWN")
        fields: Dict[str, Any] = issue.get("fields", {})

        summary = field_mapping.extract_summary(fields)
        issue_type = field_mapping.extract_issue_type(fields)
        status_name = field_mapping.extract_status(fields)
        priority_name = field_mapping.extract_priority(fields)

        work_item_type = field_mapping.map_work_item_type(issue_type)
        state = field_mapping.map_state(status_name)
        priority = field_mapping.map_priority(priority_name)
        description = extract_plain_text_description(fields.get("description"))
        labels = fields.get("labels") or []

        if request.dry_run:
            results.append(
                MigratedItemResult(
                    jira_key=jira_key,
                    summary=summary,
                    status="skipped",
                    error="Dry run - not created in Azure DevOps",
                )
            )
            continue

        try:
            created = await azure_client.create_work_item(
                config=request.azure,
                work_item_type=work_item_type,
                title=f"[{jira_key}] {summary}",
                description=description,
                state=state,
                priority=priority,
                tags=labels,
            )
            results.append(
                MigratedItemResult(
                    jira_key=jira_key,
                    summary=summary,
                    status="success",
                    azure_work_item_id=created.get("id"),
                    azure_work_item_url=created.get("url"),
                )
            )
        except AzureClientError as exc:
            results.append(
                MigratedItemResult(
                    jira_key=jira_key,
                    summary=summary,
                    status="failed",
                    error=str(exc),
                )
            )

    succeeded = sum(1 for r in results if r.status == "success")
    failed = sum(1 for r in results if r.status == "failed")

    return MigrationResponse(
        total=len(results), succeeded=succeeded, failed=failed, results=results
    )
