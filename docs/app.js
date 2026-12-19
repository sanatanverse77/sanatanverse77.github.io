const state = {
  catalog: { reels: [], upcoming_events: [], stats: {} },
  filter: "all",
  query: "",
};

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.remove("show"), 2100);
}

async function copyText(text, label) {
  try {
    await navigator.clipboard.writeText(text);
    showToast(`Copied ${label}!`);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
    showToast(`Copied ${label}!`);
  }
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function daysLabel(days) {
  if (days === 0) return "Today! 🔥";
  if (days === 1) return "Tomorrow";
  if (days <= 3) return `In ${days} days (Active)`;
  return `In ${days} days`;
}

function fbBadge(fb) {
  const status = fb?.status || "staged_no_secrets";
  if (status === "draft_uploaded") return `<span class="chip chip-emerald">FB Draft Uploaded ✓</span>`;
  if (status === "error") return `<span class="chip chip-warn" title="${escapeHtml(fb?.message)}">FB Draft Error</span>`;
  return `<span class="chip chip-subtle">FB Draft Ready</span>`;
}

function igBadge(ig) {
  return `<span class="chip chip-gold">IG: Attach Song &amp; Post</span>`;
}

const RETENTION_MS = 48 * 60 * 60 * 1000;

function parseReelCreatedMs(reel) {
  if (reel.created_at_utc) {
    const t = Date.parse(reel.created_at_utc);
    if (!Number.isNaN(t)) return t;
  }
  const ist = String(reel.created_at_ist || "").replace("IST", "").trim();
  if (ist) {
    // Parse "YYYY-MM-DD HH:MM" as IST (+05:30)
    const iso = ist.replace(" ", "T") + ":00+05:30";
    const t = Date.parse(iso);
    if (!Number.isNaN(t)) return t;
  }
  if (reel.date) {
    const t = Date.parse(`${reel.date}T00:00:00+05:30`);
    if (!Number.isNaN(t)) return t;
  }
  return Date.now();
}

function activeReels() {
  const now = Date.now();
  return (state.catalog.reels || []).filter((r) => now - parseReelCreatedMs(r) < RETENTION_MS);
}

function expiryLabel(reel) {
  const expMs = reel.expires_at_utc
    ? Date.parse(reel.expires_at_utc)
    : parseReelCreatedMs(reel) + RETENTION_MS;
  const rem = Math.max(0, expMs - Date.now());
  const hrs = Math.floor(rem / 3600000);
  const mins = Math.floor((rem % 3600000) / 60000);
  return `⏳ ${hrs}h ${mins}m left`;
}

function renderStats() {
  const reels = activeReels();
  document.getElementById("statTotal").textContent = reels.length;
  document.getElementById("statEvents").textContent =
    reels.filter((r) => r.type === "event_explainer").length;
  document.getElementById("statDevotional").textContent =
    reels.filter((r) => r.type === "devotional_visual").length;
  document.getElementById("statDrafts").textContent =
    reels.filter((r) => r.publish?.facebook?.status === "draft_uploaded").length;
  if (state.catalog.last_updated_ist) {
    document.getElementById("lastUpdated").textContent = `Updated ${state.catalog.last_updated_ist}`;
  }
}

function renderEvents() {
  const strip = document.getElementById("eventsStrip");
  const events = state.catalog.upcoming_events || [];
  document.getElementById("eventCountChip").textContent = `${events.length} Upcoming`;
  if (!events.length) {
    strip.innerHTML = `<div class="muted">No upcoming festivals in the current window — daily runs will craft cinematic devotional Reels.</div>`;
    return;
  }
  strip.innerHTML = events
    .slice(0, 8)
    .map((ev) => {
      const soon = ev.days_away <= (ev.lead_days ?? 3);
      return `
        <article class="event-card ${soon ? "soon" : ""}">
          <div class="event-top">
            <span class="event-date">${escapeHtml(ev.date)}</span>
            <span class="chip ${soon ? "chip-gold" : "chip-subtle"}">${escapeHtml(daysLabel(ev.days_away))}</span>
          </div>
          <div class="event-name">${escapeHtml(ev.name_en)}</div>
          <div class="event-hi">${escapeHtml(ev.name_hi)}</div>
          <div class="event-song">🎵 ${escapeHtml(ev.recommended_song || "Soft devotional flute")}</div>
        </article>
      `;
    })
    .join("");
}

function filteredReels() {
  const q = state.query.trim().toLowerCase();
  return activeReels().filter((r) => {
    if (state.filter === "event_explainer" && r.type !== "event_explainer") return false;
    if (state.filter === "devotional_visual" && r.type !== "devotional_visual") return false;
    if (state.filter === "draft_uploaded" && r.publish?.facebook?.status !== "draft_uploaded") return false;
    if (!q) return true;
    const hay = [r.title, r.headline_hi, r.deity, r.recommended_song, r.tags_text, r.caption]
      .join(" ")
      .toLowerCase();
    return hay.includes(q);
  });
}

function renderReels() {
  const grid = document.getElementById("reelsGrid");
  const reels = filteredReels();
  if (!reels.length) {
    grid.innerHTML = `
      <div class="empty-state">
        <h3>No Reels Match Yet</h3>
        <p>Run the <strong>SanatanVerse Daily Reels Pipeline</strong> workflow on GitHub Actions to generate your first batch of 2× (≥32s) vertical Reels with enhanced Hindi voiceover, titles, tags, song picks, and Facebook Drafts!</p>
        <a href="https://github.com/sanatanverse77/sanatanverse77.github.io/actions" target="_blank" rel="noopener" class="btn btn-gold">Run First Batch on GitHub</a>
      </div>
    `;
    return;
  }

  grid.innerHTML = reels
    .map((r, idx) => {
      const isEvent = r.type === "event_explainer";
      const typeLabel = isEvent ? "Event • Hindi Voice" : "Devotional • Song Reel";
      const mediaHtml = r.video_preview
        ? `<video controls preload="metadata" poster="${escapeHtml(r.thumbnail || "assets/logo.jpg")}" src="${escapeHtml(r.video_preview)}"></video>`
        : `<img src="${escapeHtml(r.thumbnail || "assets/logo.jpg")}" alt="${escapeHtml(r.title)}" loading="lazy" />`;

      return `
        <article class="reel-card" data-idx="${idx}">
          <div class="media-wrap">
            ${mediaHtml}
            <div class="media-badges">
              <span class="chip ${isEvent ? "chip-emerald" : "chip-gold"}">${typeLabel}</span>
              <span class="chip chip-subtle">${escapeHtml(r.duration_sec || 32)}s • ${escapeHtml(expiryLabel(r))}</span>
            </div>
          </div>
          <div class="reel-body">
            <div>
              <h3 class="reel-title">${escapeHtml(r.title)}</h3>
              <div class="reel-hi">${escapeHtml(r.headline_hi || "")}</div>
              <div class="reel-meta">
                <span>📅 ${escapeHtml(r.date)} • Slot ${escapeHtml(r.slot)}</span>
                <span>• ${escapeHtml(r.deity || "SanatanVerse")}</span>
                ${r.needs_voice ? `<span>• 🎙️ ${escapeHtml(r.voice_engine || "Enhanced Hindi TTS")}</span>` : ""}
              </div>
            </div>

            <div class="song-box">
              <strong>🎵 Recommended Background Song</strong>
              <div>${escapeHtml(r.recommended_song || "Soft Devotional Flute")}</div>
              ${r.song_start_hint ? `<div class="song-hint">${escapeHtml(r.song_start_hint)}</div>` : ""}
            </div>

            <div class="caption-preview">${escapeHtml(r.full_description || r.caption || "")}</div>

            <div class="ig-kit">
              <div class="ig-kit-head">
                <span>📸 @sanatanverse23 Kit</span>
                <span class="muted" style="font-size:0.7rem;text-transform:none;">Tap to copy &amp; upload</span>
              </div>
              <div class="ig-kit-btns">
                <button class="btn-ig" data-action="ig-caption" data-id="${escapeHtml(r.id)}">📋 Copy IG Caption</button>
                <button class="btn-ig" data-action="ig-tags" data-id="${escapeHtml(r.id)}"># Copy IG Tags</button>
                <button class="btn-ig" data-action="ig-song" data-id="${escapeHtml(r.id)}">♪ Copy Song</button>
                ${
                  r.video_preview
                    ? `<a class="btn-ig" href="${escapeHtml(r.video_preview)}" download="${escapeHtml(r.artifact_filename || `${r.id}.mp4`)}">⬇ Video</a>`
                    : ""
                }
              </div>
            </div>

            <div class="copy-grid">
              ${
                r.publish?.facebook?.status !== "draft_uploaded" && r.video_preview
                  ? `<button class="btn btn-draft" data-action="send-draft" data-id="${escapeHtml(r.id)}">📤 Send to FB Draft</button>`
                  : ""
              }
              <button class="btn btn-copy" data-action="title" data-id="${escapeHtml(r.id)}">Copy Title</button>
              <button class="btn btn-copy" data-action="caption" data-id="${escapeHtml(r.id)}">Copy FB Description</button>
              <button class="btn btn-copy" data-action="all" data-id="${escapeHtml(r.id)}">Copy All</button>
            </div>

            <div class="status-row">
              ${fbBadge(r.publish?.facebook)}
              ${igBadge(r.publish?.instagram)}
              ${
                r.publish?.facebook?.status === "error" && r.publish?.facebook?.message
                  ? `<div class="fb-error-note">⚠️ ${escapeHtml(r.publish.facebook.message)}</div>`
                  : ""
              }
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

document.getElementById("filterTabs").addEventListener("click", (e) => {
  const btn = e.target.closest(".tab");
  if (!btn) return;
  document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  state.filter = btn.dataset.filter;
  renderReels();
});

document.getElementById("searchInput").addEventListener("input", (e) => {
  state.query = e.target.value;
  renderReels();
});

document.getElementById("reelsGrid").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-action]");
  if (!btn) return;
  const reel = (state.catalog.reels || []).find((r) => r.id === btn.dataset.id);
  if (!reel) return;
  const act = btn.dataset.action;
  if (act === "title") copyText(reel.title || "", "Title");
  else if (act === "caption") copyText(reel.full_description || reel.caption || "", "FB Description");
  else if (act === "tags" || act === "ig-tags") copyText(reel.tags_text || "", "Instagram Hashtags");
  else if (act === "song" || act === "ig-song") copyText(reel.recommended_song || "", "Song name");
  else if (act === "ig-caption") {
    const cleanCaption = (reel.caption || "").trim();
    const tags = (reel.tags_text || "").trim();
    const igReady = tags ? `${cleanCaption}\n.\n.\n${tags}` : cleanCaption;
    copyText(igReady, "Instagram Caption + Tags");
  }
  else if (act === "send-draft") sendSingleReelToFbDraft(reel, btn);
  else if (act === "all") {
    const bundle = `${reel.title}\n\n${reel.full_description || reel.caption}\n\nRecommended Song: ${reel.recommended_song}`;
    copyText(bundle, "Full Post Kit");
  }
});

async function loadCatalog() {
  try {
    const res = await fetch(`data/catalog.json?v=${Date.now()}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    state.catalog = await res.json();
  } catch (err) {
    console.warn("Using empty catalog:", err);
  }
  renderStats();
  renderEvents();
  renderReels();
}

// --- On-demand "Generate Reel -> FB Draft" trigger (uses localStorage token ONLY on user's device) ---
const GH_OWNER = "sanatanverse77";
const GH_REPO = "sanatanverse77.github.io";
const GH_WORKFLOW = "daily-reels.yml";
const GH_DRAFT_WORKFLOW = "upload-draft.yml";
const TOKEN_KEY = "sanatanverse_gh_pat";

async function pollDraftRun(token, triggeredAtMs, btn, reelTitle) {
  const url = `https://api.github.com/repos/${GH_OWNER}/${GH_REPO}/actions/workflows/${GH_DRAFT_WORKFLOW}/runs?event=workflow_dispatch&per_page=5`;
  try {
    const res = await fetch(url, {
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.github+json",
      },
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const run = (data.workflow_runs || []).find(
      (r) => new Date(r.created_at).getTime() >= triggeredAtMs - 15000
    );
    if (!run || run.status !== "completed") {
      setTimeout(() => pollDraftRun(token, triggeredAtMs, btn, reelTitle), 5000);
      return;
    }
    if (run.conclusion === "success") {
      btn.textContent = "✓ Sent to FB Draft!";
      showToast(`"${reelTitle}" uploaded to FB Drafts ✓`);
      setTimeout(() => loadCatalog(), 3500);
    } else {
      btn.disabled = false;
      btn.textContent = "📤 Retry FB Draft";
      showToast("Draft upload failed — check status / Actions log");
      setTimeout(() => loadCatalog(), 2500);
    }
  } catch {
    btn.disabled = false;
    btn.textContent = "📤 Send to FB Draft";
  }
}

async function sendSingleReelToFbDraft(reel, btn) {
  const token = getSavedToken();
  if (!token) {
    openModal();
    setRunStatus("First paste & save your one-time GitHub Browser Key above, then click 'Send to FB Draft'.", "err");
    tokenInput.focus();
    return;
  }

  btn.disabled = true;
  btn.textContent = "⏳ Sending to FB Draft...";
  const triggeredAtMs = Date.now();

  try {
    const res = await fetch(
      `https://api.github.com/repos/${GH_OWNER}/${GH_REPO}/actions/workflows/${GH_DRAFT_WORKFLOW}/dispatches`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: "application/vnd.github+json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ref: "main",
          inputs: { reel_id: reel.id },
        }),
      }
    );
    if (res.status === 204) {
      showToast("Uploading to Facebook Drafts (~20–30s)...");
      setTimeout(() => pollDraftRun(token, triggeredAtMs, btn, reel.title), 5000);
      return;
    }
    btn.disabled = false;
    btn.textContent = "📤 Send to FB Draft";
    showToast(`Error triggering draft upload (HTTP ${res.status})`);
  } catch (err) {
    btn.disabled = false;
    btn.textContent = "📤 Send to FB Draft";
    showToast(`Network error: ${err.message}`);
  }
}

const modal = document.getElementById("generateModal");
const openModalBtn = document.getElementById("openGenerateModalBtn");
const closeModalBtn = document.getElementById("closeGenerateModalBtn");
const tokenInput = document.getElementById("ghTokenInput");
const tokenStatusChip = document.getElementById("tokenStatusChip");
const saveTokenBtn = document.getElementById("saveTokenBtn");
const clearTokenBtn = document.getElementById("clearTokenBtn");
const triggerBtn = document.getElementById("triggerGenerateBtn");
const statusBox = document.getElementById("runStatusBox");
const statusDot = document.getElementById("runStatusDot");
const statusText = document.getElementById("runStatusText");
const runLogLink = document.getElementById("runLogLink");

let pollTimer = null;

function getSavedToken() {
  return (localStorage.getItem(TOKEN_KEY) || "").trim();
}

function syncTokenUI() {
  const saved = getSavedToken();
  if (saved) {
    tokenInput.value = saved;
    tokenStatusChip.textContent = "Saved on this browser ✓";
    tokenStatusChip.className = "chip chip-emerald";
  } else {
    tokenInput.value = "";
    tokenStatusChip.textContent = "Not saved";
    tokenStatusChip.className = "chip chip-subtle";
  }
}

function setRunStatus(text, stateClass = "", logUrl = "") {
  statusBox.hidden = false;
  statusText.textContent = text;
  statusDot.className = `status-dot ${stateClass}`.trim();
  if (logUrl) runLogLink.href = logUrl;
}

function openModal() {
  syncTokenUI();
  modal.classList.add("open");
  modal.setAttribute("aria-hidden", "false");
}

function closeModal() {
  modal.classList.remove("open");
  modal.setAttribute("aria-hidden", "true");
}

openModalBtn?.addEventListener("click", openModal);
closeModalBtn?.addEventListener("click", closeModal);
modal?.addEventListener("click", (e) => {
  if (e.target === modal) closeModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && modal?.classList.contains("open")) closeModal();
});

saveTokenBtn?.addEventListener("click", () => {
  const val = tokenInput.value.trim();
  if (!val) {
    showToast("Paste a GitHub token first");
    return;
  }
  localStorage.setItem(TOKEN_KEY, val);
  syncTokenUI();
  showToast("Token saved locally in this browser!");
});

clearTokenBtn?.addEventListener("click", () => {
  localStorage.removeItem(TOKEN_KEY);
  syncTokenUI();
  showToast("Saved token removed");
});

async function pollLatestRun(token, triggeredAtMs) {
  clearTimeout(pollTimer);
  const url = `https://api.github.com/repos/${GH_OWNER}/${GH_REPO}/actions/workflows/${GH_WORKFLOW}/runs?event=workflow_dispatch&per_page=5`;
  try {
    const res = await fetch(url, {
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.github+json",
      },
    });
    if (!res.ok) throw new Error(`Status check failed (HTTP ${res.status})`);
    const data = await res.json();
    const run = (data.workflow_runs || []).find(
      (r) => new Date(r.created_at).getTime() >= triggeredAtMs - 15000
    );
    if (!run) {
      setRunStatus("Queued — waiting for GitHub runner to appear...", "");
      pollTimer = setTimeout(() => pollLatestRun(token, triggeredAtMs), 6000);
      return;
    }

    if (run.status !== "completed") {
      setRunStatus(`Generating Reel (${run.status.replaceAll("_", " ")}) — usually ~1.5–2.5 min...`, "", run.html_url);
      pollTimer = setTimeout(() => pollLatestRun(token, triggeredAtMs), 8000);
      return;
    }

    if (run.conclusion === "success") {
      setRunStatus("Done! Reel created, FB Draft triggered & Dashboard updating ✓", "ok", run.html_url);
      showToast("Generation complete! Refreshing reels...");
      setTimeout(() => loadCatalog(), 4000);
      triggerBtn.disabled = false;
      triggerBtn.textContent = "⚡ Start Generation Now";
    } else {
      setRunStatus(`Workflow finished with: ${run.conclusion}. Check live logs.`, "err", run.html_url);
      triggerBtn.disabled = false;
      triggerBtn.textContent = "⚡ Start Generation Now";
    }
  } catch (err) {
    setRunStatus(`Could not poll status (${err.message}). Check Actions Log.`, "err");
    triggerBtn.disabled = false;
    triggerBtn.textContent = "⚡ Start Generation Now";
  }
}

triggerBtn?.addEventListener("click", async () => {
  const token = tokenInput.value.trim() || getSavedToken();
  if (!token) {
    setRunStatus("Paste & save your one-time GitHub Fine-Grained Token above, or click 'Or Run on GitHub ↗'.", "err");
    tokenInput.focus();
    return;
  }
  localStorage.setItem(TOKEN_KEY, token);
  syncTokenUI();

  const slots = document.getElementById("genSlots").value;
  const mode = document.getElementById("genMode").value;
  const sendDraft = document.getElementById("genSendDraft").checked;
  const triggeredAtMs = Date.now();

  triggerBtn.disabled = true;
  triggerBtn.textContent = "⏳ Starting...";
  setRunStatus("Sending request to GitHub Actions...", "");

  try {
    const res = await fetch(
      `https://api.github.com/repos/${GH_OWNER}/${GH_REPO}/actions/workflows/${GH_WORKFLOW}/dispatches`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: "application/vnd.github+json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ref: "main",
          inputs: {
            slots,
            mode,
            skip_upload: !sendDraft,
          },
        }),
      }
    );

    if (res.status === 204) {
      showToast("Generation started on GitHub Actions!");
      setRunStatus("Triggered! Waiting for GitHub runner to start...", "");
      pollTimer = setTimeout(() => pollLatestRun(token, triggeredAtMs), 5000);
      return;
    }

    const errText = await res.text();
    let msg = `GitHub API error (${res.status})`;
    try {
      const parsed = JSON.parse(errText);
      if (parsed.message) msg = `${msg}: ${parsed.message}`;
    } catch {}
    setRunStatus(msg, "err");
    triggerBtn.disabled = false;
    triggerBtn.textContent = "⚡ Start Generation Now";
  } catch (err) {
    setRunStatus(`Network error: ${err.message}`, "err");
    triggerBtn.disabled = false;
    triggerBtn.textContent = "⚡ Start Generation Now";
  }
});

loadCatalog();
