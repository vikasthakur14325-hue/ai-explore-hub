// AI Explore Hub — User Explorer Frontend & Active Time Tracker

const TOKEN_KEY = "ai_explore_user_token";

const state = {
  token: localStorage.getItem(TOKEN_KEY) || "",
  user: null,
  tools: [],
  categories: ["All"],
  selectedCategory: "All",
  pricing: "All",
  sort: "featured",
  search: "",
  activeTool: null,
  activeTab: "overview",
  reviewRating: 5,
  easeRating: 4,
  // Live session tracking
  visitId: null,
  sessionSeconds: 0,
  pendingDelta: 0,
  timerInterval: null,
  heartbeatInterval: null,
  pendingToolAfterAuth: null,
};

function $(id) {
  return document.getElementById(id);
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

function formatClock(seconds) {
  const s = Math.max(0, Math.floor(seconds || 0));
  const mins = Math.floor(s / 60);
  const secs = s % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

function initials(name) {
  const parts = String(name || "U").trim().split(/\s+/);
  return (parts[0]?.[0] || "U").toUpperCase() + (parts[1]?.[0] || "").toUpperCase();
}

function pricingClass(pricing) {
  if (pricing === "Open Source") return "tag-pricing-Open";
  return `tag-pricing-${pricing}`;
}

function toast(message, kind = "") {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = message;
  $("toastContainer").appendChild(el);
  setTimeout(() => el.remove(), 3400);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const res = await fetch(path, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || "Something went wrong.");
  }
  return data;
}

// ---------------------------------------------------------------------------
// Auth & Session Management
// ---------------------------------------------------------------------------

async function restoreSession() {
  if (!state.token) {
    renderAuthUI();
    return;
  }
  try {
    const { user } = await api("/api/auth/me");
    state.user = user;
  } catch {
    state.token = "";
    state.user = null;
    localStorage.removeItem(TOKEN_KEY);
  }
  renderAuthUI();
}

function renderAuthUI() {
  const signedIn = Boolean(state.user);
  $("signInBtn").classList.toggle("hidden", signedIn);
  $("userMenu").classList.toggle("hidden", !signedIn);
  $("myActivityBtn").classList.toggle("hidden", !signedIn);
  $("trackingStrip").classList.toggle("hidden", signedIn);
  $("signedInStrip").classList.toggle("hidden", !signedIn);
  $("heroJoinBtn").classList.toggle("hidden", signedIn);

  if (signedIn) {
    $("userAvatar").textContent = initials(state.user.name);
    $("userNameLabel").textContent = state.user.name.split(" ")[0];
    $("signedInStripText").innerHTML = `Welcome back, <strong>${escapeHtml(state.user.name)}</strong> — active tool exploration time is being tracked live.`;
  }
}

function openAuthModal(mode = "register") {
  $("authError").classList.add("hidden");
  switchAuthTab(mode);
  $("authModal").classList.remove("hidden");
}

function closeAuthModal() {
  $("authModal").classList.add("hidden");
}

function switchAuthTab(mode) {
  const isReg = mode === "register";
  $("authTabRegister").classList.toggle("active", isReg);
  $("authTabLogin").classList.toggle("active", !isReg);
  $("registerForm").classList.toggle("hidden", !isReg);
  $("loginForm").classList.toggle("hidden", isReg);
  $("authModalTitle").textContent = isReg ? "Join AI Explore Hub" : "Welcome Back";
  $("authError").classList.add("hidden");
}

async function handleAuthSuccess(data) {
  state.token = data.token;
  state.user = data.user;
  localStorage.setItem(TOKEN_KEY, data.token);
  renderAuthUI();
  closeAuthModal();
  toast(`Signed in as ${data.user.name}`, "success");
  await loadTools();

  if (state.activeTool && !state.visitId) {
    await startTracking(state.activeTool.slug);
    updateModalTimerPill();
  }
  if (state.pendingToolAfterAuth) {
    const slug = state.pendingToolAfterAuth;
    state.pendingToolAfterAuth = null;
    await openToolModal(slug);
  }
}

// ---------------------------------------------------------------------------
// Tools Catalog & Filtering
// ---------------------------------------------------------------------------

async function loadTools() {
  const params = new URLSearchParams({
    category: state.selectedCategory,
    pricing: state.pricing,
    search: state.search,
    sort: state.sort,
  });
  const data = await api(`/api/tools?${params.toString()}`);
  state.tools = data.tools;
  state.categories = data.categories;

  if (state.selectedCategory === "All" && state.pricing === "All" && !state.search) {
    $("metricTools").textContent = String(data.total_count);
    const totalReviews = data.tools.reduce((acc, t) => acc + (t.review_count || 0), 0);
    $("metricReviews").textContent = String(totalReviews);
  }

  renderCategories();
  renderToolsGrid();
}

function renderCategories() {
  const wrap = $("categoryChips");
  wrap.innerHTML = state.categories
    .map(
      (cat) => `
      <button type="button" class="chip ${cat === state.selectedCategory ? "active" : ""}" data-cat="${escapeHtml(cat)}">
        ${escapeHtml(cat)}
      </button>`
    )
    .join("");
  wrap.querySelectorAll(".chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.selectedCategory = btn.dataset.cat;
      loadTools();
    });
  });
}

function renderToolsGrid() {
  const grid = $("toolsGrid");
  $("resultsCount").innerHTML = `Showing <strong>${state.tools.length}</strong> AI tool${state.tools.length === 1 ? "" : "s"}${
    state.selectedCategory !== "All" ? ` in <strong>${escapeHtml(state.selectedCategory)}</strong>` : ""
  }`;

  if (!state.tools.length) {
    grid.innerHTML = `<div class="empty-state"><strong>No tools match your filters.</strong><p>Try clearing search or choosing another category.</p></div>`;
    return;
  }

  grid.innerHTML = state.tools
    .map((t) => {
      const timeTag =
        t.user_time_seconds > 0
          ? `<span class="tag tag-time">⏱ ${formatDuration(t.user_time_seconds)}</span>`
          : "";
      const ratingText = t.review_count > 0 ? t.avg_rating.toFixed(1) : "New";
      return `
        <article class="tool-card" data-slug="${escapeHtml(t.slug)}">
          <div class="tool-card-top">
            <div class="tool-identity">
              <div class="tool-monogram" style="background:${escapeHtml(t.secondary_color)};color:${escapeHtml(t.accent_color)};">
                ${escapeHtml(t.monogram)}
              </div>
              <div style="min-width:0;">
                <h3 class="tool-name">${escapeHtml(t.name)}</h3>
                <div class="tool-category">${escapeHtml(t.category)}</div>
              </div>
            </div>
            <button
              class="bookmark-btn ${t.is_bookmarked ? "saved" : ""}"
              type="button"
              data-bookmark="${escapeHtml(t.slug)}"
              title="${t.is_bookmarked ? "Remove bookmark" : "Save tool"}"
              aria-label="Bookmark ${escapeHtml(t.name)}"
            >
              <svg width="17" height="17" viewBox="0 0 24 24" fill="${t.is_bookmarked ? "currentColor" : "none"}" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path>
              </svg>
            </button>
          </div>
          <p class="tool-tagline">${escapeHtml(t.tagline)}</p>
          <div class="tool-tags">
            <span class="tag ${pricingClass(t.pricing)}">${escapeHtml(t.pricing)}</span>
            <span class="tag">${escapeHtml(t.difficulty)}</span>
            ${timeTag}
          </div>
          <div class="tool-card-footer">
            <div class="rating-inline">
              <span class="star-icon">★</span>
              <span>${ratingText}</span>
              <span class="count">(${t.review_count})</span>
            </div>
            <span class="explore-link">Guide &amp; Review →</span>
          </div>
        </article>`;
    })
    .join("");

  grid.querySelectorAll(".tool-card").forEach((card) => {
    card.addEventListener("click", (e) => {
      if (e.target.closest("[data-bookmark]")) return;
      openToolModal(card.dataset.slug);
    });
  });

  grid.querySelectorAll("[data-bookmark]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      toggleBookmark(btn.dataset.bookmark);
    });
  });
}

async function toggleBookmark(slug) {
  if (!state.user) {
    toast("Please sign in to bookmark tools.", "");
    openAuthModal("register");
    return;
  }
  try {
    const res = await api(`/api/tools/${encodeURIComponent(slug)}/bookmark`, { method: "POST" });
    toast(res.bookmarked ? "Saved to your toolkit." : "Removed from bookmarks.", "success");
    await loadTools();
    if (state.activeTool && state.activeTool.slug === slug) {
      state.activeTool.is_bookmarked = res.bookmarked;
      $("modalBookmarkBtn").textContent = res.bookmarked ? "Saved ★" : "Save";
    }
  } catch (err) {
    toast(err.message, "error");
  }
}

// ---------------------------------------------------------------------------
// Live Time Tracking (Heartbeat + Pagehide Flush)
// ---------------------------------------------------------------------------

async function startTracking(slug) {
  if (!state.user) return;
  await stopTracking();
  try {
    const data = await api("/api/tracking/start", {
      method: "POST",
      body: JSON.stringify({ tool_slug: slug, source: "explorer" }),
    });
    state.visitId = data.visit_id;
    state.sessionSeconds = 0;
    state.pendingDelta = 0;

    state.timerInterval = setInterval(() => {
      if (document.visibilityState === "visible" && state.activeTool) {
        state.sessionSeconds += 1;
        state.pendingDelta += 1;
        updateModalTimerPill();
      }
    }, 1000);

    state.heartbeatInterval = setInterval(() => {
      sendHeartbeat();
    }, 5000);
  } catch (err) {
    console.warn("Tracking start failed:", err.message);
  }
}

async function sendHeartbeat() {
  if (!state.visitId || !state.user) return;
  const delta = state.pendingDelta;
  const isVisible = document.visibilityState === "visible";
  state.pendingDelta = 0;
  try {
    await api("/api/tracking/heartbeat", {
      method: "POST",
      body: JSON.stringify({
        visit_id: state.visitId,
        delta_seconds: delta,
        is_visible: isVisible,
      }),
    });
  } catch {
    state.pendingDelta += delta;
  }
}

async function stopTracking(useBeacon = false) {
  if (state.timerInterval) {
    clearInterval(state.timerInterval);
    state.timerInterval = null;
  }
  if (state.heartbeatInterval) {
    clearInterval(state.heartbeatInterval);
    state.heartbeatInterval = null;
  }
  const visitId = state.visitId;
  const delta = state.pendingDelta;
  state.visitId = null;
  state.pendingDelta = 0;

  if (!visitId || !state.token) return;

  const payload = JSON.stringify({
    visit_id: visitId,
    delta_seconds: delta,
    token: state.token,
  });

  if (useBeacon && navigator.sendBeacon) {
    const blob = new Blob([payload], { type: "text/plain" });
    navigator.sendBeacon("/api/tracking/end", blob);
    return;
  }

  try {
    await fetch("/api/tracking/end", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${state.token}`,
      },
      body: payload,
    });
  } catch {
    // Best-effort close
  }
}

function updateModalTimerPill() {
  const pill = $("modalTimerPill");
  const text = $("modalTimerText");
  if (!state.user) {
    pill.classList.add("guest");
    pill.innerHTML = `<span>Sign in to track time</span>`;
    return;
  }
  pill.classList.remove("guest");
  pill.innerHTML = `<span class="pulse-dot"></span><span id="modalTimerText">Tracking ${formatClock(state.sessionSeconds)}</span>`;
}

// ---------------------------------------------------------------------------
// Tool Detail Modal & Tabs
// ---------------------------------------------------------------------------

async function openToolModal(slug, defaultTab = "overview") {
  try {
    const { tool } = await api(`/api/tools/${encodeURIComponent(slug)}`);
    state.activeTool = tool;
    state.activeTab = defaultTab;

    $("modalMonogram").textContent = tool.monogram;
    $("modalMonogram").style.background = tool.secondary_color;
    $("modalMonogram").style.color = tool.accent_color;
    $("modalToolName").textContent = tool.name;
    $("modalToolMeta").innerHTML = `
      <span class="tag ${pricingClass(tool.pricing)}">${escapeHtml(tool.pricing)}</span>
      <span>${escapeHtml(tool.category)}</span>
      <span>•</span>
      <span>${escapeHtml(tool.difficulty)}</span>
      <span>•</span>
      <span>★ ${tool.review_count ? tool.avg_rating.toFixed(1) : "New"} (${tool.review_count})</span>
    `;
    $("modalWebsiteLink").href = tool.website_url;
    $("modalBookmarkBtn").textContent = tool.is_bookmarked ? "Saved ★" : "Save";
    $("tabReviewCount").textContent = `(${tool.review_count})`;

    // Pre-fill existing user review if present
    const mine = tool.reviews.find((r) => r.is_mine);
    state.reviewRating = mine ? mine.rating : 5;
    state.easeRating = mine ? mine.ease_rating : 4;

    $("toolModal").classList.remove("hidden");
    updateModalTimerPill();
    switchModalTab(defaultTab);
    await startTracking(slug);
  } catch (err) {
    toast(err.message, "error");
  }
}

async function closeToolModal() {
  $("toolModal").classList.add("hidden");
  await stopTracking(false);
  state.activeTool = null;
  await loadTools();
}

function switchModalTab(tab) {
  state.activeTab = tab;
  document.querySelectorAll(".modal-tabs .tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tab);
  });
  renderModalBody();
}

function renderModalBody() {
  const t = state.activeTool;
  if (!t) return;
  const body = $("modalBody");

  if (state.activeTab === "overview") {
    body.innerHTML = `
      <div class="info-grid">
        <div class="info-stat">
          <label>Community Rating</label>
          <strong>★ ${t.review_count ? t.avg_rating.toFixed(1) : "—"} <span style="font-size:0.8rem;color:#64748b;font-weight:500;">(${t.review_count} reviews)</span></strong>
        </div>
        <div class="info-stat">
          <label>Total Time Explored</label>
          <strong>${formatDuration(t.total_time_seconds + state.sessionSeconds)}</strong>
        </div>
        <div class="info-stat">
          <label>Your Time on Tool</label>
          <strong>${state.user ? formatDuration(t.user_time_seconds + state.sessionSeconds) : "Sign in"}</strong>
        </div>
      </div>

      <h3 class="section-heading">What ${escapeHtml(t.name)} does best</h3>
      <p style="margin:0 0 18px;color:var(--text-secondary);line-height:1.65;">${escapeHtml(t.description)}</p>

      <h3 class="section-heading">Ideal Use Cases</h3>
      <div class="bullet-pills">
        ${t.best_for.map((u) => `<span class="bullet-pill">${escapeHtml(u)}</span>`).join("")}
      </div>

      <div style="display:flex;flex-wrap:wrap;gap:10px;padding-top:10px;border-top:1px solid var(--border);">
        <button class="btn btn-teal" type="button" id="jumpPlaybookBtn">Read "How to Utilize Properly" Guide →</button>
        <button class="btn btn-secondary" type="button" id="jumpPromptsBtn">Copy Ready-to-Use Prompts</button>
        <button class="btn btn-secondary" type="button" id="jumpReviewsBtn">Write a Review</button>
      </div>
    `;
    $("jumpPlaybookBtn").onclick = () => switchModalTab("playbook");
    $("jumpPromptsBtn").onclick = () => switchModalTab("prompts");
    $("jumpReviewsBtn").onclick = () => switchModalTab("reviews");
    return;
  }

  if (state.activeTab === "playbook") {
    body.innerHTML = `
      <div class="formula-card">
        <div class="formula-label">Recommended Prompt / Workflow Formula</div>
        <div class="formula-text">${escapeHtml(t.prompt_formula)}</div>
      </div>

      <h3 class="section-heading">How to Utilize ${escapeHtml(t.name)} Properly (Step-by-Step)</h3>
      <div class="steps-list">
        ${t.utilization_steps
          .map(
            (step, idx) => `
          <div class="step-item">
            <span class="step-num">${idx + 1}</span>
            <div style="font-size:0.9rem;color:var(--text);line-height:1.55;">${escapeHtml(step)}</div>
          </div>`
          )
          .join("")}
      </div>

      <div class="two-col">
        <div class="callout-box tips">
          <h3 class="section-heading" style="color:#0f766e;">✓ Pro Tips for Best Results</h3>
          <ul>
            ${t.pro_tips.map((tip) => `<li>${escapeHtml(tip)}</li>`).join("")}
          </ul>
        </div>
        <div class="callout-box avoid">
          <h3 class="section-heading" style="color:#be123c;">✕ Common Mistakes to Avoid</h3>
          <ul>
            ${t.mistakes_to_avoid.map((m) => `<li>${escapeHtml(m)}</li>`).join("")}
          </ul>
        </div>
      </div>
    `;
    return;
  }

  if (state.activeTab === "prompts") {
    body.innerHTML = `
      <p style="margin:0 0 16px;color:var(--text-secondary);font-size:0.9rem;">
        Copy these tested templates and swap in your own context to get stronger output on the first try.
      </p>
      ${t.sample_prompts
        .map(
          (p, i) => `
        <div class="prompt-card">
          <div class="prompt-card-head">
            <strong>${escapeHtml(p.label)}</strong>
            <button class="btn btn-secondary btn-sm" type="button" data-copy-idx="${i}">Copy Prompt</button>
          </div>
          <pre>${escapeHtml(p.prompt)}</pre>
        </div>`
        )
        .join("")}
    `;
    body.querySelectorAll("[data-copy-idx]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const idx = Number(btn.dataset.copyIdx);
        const item = t.sample_prompts[idx];
        try {
          await navigator.clipboard.writeText(item.prompt);
          toast(`Copied "${item.label}" template!`, "success");
          btn.textContent = "Copied ✓";
          setTimeout(() => (btn.textContent = "Copy Prompt"), 1800);
          if (state.user) {
            api(`/api/tools/${encodeURIComponent(t.slug)}/copy-prompt`, {
              method: "POST",
              body: JSON.stringify({ prompt_label: item.label }),
            }).catch(() => {});
          }
        } catch {
          toast("Clipboard blocked — please select and copy manually.", "error");
        }
      });
    });
    return;
  }

  if (state.activeTab === "reviews") {
    const mine = t.reviews.find((r) => r.is_mine);
    const starsHtml = [1, 2, 3, 4, 5]
      .map(
        (n) => `<button type="button" class="${n <= state.reviewRating ? "active" : ""}" data-star="${n}" aria-label="${n} stars">★</button>`
      )
      .join("");

    const formSection = state.user
      ? `
      <form id="reviewForm" class="review-form">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">
          <strong style="font-size:0.95rem;">${mine ? "Update Your Review" : `Review ${escapeHtml(t.name)}`}</strong>
          <div style="display:flex;align-items:center;gap:10px;">
            <span style="font-size:0.8rem;font-weight:600;color:var(--text-muted);">Rating:</span>
            <div class="star-picker" id="starPicker">${starsHtml}</div>
          </div>
        </div>
        <div class="form-grid">
          <div class="field" style="margin-bottom:0;">
            <label for="revTitle">Headline</label>
            <input id="revTitle" required minlength="3" maxlength="120" value="${escapeHtml(mine?.title || "")}" placeholder="Short summary of your experience" />
          </div>
          <div class="field" style="margin-bottom:0;">
            <label for="revEase">Ease of Learning</label>
            <select id="revEase">
              ${[5, 4, 3, 2, 1]
                .map(
                  (v) => `<option value="${v}" ${state.easeRating === v ? "selected" : ""}>${v} / 5 — ${
                    v === 5 ? "Effortless" : v === 4 ? "Easy" : v === 3 ? "Moderate" : v === 2 ? "Learning curve" : "Steep"
                  }</option>`
                )
                .join("")}
            </select>
          </div>
        </div>
        <div class="field" style="margin-top:12px;">
          <label for="revComment">Your Review</label>
          <textarea id="revComment" rows="3" required minlength="5" placeholder="What worked well? Where did it shine or fall short?">${escapeHtml(mine?.comment || "")}</textarea>
        </div>
        <div class="field">
          <label for="revTip">Your Utilization Tip (optional)</label>
          <input id="revTip" maxlength="400" value="${escapeHtml(mine?.tip_from_user || "")}" placeholder="Share one trick that gets better results..." />
        </div>
        <button class="btn btn-primary" type="submit">${mine ? "Update Review" : "Publish Review"}</button>
      </form>`
      : `
      <div class="review-form" style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
        <div>
          <strong>Want to share your review &amp; tip on ${escapeHtml(t.name)}?</strong>
          <div style="font-size:0.84rem;color:var(--text-muted);">Create a quick profile to rate tools and save your exploration history.</div>
        </div>
        <button id="reviewSignInBtn" class="btn btn-primary" type="button">Sign In to Review</button>
      </div>`;

    const reviewsHtml = t.reviews.length
      ? t.reviews
          .map(
            (r) => `
          <div class="review-item">
            <div class="review-head">
              <div>
                <span class="review-author">${escapeHtml(r.user_name)}</span>
                <span class="review-role"> · ${escapeHtml(r.user_role)}${r.user_org ? `, ${escapeHtml(r.user_org)}` : ""}</span>
              </div>
              <div style="color:#f59e0b;font-weight:700;font-size:0.9rem;">
                ${"★".repeat(r.rating)}${"<span style='color:#cbd5e1;'>★</span>".repeat(5 - r.rating)}
              </div>
            </div>
            <div class="review-title">${escapeHtml(r.title)}</div>
            <p class="review-comment">${escapeHtml(r.comment)}</p>
            ${r.tip_from_user ? `<div class="review-tip">💡 Tip: ${escapeHtml(r.tip_from_user)}</div>` : ""}
          </div>`
          )
          .join("")
      : `<p style="color:var(--text-muted);font-size:0.9rem;">No reviews yet — be the first to review ${escapeHtml(t.name)}!</p>`;

    body.innerHTML = `${formSection}<h3 class="section-heading">Community Reviews (${t.reviews.length})</h3><div class="review-list">${reviewsHtml}</div>`;

    if (!state.user) {
      $("reviewSignInBtn")?.addEventListener("click", () => openAuthModal("register"));
      return;
    }

    $("starPicker").querySelectorAll("button").forEach((b) => {
      b.addEventListener("click", () => {
        state.reviewRating = Number(b.dataset.star);
        $("starPicker").querySelectorAll("button").forEach((btn) => {
          btn.classList.toggle("active", Number(btn.dataset.star) <= state.reviewRating);
        });
      });
    });

    $("reviewForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api(`/api/tools/${encodeURIComponent(t.slug)}/reviews`, {
          method: "POST",
          body: JSON.stringify({
            rating: state.reviewRating,
            ease_rating: Number($("revEase").value),
            title: $("revTitle").value.trim(),
            comment: $("revComment").value.trim(),
            tip_from_user: $("revTip").value.trim(),
          }),
        });
        toast("Review published — thank you!", "success");
        const refreshed = await api(`/api/tools/${encodeURIComponent(t.slug)}`);
        state.activeTool = refreshed.tool;
        $("tabReviewCount").textContent = `(${refreshed.tool.review_count})`;
        renderModalBody();
      } catch (err) {
        toast(err.message, "error");
      }
    });
  }
}

// ---------------------------------------------------------------------------
// My Activity Modal
// ---------------------------------------------------------------------------

async function openActivityModal() {
  if (!state.user) {
    openAuthModal("register");
    return;
  }
  $("activityModal").classList.remove("hidden");
  $("activityBody").innerHTML = `<p style="color:var(--text-muted);">Loading your exploration history...</p>`;
  try {
    const data = await api("/api/my/activity");
    const s = data.summary;
    const rows = data.explored_tools.length
      ? `<table class="activity-table">
          <thead><tr><th>AI Tool</th><th>Category</th><th>Visits</th><th>Time Spent</th></tr></thead>
          <tbody>
            ${data.explored_tools
              .map(
                (r) => `
              <tr>
                <td><strong>${escapeHtml(r.name)}</strong></td>
                <td>${escapeHtml(r.category)}</td>
                <td>${r.visits}</td>
                <td><span class="tag tag-time">${formatDuration(r.total_seconds)}</span></td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>`
      : `<p style="color:var(--text-muted);">You haven't explored any tools yet. Open a tool card to get started!</p>`;

    $("activityBody").innerHTML = `
      <div class="info-grid" style="grid-template-columns:repeat(4,minmax(0,1fr));">
        <div class="info-stat"><label>Tools Explored</label><strong>${s.tools_explored}</strong></div>
        <div class="info-stat"><label>Total Time</label><strong>${formatDuration(s.total_time_seconds)}</strong></div>
        <div class="info-stat"><label>Reviews</label><strong>${s.reviews_written}</strong></div>
        <div class="info-stat"><label>Saved</label><strong>${s.bookmarks_count}</strong></div>
      </div>
      <h3 class="section-heading">Time Spent per Tool</h3>
      ${rows}
    `;
  } catch (err) {
    $("activityBody").innerHTML = `<div class="error-msg">${escapeHtml(err.message)}</div>`;
  }
}

// ---------------------------------------------------------------------------
// Event Wiring
// ---------------------------------------------------------------------------

function bindEvents() {
  let searchTimer = null;
  $("searchInput").addEventListener("input", (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.search = e.target.value;
      loadTools();
    }, 180);
  });

  $("pricingFilter").addEventListener("change", (e) => {
    state.pricing = e.target.value;
    loadTools();
  });

  $("sortSelect").addEventListener("change", (e) => {
    state.sort = e.target.value;
    loadTools();
  });

  $("browseNowBtn").addEventListener("click", () => {
    $("catalogSection").scrollIntoView({ behavior: "smooth" });
  });

  $("signInBtn").addEventListener("click", () => openAuthModal("login"));
  $("heroJoinBtn").addEventListener("click", () => openAuthModal("register"));
  $("stripJoinBtn").addEventListener("click", () => openAuthModal("register"));
  $("modalTimerPill").addEventListener("click", () => {
    if (!state.user) openAuthModal("register");
  });

  $("signOutBtn").addEventListener("click", async () => {
    await stopTracking(false);
    await api("/api/auth/logout", { method: "POST" }).catch(() => {});
    state.token = "";
    state.user = null;
    localStorage.removeItem(TOKEN_KEY);
    renderAuthUI();
    await loadTools();
    toast("Signed out.", "");
  });

  $("closeAuthModal").addEventListener("click", closeAuthModal);
  $("authTabRegister").addEventListener("click", () => switchAuthTab("register"));
  $("authTabLogin").addEventListener("click", () => switchAuthTab("login"));

  $("registerForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("authError").classList.add("hidden");
    try {
      const data = await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          name: $("regName").value.trim(),
          email: $("regEmail").value.trim(),
          role_title: $("regRole").value.trim() || "AI Explorer",
          organization: $("regOrg").value.trim(),
          password: $("regPassword").value,
        }),
      });
      await handleAuthSuccess(data);
    } catch (err) {
      $("authError").textContent = err.message;
      $("authError").classList.remove("hidden");
    }
  });

  $("loginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("authError").classList.add("hidden");
    try {
      const data = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: $("loginEmail").value.trim(),
          password: $("loginPassword").value,
        }),
      });
      await handleAuthSuccess(data);
    } catch (err) {
      $("authError").textContent = err.message;
      $("authError").classList.remove("hidden");
    }
  });

  $("closeToolModal").addEventListener("click", closeToolModal);
  $("toolModal").addEventListener("click", (e) => {
    if (e.target === $("toolModal")) closeToolModal();
  });
  $("authModal").addEventListener("click", (e) => {
    if (e.target === $("authModal")) closeAuthModal();
  });
  $("activityModal").addEventListener("click", (e) => {
    if (e.target === $("activityModal")) $("activityModal").classList.add("hidden");
  });

  $("modalBookmarkBtn").addEventListener("click", () => {
    if (state.activeTool) toggleBookmark(state.activeTool.slug);
  });

  document.querySelectorAll(".modal-tabs .tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchModalTab(btn.dataset.tab));
  });

  $("myActivityBtn").addEventListener("click", openActivityModal);
  $("userProfileChip").addEventListener("click", openActivityModal);
  $("stripActivityBtn").addEventListener("click", openActivityModal);
  $("closeActivityModal").addEventListener("click", () => $("activityModal").classList.add("hidden"));

  window.addEventListener("beforeunload", () => {
    stopTracking(true);
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!$("toolModal").classList.contains("hidden")) closeToolModal();
      else if (!$("authModal").classList.contains("hidden")) closeAuthModal();
      else if (!$("activityModal").classList.contains("hidden")) $("activityModal").classList.add("hidden");
    }
  });
}

(async function init() {
  bindEvents();
  await restoreSession();
  await loadTools();
})();
