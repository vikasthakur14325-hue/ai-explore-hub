// AI Explore Hub — Admin Command Center & Real-Time Caller Controller

const ADMIN_TOKEN_KEY = "ai_explore_admin_token";

const state = {
  token: localStorage.getItem(ADMIN_TOKEN_KEY) || "",
  admin: null,
  view: "overview",
  soundEnabled: true,
  sseSource: null,
  liveSessions: [],
  notifFilter: "all",
  userSearch: "",
  tickTimer: null,
  pollTimer: null,
  unreadCount: 0,
  audioCtx: null,
};

function $(id) {
  return document.getElementById(id);
}

function plural(count, singular, pluralForm = `${singular}s`) {
  return `${count} ${count === 1 ? singular : pluralForm}`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatDuration(seconds) {
  const s = Math.max(0, Math.floor(seconds || 0));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const secs = s % 60;
  if (hrs > 0) return `${hrs}h ${mins}m ${secs}s`;
  if (mins > 0) return `${mins}m ${String(secs).padStart(2, "0")}s`;
  return `${secs}s`;
}

function formatTimeAgo(iso) {
  if (!iso) return "—";
  const diff = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000));
  if (diff < 10) return "just now";
  if (diff < 60) return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return new Date(iso).toLocaleDateString();
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const res = await fetch(path, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || "Request failed.");
  }
  return data;
}

// ---------------------------------------------------------------------------
// Synthesized Incoming Caller Chime (Web Audio API — zero external audio file)
// ---------------------------------------------------------------------------

function playCallerChime(isReview = false) {
  if (!state.soundEnabled) return;
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    if (!state.audioCtx) state.audioCtx = new Ctx();
    if (state.audioCtx.state === "suspended") state.audioCtx.resume().catch(() => {});

    const ctx = state.audioCtx;
    const now = ctx.currentTime;
    const notes = isReview ? [659.25, 880] : [523.25, 659.25, 783.99];
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now + idx * 0.11);
      gain.gain.setValueAtTime(0.001, now + idx * 0.11);
      gain.gain.exponentialRampToValueAtTime(0.12, now + idx * 0.11 + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.11 + 0.34);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + idx * 0.11);
      osc.stop(now + idx * 0.11 + 0.36);
    });
  } catch {
    // Browser autoplay policies may defer audio until interaction
  }
}

// ---------------------------------------------------------------------------
// Real-Time Incoming Caller Popup Queue
// ---------------------------------------------------------------------------

function showCallerPopup(notif) {
  const stack = $("callerStack");
  // Cap visible popups to 3 so screen stays crisp
  while (stack.children.length >= 3) {
    stack.removeChild(stack.firstElementChild);
  }

  const meta = notif.meta || {};
  const isReview = notif.event_type === "review_submitted";
  const isCaller = notif.severity === "caller" || notif.event_type === "tool_opened" || notif.event_type === "user_joined";

  const kicker =
    notif.event_type === "tool_opened"
      ? "LIVE CALLER · EXPLORING TOOL"
      : notif.event_type === "user_joined"
      ? "INCOMING CALLER · USER ONLINE"
      : notif.event_type === "review_submitted"
      ? "NEW REVIEW ALERT"
      : "ACTIVITY NOTIFICATION";

  const card = document.createElement("div");
  card.className = `caller-card ${isReview ? "review" : isCaller ? "caller" : "info"}`;
  if (meta.visit_id) card.dataset.visitId = String(meta.visit_id);

  const durationBadge =
    typeof meta.duration_seconds === "number" && meta.duration_seconds > 0
      ? `<div><strong>Time Spent:</strong> <span class="caller-dur">${formatDuration(meta.duration_seconds)}</span></div>`
      : notif.event_type === "tool_opened"
      ? `<div><strong>Live Timer:</strong> <span class="caller-dur" data-live-visit="${escapeHtml(meta.visit_id || "")}">0s</span></div>`
      : "";

  card.innerHTML = `
    <div class="caller-top">
      <div class="caller-ring" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          ${
            isReview
              ? '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>'
              : '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>'
          }
        </svg>
      </div>
      <div style="min-width:0;">
        <div class="caller-kicker">${escapeHtml(kicker)}</div>
        <div class="caller-title">${escapeHtml(notif.title)}</div>
      </div>
    </div>
    <div class="caller-details">
      ${meta.user_name ? `<div><strong>User:</strong> ${escapeHtml(meta.user_name)}${meta.role_title ? ` · ${escapeHtml(meta.role_title)}` : ""}</div>` : ""}
      ${meta.user_email ? `<div><strong>Email:</strong> ${escapeHtml(meta.user_email)}</div>` : ""}
      ${meta.tool_name ? `<div><strong>Tool:</strong> ${escapeHtml(meta.tool_name)}</div>` : ""}
      ${meta.device ? `<div><strong>Device:</strong> ${escapeHtml(meta.device)}</div>` : ""}
      ${durationBadge}
      ${!meta.user_name ? `<div>${escapeHtml(notif.message)}</div>` : ""}
    </div>
    <div class="caller-actions">
      ${notif.user_id ? `<button class="btn btn-emerald" type="button" data-inspect="${notif.user_id}">Inspect User</button>` : ""}
      <button class="btn btn-secondary" type="button" data-dismiss="1" style="background:rgba(255,255,255,0.12);border-color:rgba(255,255,255,0.18);color:#fff;">Dismiss</button>
    </div>
  `;

  card.querySelector("[data-dismiss]").addEventListener("click", () => card.remove());
  const inspectBtn = card.querySelector("[data-inspect]");
  if (inspectBtn) {
    inspectBtn.addEventListener("click", () => {
      openUserDrawer(Number(inspectBtn.dataset.inspect));
      card.remove();
    });
  }

  stack.appendChild(card);
  playCallerChime(isReview);

  // Auto-dismiss after 18s if user doesn't interact
  setTimeout(() => {
    if (card.isConnected) card.remove();
  }, 18000);
}

// ---------------------------------------------------------------------------
// SSE Live Stream & Fallback Sync
// ---------------------------------------------------------------------------

function connectEventStream() {
  disconnectEventStream();
  if (!state.token) return;

  const url = `/api/admin/stream?token=${encodeURIComponent(state.token)}`;
  const source = new EventSource(url);
  state.sseSource = source;

  source.addEventListener("connected", () => {
    $("sseStatusPill").classList.remove("offline");
    $("sseStatusText").textContent = "LIVE CALLER CONNECTED";
  });

  source.addEventListener("notification", (e) => {
    try {
      const msg = JSON.parse(e.data);
      const notif = msg.data;
      state.unreadCount += 1;
      updateBadges();
      showCallerPopup(notif);
      if (state.view === "notifications" || state.view === "overview") {
        renderCurrentView();
      }
    } catch (err) {
      console.warn("Bad SSE notification:", err);
    }
  });

  source.addEventListener("live_update", (e) => {
    try {
      const msg = JSON.parse(e.data);
      const p = msg.data;
      if (p.action === "ended") {
        state.liveSessions = state.liveSessions.filter((s) => s.visit_id !== p.visit_id);
      } else {
        const existing = state.liveSessions.find((s) => s.visit_id === p.visit_id);
        if (existing) {
          existing.duration_seconds = p.duration_seconds;
        } else {
          state.liveSessions.unshift({
            visit_id: p.visit_id,
            user_id: p.user_id,
            user_name: p.user_name,
            user_email: p.user_email,
            role_title: p.role_title,
            tool_name: p.tool_name,
            tool_slug: p.tool_slug,
            duration_seconds: p.duration_seconds || 0,
            device_info: p.device || "Desktop Browser",
          });
        }
        // Update live caller popup timer if visible
        const durEl = document.querySelector(`[data-live-visit="${p.visit_id}"]`);
        if (durEl) durEl.textContent = formatDuration(p.duration_seconds || 0);
      }
      updateBadges();
      if (state.view === "live") renderLiveViewOnly();
    } catch (err) {
      console.warn("Bad SSE live_update:", err);
    }
  });

  source.onerror = () => {
    $("sseStatusPill").classList.add("offline");
    $("sseStatusText").textContent = "RECONNECTING...";
  };
}

function disconnectEventStream() {
  if (state.sseSource) {
    state.sseSource.close();
    state.sseSource = null;
  }
}

function updateBadges() {
  const liveCount = state.liveSessions.length;
  $("liveBadge").textContent = String(liveCount);
  $("liveBadge").classList.toggle("hidden", liveCount === 0);

  $("unreadBadge").textContent = String(state.unreadCount);
  $("unreadBadge").classList.toggle("hidden", state.unreadCount === 0);
}

async function syncHeaderState() {
  try {
    const [live, notifs] = await Promise.all([
      api("/api/admin/live-sessions"),
      api("/api/admin/notifications?limit=1"),
    ]);
    state.liveSessions = live.sessions || [];
    state.unreadCount = notifs.unread_count || 0;
    updateBadges();
  } catch {
    // ignore transient poll error
  }
}

// ---------------------------------------------------------------------------
// Admin Auth
// ---------------------------------------------------------------------------

async function initAuth() {
  if (!state.token) {
    showLogin();
    return;
  }
  try {
    const { admin } = await api("/api/admin/me");
    state.admin = admin;
    enterConsole();
  } catch {
    state.token = "";
    localStorage.removeItem(ADMIN_TOKEN_KEY);
    showLogin();
  }
}

async function showLogin() {
  disconnectEventStream();
  $("loginView").classList.remove("hidden");
  $("adminApp").classList.add("hidden");
  $("adminLoginError").classList.add("hidden");
  try {
    const { admin_exists } = await api("/api/admin/status");
    const needsSetup = !admin_exists;
    $("adminLoginForm").classList.toggle("hidden", needsSetup);
    $("adminSetupForm").classList.toggle("hidden", !needsSetup);
    $("adminAuthNote").textContent = needsSetup
      ? "First-time setup: create the Admin account with your own email & password. Once created, setup locks automatically."
      : "Sign in with your registered admin email & password.";
  } catch {
    $("adminLoginForm").classList.remove("hidden");
    $("adminSetupForm").classList.add("hidden");
  }
}

async function enterConsole() {
  $("loginView").classList.add("hidden");
  $("adminApp").classList.remove("hidden");
  $("exportCsvLink").href = `/api/admin/export/activity.csv?token=${encodeURIComponent(state.token)}`;
  connectEventStream();
  await syncHeaderState();
  await renderCurrentView();

  if (state.tickTimer) clearInterval(state.tickTimer);
  state.tickTimer = setInterval(() => {
    state.liveSessions.forEach((s) => {
      s.duration_seconds = (s.duration_seconds || 0) + 1;
      const el = document.querySelector(`[data-session-timer="${s.visit_id}"]`);
      if (el) el.textContent = formatDuration(s.duration_seconds);
      const popEl = document.querySelector(`[data-live-visit="${s.visit_id}"]`);
      if (popEl) popEl.textContent = formatDuration(s.duration_seconds);
    });
  }, 1000);

  if (state.pollTimer) clearInterval(state.pollTimer);
  state.pollTimer = setInterval(syncHeaderState, 12000);
}

// ---------------------------------------------------------------------------
// Views
// ---------------------------------------------------------------------------

function setView(view) {
  state.view = view;
  document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === view);
  });
  const titles = {
    overview: "Overview",
    live: "Live Explorers Monitor",
    users: "Users & Time Spent",
    notifications: "Caller Alerts & Notification Feed",
    reviews: "Community Reviews",
  };
  $("viewTitle").textContent = titles[view] || "Admin Console";
  renderCurrentView();
}

async function renderCurrentView() {
  const wrap = $("adminContent");
  try {
    if (state.view === "overview") await renderOverview(wrap);
    else if (state.view === "live") {
      await syncHeaderState();
      renderLiveViewOnly();
    } else if (state.view === "users") await renderUsers(wrap);
    else if (state.view === "notifications") await renderNotifications(wrap);
    else if (state.view === "reviews") await renderReviews(wrap);
  } catch (err) {
    wrap.innerHTML = `<div class="error-msg">${escapeHtml(err.message)}</div>`;
  }
}

async function renderOverview(wrap) {
  const [ov, notifs] = await Promise.all([
    api("/api/admin/overview"),
    api("/api/admin/notifications?limit=6"),
  ]);
  const k = ov.kpis;
  state.unreadCount = k.unread_notifications;
  updateBadges();

  const maxToolSec = Math.max(1, ...ov.top_tools.map((t) => t.total_seconds || 0));
  const maxCatSec = Math.max(1, ...ov.category_stats.map((c) => c.total_seconds || 0));

  wrap.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Active Explorers Now</div>
        <div class="kpi-value" style="color:var(--emerald-dark);">${k.active_now}</div>
        <div class="kpi-sub">Real-time open tool sessions</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total Users</div>
        <div class="kpi-value">${k.total_users}</div>
        <div class="kpi-sub">${k.live_registered_users} newly signed up</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total Time Spent</div>
        <div class="kpi-value">${formatDuration(k.total_time_seconds)}</div>
        <div class="kpi-sub">Across ${k.total_visits} tool visits</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Reviews &amp; Avg Rating</div>
        <div class="kpi-value">★ ${k.avg_rating ? k.avg_rating.toFixed(1) : "—"}</div>
        <div class="kpi-sub">${k.total_reviews} reviews across ${k.total_tools} tools</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Unread Alerts</div>
        <div class="kpi-value" style="color:${k.unread_notifications ? "var(--rose)" : "var(--text)"};">${k.unread_notifications}</div>
        <div class="kpi-sub">Incoming caller events</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="panel">
        <div class="panel-head">
          <h3>Top AI Tools by Time Spent</h3>
          <span class="tag">${k.total_tools} Tools Active</span>
        </div>
        <div class="bar-list">
          ${ov.top_tools
            .map((t) => {
              const pct = Math.max(4, Math.round(((t.total_seconds || 0) / maxToolSec) * 100));
              return `
                <div class="bar-row">
                  <div class="bar-meta">
                    <span><strong>${escapeHtml(t.name)}</strong> <span style="color:#64748b;">(${plural(t.visits, "visit")} · ${plural(t.unique_users, "user")})</span></span>
                    <strong style="font-family:var(--mono);font-size:0.8rem;">${formatDuration(t.total_seconds)}</strong>
                  </div>
                  <div class="bar-track"><div class="bar-fill" style="width:${pct}%;"></div></div>
                </div>`;
            })
            .join("")}
        </div>
      </div>

      <div class="panel">
        <div class="panel-head">
          <h3>Time by Category</h3>
        </div>
        <div class="bar-list">
          ${ov.category_stats
            .map((c) => {
              const pct = Math.max(4, Math.round(((c.total_seconds || 0) / maxCatSec) * 100));
              return `
                <div class="bar-row">
                  <div class="bar-meta">
                    <span><strong>${escapeHtml(c.category)}</strong> <span style="color:#64748b;">(${plural(c.tool_count, "tool")})</span></span>
                    <strong style="font-family:var(--mono);font-size:0.8rem;">${formatDuration(c.total_seconds)}</strong>
                  </div>
                  <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:linear-gradient(90deg,#0ea5e9,#4f46e5);"></div></div>
                </div>`;
            })
            .join("")}
        </div>
      </div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h3>Latest Caller Notifications</h3>
        <button class="btn btn-secondary btn-sm" id="ovViewAlertsBtn" type="button">View All Alerts →</button>
      </div>
      <div class="notif-list">
        ${
          notifs.notifications.length
            ? notifs.notifications
                .map(
                  (n) => `
              <div class="notif-item ${n.is_read ? "" : "unread"} ${escapeHtml(n.severity)}">
                <div>
                  <h4>${escapeHtml(n.title)}</h4>
                  <p>${escapeHtml(n.message)}</p>
                  <div class="notif-meta"><span>${formatTimeAgo(n.created_at)}</span><span>${escapeHtml(n.event_type)}</span></div>
                </div>
                ${n.user_id ? `<button class="btn btn-secondary btn-sm" type="button" data-inspect-user="${n.user_id}">Inspect User</button>` : ""}
              </div>`
                )
                .join("")
            : `<div class="empty-state">No alerts yet. Open the Explorer Portal in another tab and explore a tool to see live caller alerts!</div>`
        }
      </div>
    </div>
  `;

  $("ovViewAlertsBtn").onclick = () => setView("notifications");
  wrap.querySelectorAll("[data-inspect-user]").forEach((btn) => {
    btn.addEventListener("click", () => openUserDrawer(Number(btn.dataset.inspectUser)));
  });
}

function renderLiveViewOnly() {
  const wrap = $("adminContent");
  if (!state.liveSessions.length) {
    wrap.innerHTML = `
      <div class="panel">
        <div class="empty-state">
          <h3 style="margin:0 0 8px;">No explorers actively viewing a tool right now</h3>
          <p style="margin:0;">As soon as a user opens an AI tool on <a href="/" target="_blank" style="color:var(--primary);font-weight:700;">the Explorer Portal</a>, the Incoming Caller rings here and their live timer appears in real time.</p>
        </div>
      </div>`;
    return;
  }

  wrap.innerHTML = `
    <div class="panel">
      <div class="panel-head">
        <h3>Currently Exploring (${state.liveSessions.length})</h3>
        <span class="tag active"><span class="live-dot"></span> Live Ticking</span>
      </div>
      <div class="live-grid">
        ${state.liveSessions
          .map(
            (s) => `
          <div class="live-card">
            <div class="live-card-head">
              <div>
                <div style="font-weight:800;font-size:0.98rem;">${escapeHtml(s.user_name)}</div>
                <div style="font-size:0.78rem;color:#475569;">${escapeHtml(s.user_email)}</div>
              </div>
              <span class="live-timer" data-session-timer="${s.visit_id}">${formatDuration(s.duration_seconds)}</span>
            </div>
            <div style="font-size:0.86rem;">
              <strong>Exploring:</strong> ${escapeHtml(s.tool_name)}
              ${s.category ? `<span style="color:#64748b;"> · ${escapeHtml(s.category)}</span>` : ""}
            </div>
            <div style="font-size:0.78rem;color:#64748b;">
              ${escapeHtml(s.role_title || "AI Explorer")} · ${escapeHtml(s.device_info || "Browser")}
            </div>
            <button class="btn btn-emerald btn-sm" type="button" data-inspect-user="${s.user_id}">Inspect Full User Activity</button>
          </div>`
          )
          .join("")}
      </div>
    </div>
  `;
  wrap.querySelectorAll("[data-inspect-user]").forEach((btn) => {
    btn.addEventListener("click", () => openUserDrawer(Number(btn.dataset.inspectUser)));
  });
}

async function renderUsers(wrap) {
  const data = await api(`/api/admin/users?search=${encodeURIComponent(state.userSearch)}`);
  wrap.innerHTML = `
    <div class="panel">
      <div class="panel-head">
        <h3>All Explorer Users (${data.users.length})</h3>
        <input id="userSearchInput" class="search-input" type="search" value="${escapeHtml(state.userSearch)}" placeholder="Search name, email, role..." />
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>User Details</th>
              <th>Status</th>
              <th>Tools Explored</th>
              <th>Total Time Spent</th>
              <th>Reviews</th>
              <th>Last Tool</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            ${
              data.users.length
                ? data.users
                    .map(
                      (u) => `
                <tr class="clickable" data-inspect-user="${u.id}">
                  <td>
                    <div style="font-weight:700;">${escapeHtml(u.name)}</div>
                    <div style="font-size:0.77rem;color:#64748b;">${escapeHtml(u.email)} · ${escapeHtml(u.role_title)}</div>
                  </td>
                  <td>
                    ${u.active_visits > 0 ? `<span class="tag active"><span class="live-dot"></span> Live Now</span>` : `<span class="tag">Idle</span>`}
                  </td>
                  <td><strong>${u.tools_explored}</strong> <span style="color:#64748b;">(${u.total_visits} visits)</span></td>
                  <td><span class="tag time">${formatDuration(u.total_time_seconds)}</span></td>
                  <td>${u.reviews_count}</td>
                  <td>${escapeHtml(u.last_tool_name || "—")}</td>
                  <td><button class="btn btn-secondary btn-sm" type="button" data-inspect-user="${u.id}">Details →</button></td>
                </tr>`
                    )
                    .join("")
                : `<tr><td colspan="7" style="text-align:center;color:#64748b;padding:28px;">No matching users found.</td></tr>`
            }
          </tbody>
        </table>
      </div>
    </div>
  `;

  let debounce = null;
  $("userSearchInput").addEventListener("input", (e) => {
    clearTimeout(debounce);
    debounce = setTimeout(() => {
      state.userSearch = e.target.value;
      renderUsers(wrap);
    }, 220);
  });

  wrap.querySelectorAll("[data-inspect-user]").forEach((el) => {
    el.addEventListener("click", (e) => {
      e.stopPropagation();
      openUserDrawer(Number(el.dataset.inspectUser));
    });
  });
}

async function renderNotifications(wrap) {
  const data = await api(`/api/admin/notifications?event_type=${encodeURIComponent(state.notifFilter)}&limit=80`);
  state.unreadCount = data.unread_count;
  updateBadges();

  const filters = [
    ["all", "All Alerts"],
    ["tool_opened", "Live Tool Calls"],
    ["user_joined", "User Joins"],
    ["tool_closed", "Sessions Ended"],
    ["review_submitted", "Reviews"],
    ["prompt_copied", "Prompt Copies"],
  ];

  wrap.innerHTML = `
    <div class="panel">
      <div class="panel-head">
        <div class="notif-filters">
          ${filters
            .map(
              ([val, label]) =>
                `<button class="chip ${state.notifFilter === val ? "active" : ""}" data-nf="${val}" type="button">${label}</button>`
            )
            .join("")}
        </div>
        <button id="markAllReadBtn" class="btn btn-secondary btn-sm" type="button">Mark All Read (${data.unread_count})</button>
      </div>
      <div class="notif-list">
        ${
          data.notifications.length
            ? data.notifications
                .map(
                  (n) => `
              <div class="notif-item ${n.is_read ? "" : "unread"} ${escapeHtml(n.severity)}">
                <div style="min-width:0;">
                  <h4>${!n.is_read ? `<span class="tag caller" style="margin-right:6px;">NEW</span>` : ""}${escapeHtml(n.title)}</h4>
                  <p>${escapeHtml(n.message)}</p>
                  <div class="notif-meta">
                    <span>${new Date(n.created_at).toLocaleString()}</span>
                    ${n.meta?.duration_seconds ? `<span><strong>Duration:</strong> ${formatDuration(n.meta.duration_seconds)}</span>` : ""}
                    ${n.meta?.device ? `<span>${escapeHtml(n.meta.device)}</span>` : ""}
                  </div>
                </div>
                <div style="display:flex;gap:6px;flex-shrink:0;">
                  ${n.user_id ? `<button class="btn btn-primary btn-sm" type="button" data-inspect-user="${n.user_id}">Inspect User</button>` : ""}
                  ${!n.is_read ? `<button class="btn btn-secondary btn-sm" type="button" data-read-id="${n.id}">Read</button>` : ""}
                </div>
              </div>`
                )
                .join("")
            : `<div class="empty-state">No notifications match this filter.</div>`
        }
      </div>
    </div>
  `;

  wrap.querySelectorAll("[data-nf]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.notifFilter = btn.dataset.nf;
      renderNotifications(wrap);
    });
  });

  $("markAllReadBtn").onclick = async () => {
    await api("/api/admin/notifications/read-all", { method: "POST" });
    renderNotifications(wrap);
  };

  wrap.querySelectorAll("[data-read-id]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/admin/notifications/${btn.dataset.readId}/read`, { method: "POST" });
      renderNotifications(wrap);
    });
  });

  wrap.querySelectorAll("[data-inspect-user]").forEach((btn) => {
    btn.addEventListener("click", () => openUserDrawer(Number(btn.dataset.inspectUser)));
  });
}

async function renderReviews(wrap) {
  const data = await api("/api/admin/reviews");
  wrap.innerHTML = `
    <div class="panel">
      <div class="panel-head">
        <h3>Community Reviews (${data.reviews.length})</h3>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Tool</th>
              <th>Reviewer</th>
              <th>Rating</th>
              <th>Headline &amp; Comment</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            ${
              data.reviews.length
                ? data.reviews
                    .map(
                      (r) => `
                  <tr>
                    <td><strong>${escapeHtml(r.tool_name)}</strong><div style="font-size:0.75rem;color:#64748b;">${escapeHtml(r.category)}</div></td>
                    <td>
                      <button type="button" class="btn btn-secondary btn-sm" data-inspect-user="${r.user_id}" style="height:auto;padding:4px 8px;text-align:left;">
                        ${escapeHtml(r.user_name)}
                      </button>
                      <div style="font-size:0.73rem;color:#64748b;margin-top:2px;">${escapeHtml(r.user_email)}</div>
                    </td>
                    <td style="color:#f59e0b;font-weight:800;white-space:nowrap;">${"★".repeat(r.rating)} <span style="color:#64748b;font-weight:500;">(${r.rating}/5)</span></td>
                    <td style="max-width:380px;">
                      <div style="font-weight:700;">${escapeHtml(r.title)}</div>
                      <div style="font-size:0.81rem;color:#475569;">${escapeHtml(r.comment)}</div>
                    </td>
                    <td>
                      <button class="btn btn-danger btn-sm" type="button" data-del-review="${r.id}">Delete</button>
                    </td>
                  </tr>`
                    )
                    .join("")
                : `<tr><td colspan="5" style="text-align:center;color:#64748b;padding:28px;">No reviews submitted yet.</td></tr>`
            }
          </tbody>
        </table>
      </div>
    </div>
  `;

  wrap.querySelectorAll("[data-inspect-user]").forEach((btn) => {
    btn.addEventListener("click", () => openUserDrawer(Number(btn.dataset.inspectUser)));
  });

  wrap.querySelectorAll("[data-del-review]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!confirm("Delete this review?")) return;
      await api(`/api/admin/reviews/${btn.dataset.delReview}`, { method: "DELETE" });
      renderReviews(wrap);
    });
  });
}

// ---------------------------------------------------------------------------
// User Detail Inspector Drawer
// ---------------------------------------------------------------------------

async function openUserDrawer(userId) {
  $("userDrawer").classList.remove("hidden");
  $("drawerUserName").textContent = "Loading user profile...";
  $("drawerUserMeta").textContent = "";
  $("drawerBody").innerHTML = `<p style="color:#64748b;">Fetching exploration timeline...</p>`;

  try {
    const data = await api(`/api/admin/users/${userId}`);
    const u = data.user;
    const s = data.summary;
    $("drawerUserName").textContent = u.name;
    $("drawerUserMeta").textContent = `${u.email} · ${u.role_title}${u.organization ? ` @ ${u.organization}` : ""} · Last seen ${formatTimeAgo(u.last_seen_at)}`;

    const maxSec = Math.max(1, ...data.per_tool.map((t) => t.total_seconds || 0));

    $("drawerBody").innerHTML = `
      <div class="kpi-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));margin-bottom:18px;">
        <div class="kpi-card" style="padding:14px;">
          <div class="kpi-label">Tools Explored</div>
          <div class="kpi-value" style="font-size:1.35rem;">${s.tools_explored}</div>
        </div>
        <div class="kpi-card" style="padding:14px;">
          <div class="kpi-label">Total Time Spent</div>
          <div class="kpi-value" style="font-size:1.35rem;">${formatDuration(s.total_time_seconds)}</div>
        </div>
        <div class="kpi-card" style="padding:14px;">
          <div class="kpi-label">Reviews Written</div>
          <div class="kpi-value" style="font-size:1.35rem;">${s.reviews_count}</div>
        </div>
      </div>

      <h4 style="margin:0 0 12px;font-size:0.95rem;">Time Spent per AI Tool</h4>
      ${
        data.per_tool.length
          ? `<div class="bar-list" style="margin-bottom:22px;">
              ${data.per_tool
                .map((t) => {
                  const pct = Math.max(5, Math.round(((t.total_seconds || 0) / maxSec) * 100));
                  return `
                    <div class="bar-row">
                      <div class="bar-meta">
                        <span><strong>${escapeHtml(t.name)}</strong> ${t.is_currently_active ? `<span class="tag active">LIVE</span>` : ""} <span style="color:#64748b;">(${t.visits} visits)</span></span>
                        <strong style="font-family:var(--mono);font-size:0.8rem;">${formatDuration(t.total_seconds)}</strong>
                      </div>
                      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;"></div></div>
                    </div>`;
                })
                .join("")}
            </div>`
          : `<p style="color:#64748b;font-size:0.87rem;margin-bottom:20px;">No tool visits recorded yet.</p>`
      }

      <h4 style="margin:0 0 10px;font-size:0.95rem;">Session History (${data.visit_log.length})</h4>
      ${
        data.visit_log.length
          ? `<div class="table-wrap" style="margin-bottom:22px;">
              <table class="data-table">
                <thead><tr><th>Tool</th><th>Started</th><th>Duration</th><th>Device</th></tr></thead>
                <tbody>
                  ${data.visit_log
                    .map(
                      (v) => `
                    <tr>
                      <td><strong>${escapeHtml(v.tool_name)}</strong> ${v.is_active ? `<span class="tag active">Live</span>` : ""}</td>
                      <td style="font-size:0.78rem;color:#64748b;">${new Date(v.started_at).toLocaleString()}</td>
                      <td><span class="tag time">${formatDuration(v.duration_seconds)}</span></td>
                      <td style="font-size:0.78rem;color:#64748b;">${escapeHtml(v.device_info)}</td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
          : `<p style="color:#64748b;font-size:0.87rem;margin-bottom:20px;">No sessions yet.</p>`
      }

      <h4 style="margin:0 0 10px;font-size:0.95rem;">User's Reviews (${data.reviews.length})</h4>
      ${
        data.reviews.length
          ? data.reviews
              .map(
                (r) => `
            <div style="border:1px solid var(--border);border-radius:12px;padding:12px 14px;margin-bottom:10px;">
              <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
                <strong>${escapeHtml(r.tool_name)}</strong>
                <span style="color:#f59e0b;font-weight:700;">${"★".repeat(r.rating)}</span>
              </div>
              <div style="font-weight:600;font-size:0.88rem;">${escapeHtml(r.title)}</div>
              <div style="font-size:0.82rem;color:#475569;margin-top:3px;">${escapeHtml(r.comment)}</div>
            </div>`
              )
              .join("")
          : `<p style="color:#64748b;font-size:0.87rem;">No reviews posted yet.</p>`
      }
    `;
  } catch (err) {
    $("drawerBody").innerHTML = `<div class="error-msg">${escapeHtml(err.message)}</div>`;
  }
}

// ---------------------------------------------------------------------------
// Event Wiring
// ---------------------------------------------------------------------------

function bindEvents() {
  $("adminLoginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("adminLoginError").classList.add("hidden");
    try {
      const data = await api("/api/admin/login", {
        method: "POST",
        body: JSON.stringify({
          email: $("adminEmail").value.trim(),
          password: $("adminPassword").value,
        }),
      });
      state.token = data.token;
      state.admin = data.admin;
      localStorage.setItem(ADMIN_TOKEN_KEY, data.token);
      enterConsole();
    } catch (err) {
      $("adminLoginError").textContent = err.message;
      $("adminLoginError").classList.remove("hidden");
    }
  });

  $("adminSetupForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("adminLoginError").classList.add("hidden");
    try {
      const data = await api("/api/admin/setup", {
        method: "POST",
        body: JSON.stringify({
          name: $("setupName").value.trim(),
          email: $("setupEmail").value.trim(),
          password: $("setupPassword").value,
        }),
      });
      state.token = data.token;
      state.admin = data.admin;
      localStorage.setItem(ADMIN_TOKEN_KEY, data.token);
      enterConsole();
    } catch (err) {
      $("adminLoginError").textContent = err.message;
      $("adminLoginError").classList.remove("hidden");
    }
  });

  $("adminLogoutBtn").addEventListener("click", async () => {
    await api("/api/admin/logout", { method: "POST" }).catch(() => {});
    state.token = "";
    state.admin = null;
    localStorage.removeItem(ADMIN_TOKEN_KEY);
    if (state.tickTimer) clearInterval(state.tickTimer);
    if (state.pollTimer) clearInterval(state.pollTimer);
    showLogin();
  });

  document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => setView(btn.dataset.view));
  });

  $("soundToggleBtn").addEventListener("click", () => {
    state.soundEnabled = !state.soundEnabled;
    $("soundToggleBtn").textContent = state.soundEnabled ? "🔔 Sound: ON" : "🔕 Sound: OFF";
    if (state.soundEnabled) playCallerChime(false);
  });

  $("testCallerBtn").addEventListener("click", () => {
    showCallerPopup({
      event_type: "tool_opened",
      severity: "caller",
      title: "Sample Explorer is exploring Cursor",
      message: "Test caller alert preview.",
      user_id: null,
      meta: {
        user_name: "Sample Explorer",
        user_email: "explorer@demo.local",
        role_title: "Product Engineer",
        tool_name: "Cursor",
        device: "Desktop · Chrome",
        duration_seconds: 128,
      },
    });
  });

  $("refreshAllBtn").addEventListener("click", async () => {
    await syncHeaderState();
    await renderCurrentView();
  });

  $("closeDrawerBtn").addEventListener("click", () => $("userDrawer").classList.add("hidden"));
  $("userDrawer").addEventListener("click", (e) => {
    if (e.target === $("userDrawer")) $("userDrawer").classList.add("hidden");
  });
}

bindEvents();
initAuth();
