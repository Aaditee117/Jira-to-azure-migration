"""
FastAPI application entry point.

Run locally with:
    uvicorn app.main:app --reload

Endpoints:
    GET  /api/health    - health check
    POST /api/preview   - fetch Jira issues without migrating them
    POST /api/migrate   - fetch Jira issues and create them in Azure DevOps
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app import migration_service
from app.jira_client import JiraClientError
from app.models import MigrationRequest, MigrationResponse, PreviewRequest, PreviewResponse

app = FastAPI(
    title="Jira to Azure DevOps Migration API",
    description="Migrate work items from Jira to Azure DevOps using credentials supplied per request.",
    version="1.0.0",
)

# Allow the frontend (served from the same app, but also useful if you
# split frontend/backend deployments later) to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}


@app.post("/api/preview", response_model=PreviewResponse)
async def preview(request: PreviewRequest):
    try:
        return await migration_service.preview_jira_issues(request)
    except JiraClientError as exc:
        raise HTTPException(status_code=exc.status_code or 400, detail=str(exc))


@app.post("/api/migrate", response_model=MigrationResponse)
async def migrate(request: MigrationRequest):
    return await migration_service.run_migration(request)


# Serve the frontend (static/index.html + assets) at the root path.
# This must be added AFTER the API routes above so /api/* takes priority.
app.mount("/static", StaticFiles(directory="static"), name="static-assets")


@app.get("/")
async def serve_index():
    return FileResponse("static/index.html")
