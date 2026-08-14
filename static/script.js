const form = document.getElementById("migration-form");
const previewBtn = document.getElementById("preview-btn");
const migrateBtn = document.getElementById("migrate-btn");
const statusSection = document.getElementById("status-section");
const statusMessage = document.getElementById("status-message");
const loader = document.getElementById("loader");
const resultsSection = document.getElementById("results-section");
const summaryEl = document.getElementById("summary");
const resultsBody = document.getElementById("results-body");

function getJiraConfig() {
  return {
    base_url: document.getElementById("jira_base_url").value.trim(),
    email: document.getElementById("jira_email").value.trim(),
    api_token: document.getElementById("jira_api_token").value,
    project_key: document.getElementById("jira_project_key").value.trim(),
    jql: document.getElementById("jira_jql").value.trim() || null,
    max_results: parseInt(document.getElementById("jira_max_results").value, 10) || 50,
  };
}

function getAzureConfig() {
  return {
    organization: document.getElementById("ado_org").value.trim(),
    project: document.getElementById("ado_project").value.trim(),
    pat: document.getElementById("ado_pat").value,
  };
}

function setLoading(isLoading) {
  loader.classList.toggle("hidden", !isLoading);
  previewBtn.disabled = isLoading;
  migrateBtn.disabled = isLoading;
}

function showStatus(message, type) {
  statusSection.classList.remove("hidden");
  statusMessage.textContent = message;
  statusMessage.className = type || "";
}

async function handlePreview() {
  showStatus("Fetching issues from Jira...", "");
  setLoading(true);
  resultsSection.classList.add("hidden");

  try {
    const response = await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ jira: getJiraConfig() }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Failed to fetch Jira issues");
    }

    showStatus(`Found ${data.total} issue(s) in Jira.`, "success");

    resultsSection.classList.remove("hidden");
    summaryEl.textContent = "";
    resultsBody.innerHTML = "";

    data.issues.forEach((issue) => {
      const row = document.createElement("tr");
      row.innerHTML = `
        <td>${issue.key}</td>
        <td>${escapeHtml(issue.summary)}</td>
        <td>${escapeHtml(issue.issue_type)} / ${escapeHtml(issue.status)}</td>
        <td>&mdash;</td>
      `;
      resultsBody.appendChild(row);
    });
  } catch (err) {
    showStatus(err.message, "error");
  } finally {
    setLoading(false);
  }
}

async function handleMigrate(event) {
  event.preventDefault();
  showStatus("Running migration...", "");
  setLoading(true);
  resultsSection.classList.add("hidden");

  const dryRun = document.getElementById("dry_run").checked;

  try {
    const response = await fetch("/api/migrate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        jira: getJiraConfig(),
        azure: getAzureConfig(),
        dry_run: dryRun,
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Migration failed");
    }

    showStatus(
      `Migration complete: ${data.succeeded} succeeded, ${data.failed} failed, ${data.total} total.`,
      data.failed > 0 ? "error" : "success"
    );

    resultsSection.classList.remove("hidden");
    summaryEl.textContent = "";
    resultsBody.innerHTML = "";

    data.results.forEach((result) => {
      const row = document.createElement("tr");
      const badgeClass =
        result.status === "success"
          ? "badge-success"
          : result.status === "failed"
          ? "badge-failed"
          : "badge-skipped";

      const workItemCell = result.azure_work_item_url
        ? `<a href="${result.azure_work_item_url}" target="_blank">#${result.azure_work_item_id}</a>`
        : result.error
        ? escapeHtml(result.error)
        : "&mdash;";

      row.innerHTML = `
        <td>${escapeHtml(result.jira_key)}</td>
        <td>${escapeHtml(result.summary)}</td>
        <td><span class="badge ${badgeClass}">${result.status}</span></td>
        <td>${workItemCell}</td>
      `;
      resultsBody.appendChild(row);
    });
  } catch (err) {
    showStatus(err.message, "error");
  } finally {
    setLoading(false);
  }
}

function escapeHtml(str) {
  if (!str) return "";
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

previewBtn.addEventListener("click", handlePreview);
form.addEventListener("submit", handleMigrate);
