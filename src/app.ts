interface Outreach {
  sent: number;
  reply: number;
  meeting: number;
}

interface Draft {
  subject: string;
  body: string;
  status: string;
}

interface Lead {
  company: string;
  domain: string;
  industry: string;
  website: string;
  tech_signals: string[];
  hiring_signals: string[];
  score: number;
  score_reasons: string[];
  service_fit: string;
  contact_email: string;
  status: string;
  outreach: Outreach;
  last_updated: string;
  draft: Draft;
}

const $ = <T extends HTMLElement>(selector: string): T => {
  const element = document.querySelector<T>(selector);
  if (!element) throw new Error(`Missing element: ${selector}`);
  return element;
};

let leads: Lead[] = [];

function escapeHtml(value: unknown): string {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function initials(company: string): string {
  return company
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? "Not available"
    : date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function updateMetrics(): void {
  const sent = leads.reduce((sum, lead) => sum + (lead.outreach?.sent ?? 0), 0);
  const replies = leads.reduce((sum, lead) => sum + (lead.outreach?.reply ?? 0), 0);
  const meetings = leads.reduce((sum, lead) => sum + (lead.outreach?.meeting ?? 0), 0);
  $("#total-leads").textContent = String(leads.length);
  $("#hot-leads").textContent = String(leads.filter((lead) => lead.score >= 70).length);
  $("#sent-count").textContent = String(sent);
  $("#reply-rate").textContent = sent ? `${Math.round((replies / sent) * 100)}%` : "0%";
  $("#meeting-count").textContent = String(meetings);
}

function renderTable(items: Lead[]): void {
  const body = $("#lead-table-body");
  if (!items.length) {
    body.innerHTML = `<tr><td colspan="7" class="empty">No leads match this view.</td></tr>`;
    return;
  }

  body.innerHTML = items
    .map(
      (lead, index) => `
      <tr>
        <td>
          <div class="company-cell">
            <span class="avatar">${escapeHtml(initials(lead.company))}</span>
            <div><strong>${escapeHtml(lead.company)}</strong><small>${escapeHtml(lead.industry)}</small></div>
          </div>
        </td>
        <td><span class="score ${lead.score >= 70 ? "hot" : lead.score >= 45 ? "warm" : "cold"}">${lead.score}</span></td>
        <td>${escapeHtml(lead.service_fit)}</td>
        <td><div class="signals">${lead.tech_signals.slice(0, 4).map((item) => `<span>${escapeHtml(item)}</span>`).join("")}</div></td>
        <td>${lead.hiring_signals.length ? `<span class="hiring">${lead.hiring_signals.length} role${lead.hiring_signals.length === 1 ? "" : "s"}</span>` : "<span class='muted'>No public roles</span>"}</td>
        <td><span class="status ${escapeHtml(lead.status)}">${escapeHtml(lead.status)}</span></td>
        <td><button class="draft-button" data-index="${index}" aria-label="Open draft for ${escapeHtml(lead.company)}">View draft</button></td>
      </tr>`
    )
    .join("");

  body.querySelectorAll<HTMLButtonElement>(".draft-button").forEach((button) => {
    button.addEventListener("click", () => openDraft(items[Number(button.dataset.index)]));
  });
}

function openDraft(lead: Lead): void {
  $("#modal-company").textContent = lead.company;
  $("#draft-subject").textContent = lead.draft?.subject ?? "";
  $("#draft-body").textContent = lead.draft?.body ?? "";
  $("#draft-modal").classList.add("open");
  $("#draft-modal").setAttribute("aria-hidden", "false");
}

function closeDraft(): void {
  $("#draft-modal").classList.remove("open");
  $("#draft-modal").setAttribute("aria-hidden", "true");
}

function applyFilters(): void {
  const search = ($<HTMLInputElement>("#search")).value.toLowerCase();
  const tier = ($<HTMLSelectElement>("#tier-filter")).value;
  const items = leads.filter((lead) => {
    const matchesSearch =
      !search ||
      `${lead.company} ${lead.industry} ${lead.service_fit} ${lead.tech_signals.join(" ")}`
        .toLowerCase()
        .includes(search);
    const matchesTier =
      tier === "all" ||
      (tier === "hot" && lead.score >= 70) ||
      (tier === "warm" && lead.score >= 45 && lead.score < 70) ||
      (tier === "cold" && lead.score < 45);
    return matchesSearch && matchesTier;
  });
  renderTable(items);
}

async function loadLeads(): Promise<void> {
  try {
    const response = await fetch("./data/leads.json", { cache: "no-store" });
    if (!response.ok) throw new Error(`Lead data returned ${response.status}`);
    leads = await response.json();
    leads.sort((a, b) => b.score - a.score);
    updateMetrics();
    applyFilters();
    $("#last-sync").textContent = leads.length
      ? `Last lead update: ${formatDate(leads[0].last_updated)}`
      : "No lead data";
  } catch (error) {
    $("#lead-table-body").innerHTML =
      `<tr><td colspan="7" class="empty">${escapeHtml(error instanceof Error ? error.message : "Could not load leads")}</td></tr>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  $("#search").addEventListener("input", applyFilters);
  $("#tier-filter").addEventListener("change", applyFilters);
  $("#close-modal").addEventListener("click", closeDraft);
  $("#draft-modal").addEventListener("click", (event) => {
    if (event.target === $("#draft-modal")) closeDraft();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeDraft();
  });
  loadLeads();
});
