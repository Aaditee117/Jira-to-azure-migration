# Jira to Azure DevOps Migration Tool

A full-stack tool for migrating work items from Jira to Azure DevOps.
Users enter their own Jira and Azure DevOps credentials through a web UI —
nothing is hardcoded, stored, or logged server-side. Credentials are used
only to make the API calls needed for that single request.

**Live demo:** _add your deployed Render URL here_

## Features

- Preview Jira issues before migrating anything
- Maps Jira issue types, statuses, and priorities to Azure DevOps equivalents
- Optional dry-run mode (map issues without creating them in Azure DevOps)
- Per-item success/failure reporting, with direct links to created work items
- Built with FastAPI (async) + a lightweight vanilla JS frontend
- Interactive API docs available at `/docs` (built into FastAPI)

## Tech Stack

- **Backend:** Python, FastAPI, httpx
- **Frontend:** HTML / CSS / vanilla JavaScript
- **Deployment:** Render

## Project Structure

```
jira-to-azure-migration/
├── app/
│   ├── main.py               # FastAPI app + routes
│   ├── models.py              # Pydantic request/response models
│   ├── jira_client.py         # Jira REST API client
│   ├── azure_client.py        # Azure DevOps REST API client
│   ├── field_mapping.py       # Issue type / status / priority mapping rules
│   └── migration_service.py   # Orchestrates preview + migration
├── static/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── requirements.txt
├── render.yaml
└── README.md
```

## Running Locally

```bash
git clone https://github.com/<your-username>/jira-to-azure-migration.git
cd jira-to-azure-migration
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 in your browser.

## What You'll Need

**From Jira:**
- Jira base URL, e.g. `https://yourcompany.atlassian.net`
- Your Jira account email
- A Jira API token — generate one at
  https://id.atlassian.com/manage-profile/security/api-tokens
- The project key you want to migrate (e.g. `PROJ`)

**From Azure DevOps:**
- Your organization name (from `https://dev.azure.com/{organization}`)
- The target project name
- A Personal Access Token (PAT) with **Work Items: Read & Write** scope —
  generate one from User Settings → Personal Access Tokens

## How Field Mapping Works

By default this tool assumes the Azure DevOps project uses the **Agile**
process template. Mapping rules live in `app/field_mapping.py` and can be
edited to match your own Jira workflow / ADO process:

| Jira Issue Type | Azure DevOps Work Item Type |
|---|---|
| Epic | Epic |
| Story | User Story |
| Task | Task |
| Sub-task | Task |
| Bug | Bug |

| Jira Status | Azure DevOps State |
|---|---|
| To Do / Open / Backlog | New |
| In Progress / In Review | Active |
| Done / Closed / Resolved | Closed |

## Security Notes

- Credentials submitted through the UI are passed directly to the Jira /
  Azure DevOps APIs for that request only — they are never written to
  disk, a database, or application logs.
- All traffic is served over HTTPS when deployed on Render.
- For a portfolio/demo project like this, avoid testing against
  production Jira/Azure DevOps projects with real data — use a sandbox
  or test project instead.

## Deploying to Render

1. Push this repo to GitHub.
2. On [Render](https://render.com), click **New +** → **Blueprint**, and
   point it at your repo (it will pick up `render.yaml` automatically).
   Alternatively, create a **Web Service** manually with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Once deployed, Render gives you a public HTTPS URL — that's your
   project link for your resume/GitHub/LinkedIn.

## Possible Future Improvements

- Support for migrating attachments and comments
- Configurable field-mapping via the UI instead of a static dictionary
- Batch progress streamed via WebSocket instead of a single response
- Support for Azure DevOps Basic/Scrum process templates
