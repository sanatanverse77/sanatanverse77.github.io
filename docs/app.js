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

function renderStats() {
  const reels = state.catalog.reels || [];
  const stats = state.catalog.stats || {};
  document.getElementById("statTotal").textContent = stats.total_generated ?? reels.length;
  document.getElementById("statEvents").textContent =
    stats.event_reels ?? reels.filter((r) => r.type === "event_explainer").length;
  document.getElementById("statDevotional").textContent =
    stats.devotional_reels ?? reels.filter((r) => r.type === "devotional_visual").length;
  document.getElementById("statDrafts").textContent =
    stats.fb_drafts_uploaded ??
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
  return (state.catalog.reels || []).filter((r) => {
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
              <span class="chip chip-subtle">${escapeHtml(r.duration_sec || 32)}s</span>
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

            <div class="copy-grid">
              <button class="btn btn-copy" data-action="title" data-id="${escapeHtml(r.id)}">Copy Title</button>
              <button class="btn btn-copy" data-action="caption" data-id="${escapeHtml(r.id)}">Copy Description</button>
              <button class="btn btn-copy" data-action="tags" data-id="${escapeHtml(r.id)}">Copy Tags</button>
              <button class="btn btn-copy" data-action="song" data-id="${escapeHtml(r.id)}">Copy Song</button>
              <button class="btn btn-copy" data-action="all" data-id="${escapeHtml(r.id)}">Copy All</button>
              ${
                r.video_preview
                  ? `<a class="btn btn-copy" href="${escapeHtml(r.video_preview)}" download="${escapeHtml(r.artifact_filename || `${r.id}.mp4`)}">⬇ Download MP4</a>`
                  : ""
              }
            </div>

            <div class="status-row">
              ${fbBadge(r.publish?.facebook)}
              ${igBadge(r.publish?.instagram)}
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
  else if (act === "caption") copyText(reel.caption || "", "Description");
  else if (act === "tags") copyText(reel.tags_text || "", "Hashtags");
  else if (act === "song") copyText(reel.recommended_song || "", "Song name");
  else if (act === "all") {
    const bundle = `${reel.title}\n\n${reel.full_description || reel.caption}\n\nRecommended Song: ${reel.recommended_song}`;
    copyText(bundle, "Full Post Kit");
  }
});

async function init() {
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

init();
