function detectInitialLang() {
  try {
    const saved = localStorage.getItem("afg_lang");
    if (saved === "zh" || saved === "en") return saved;
  } catch {}
  return (navigator.language || "en").toLowerCase().startsWith("zh") ? "zh" : "en";
}

const state = {
  lang: detectInitialLang(),
  sessions: [],
  session: null,
  evolution: null,
  mode: "grid", // auto-switches to "daily" when loading a daily_curation session
  dailyIndex: 0,
  dailyVerdict: "global_like", // "global_like" | "global_reject" | "select"
  dailyTags: new Set(),
  showAllCats: false,
  tagCategories: [],
  drawerTab: "guide", // "guide" | "anchors"
  filter: "all",
  query: "",
  source: "all",
  recognition: null,
  recording: false,
  voiceBtn: null,
  voiceBtnOrigLabel: "",
  voiceTargetEl: null,
  voiceStatusEl: null,
};

const I18N = {
  zh: {
    dailyCtaTitle: "✨ 每日鉴赏 · Daily Taste",
    dailyCtaDesc: "每天 3 分钟点喜欢/不喜欢 + 选维度 + 语音点评，持续沉淀你的独特个人 Taste。",
    openDaily: "打开今日鉴赏",
    refreshDaily: "换一批",
    modeDaily: "✨ 每日鉴赏",
    modeGrid: "▦ 网格浏览",
    tasteMem: "Taste 记忆 / 宪法",
    drawerNotes: "原始鉴赏笔记",
    prevBtn: "← 上一张",
    skipBtn: "跳过 →",
    likeBtn: "👍 喜欢 Like <kbd>L</kbd>",
    rejectBtn: "👎 不喜欢 Reject <kbd>R</kbd>",
    selectBtn: "⭐ 标杆收藏 Select",
    catLabel: "选择品味维度 Category（可多选，点击上方喜欢/不喜欢自动切换推荐项）",
    showAllCats: "显示全部正负维度",
    showActiveCats: "仅显示当前倾向维度",
    critiqueLabel: "🎤 语音 / 文字评价（随口说哪里好、哪里不好，你的 Agent 画图时会自动归纳成个人规则）",
    micStart: "🎤 开始语音",
    micStop: "⏹ 停止录音",
    micMini: "🎤 语音",
    critiquePh: "例如：左侧放大嵌套和低饱和配色很有质感，但图例有点挡数据，以后不要画这种柱状图...",
    voiceHint: "原话将写入 ~/.agentfiguregallery/taste_notes.jsonl，供你的 Claude Code / Codex 自动总结",
    voiceUnsupported: "当前浏览器未开放 Web Speech API（推荐 Chrome / Edge，或直接用系统听写 / 键盘输入）。",
    voiceListening: "🔴 正在听写",
    voiceDone: "语音已转文字，可微调后点「保存并下一张 →」。",
    voiceErr: "语音识别提示：",
    saveNext: "保存并下一张 →",
    saving: "保存中...",
    saveCardNote: "保存评价",
    cardNoteBtn: "🎤 点评",
    cardNotePh: "语音或文字点评这张图...",
    bucketExplore: "探索边界 · Explore",
    bucketMatch: "契合品味 · Taste Match",
    pendingStatus: "待鉴赏",
    statusLiked: "已喜欢",
    statusRejected: "已不喜欢",
    statusSelected: "已收藏",
    emptyDaily: "点击左侧「打开今日鉴赏」生成今天的 12 张鉴赏卡片",
    emptyNotes: "还没有语音/文字评价记录。在每日鉴赏里点喜欢/不喜欢并说一句评价，你的 Coding Agent 下次画图会自动读取并总结。",
    noteDone: "Agent 已总结",
    notePending: "待 Agent 总结",
    tagsPrefix: "标签：",
    closeLightbox: "关闭 (Esc)",
    langBtn: "EN",
  },
  en: {
    dailyCtaTitle: "✨ Daily Taste Curation",
    dailyCtaDesc: "Spend 3 minutes daily liking/rejecting figures, picking categories, and speaking critiques to evolve your personal taste.",
    openDaily: "Open Today's Deck",
    refreshDaily: "New Batch",
    modeDaily: "✨ Daily Curation",
    modeGrid: "▦ Grid View",
    tasteMem: "Taste Memory",
    drawerNotes: "Raw Taste Notes",
    prevBtn: "← Prev",
    skipBtn: "Skip →",
    likeBtn: "👍 Like <kbd>L</kbd>",
    rejectBtn: "👎 Reject <kbd>R</kbd>",
    selectBtn: "⭐ Gold Select",
    catLabel: "Aesthetic Categories (multi-select; switches with Like / Reject)",
    showAllCats: "Show all positive & negative",
    showActiveCats: "Show active polarity only",
    critiqueLabel: "🎤 Voice / Text Critique (describe what works or fails; your coding agent synthesizes it into rules)",
    micStart: "🎤 Start Voice",
    micStop: "⏹ Stop",
    micMini: "🎤 Voice",
    critiquePh: "e.g., Love the muted palette and zoom inset, but the legend overlaps points...",
    voiceHint: "Saved verbatim to ~/.agentfiguregallery/taste_notes.jsonl for Claude Code / Codex to synthesize automatically",
    voiceUnsupported: "Web Speech API is unavailable in this browser (try Chrome/Edge or use system dictation / keyboard).",
    voiceListening: "🔴 Listening",
    voiceDone: "Voice transcribed. Review and click Save & Next →.",
    voiceErr: "Voice recognition notice: ",
    saveNext: "Save & Next →",
    saving: "Saving...",
    saveCardNote: "Save Note",
    cardNoteBtn: "🎤 Note",
    cardNotePh: "Speak or type a short critique for this figure...",
    bucketExplore: "Explore Boundary",
    bucketMatch: "Taste Match",
    pendingStatus: "unrated",
    statusLiked: "liked",
    statusRejected: "rejected",
    statusSelected: "selected",
    emptyDaily: "Click 'Open Today's Deck' on the left to load today's 12 curation figures.",
    emptyNotes: "No voice/text taste notes yet. Curate figures in Daily mode and your coding agent will synthesize them automatically.",
    noteDone: "synthesized",
    notePending: "pending agent synthesis",
    tagsPrefix: "Tags: ",
    closeLightbox: "Close (Esc)",
    langBtn: "中文",
  },
};

function t(key) {
  return (I18N[state.lang] || I18N.en)[key] || key;
}

const FALLBACK_CATEGORIES = [
  {
    id: "color",
    label: "Color",
    label_zh: "配色",
    positive: [
      { id: "clean_palette", label: "Muted palette", label_zh: "低饱和高级感" },
      { id: "semantic_contrast", label: "Clear contrast", label_zh: "语义对比清晰" },
    ],
    negative: [
      { id: "harsh_colors", label: "Harsh / neon", label_zh: "配色刺眼过饱和" },
      { id: "muddy_palette", label: "Muddy / dull", label_zh: "色调发灰发脏" },
    ],
  },
  {
    id: "layout",
    label: "Layout",
    label_zh: "布局",
    positive: [
      { id: "zoom_detail", label: "Zoom insets", label_zh: "放大嵌套精致" },
      { id: "clear_hierarchy", label: "Clear hierarchy", label_zh: "主次结构分明" },
      { id: "compact_layout", label: "Balanced breathing", label_zh: "多面板呼吸感" },
      { id: "high_density", label: "Info-rich", label_zh: "信息密度高" },
    ],
    negative: [
      { id: "cluttered", label: "Cluttered", label_zh: "拥挤杂乱" },
      { id: "too_sparse", label: "Too sparse", label_zh: "留白过多太稀疏" },
    ],
  },
  {
    id: "typography",
    label: "Typography",
    label_zh: "标注",
    positive: [
      { id: "direct_labels", label: "Direct labels", label_zh: "直接标注干净" },
      { id: "clean_typography", label: "Crisp hierarchy", label_zh: "字号层级清楚" },
    ],
    negative: [
      { id: "label_overlap", label: "Label overlap", label_zh: "压字重叠" },
      { id: "legend_occlusion", label: "Legend blocks data", label_zh: "图例遮挡数据" },
    ],
  },
  {
    id: "style",
    label: "Style & Grammar",
    label_zh: "图种与质感",
    positive: [
      { id: "crisp_dot_edges", label: "Crisp dot edges", label_zh: "圆点描边质感" },
      { id: "diverse_grammars", label: "Diverse charts", label_zh: "图种丰富不重复" },
    ],
    negative: [
      { id: "heavy_grid", label: "Heavy grid/box", label_zh: "重网格重边框" },
      { id: "monotone_style", label: "Repetitive panels", label_zh: "图种重复单调" },
      { id: "avoid_chart_type", label: "Avoid chart type", label_zh: "不喜欢此类图型" },
    ],
  },
];

const el = {
  sessionSelect: document.getElementById("sessionSelect"),
  reloadSessions: document.getElementById("reloadSessions"),
  openDailyDeck: document.getElementById("openDailyDeck"),
  refreshDailyDeck: document.getElementById("refreshDailyDeck"),
  sidebarStreak: document.getElementById("sidebarStreak"),
  plotType: document.getElementById("plotType"),
  candidateLimit: document.getElementById("candidateLimit"),
  minQuality: document.getElementById("minQuality"),
  visualFilter: document.getElementById("visualFilter"),
  strategySelect: document.getElementById("strategySelect"),
  taskInput: document.getElementById("taskInput"),
  generateSession: document.getElementById("generateSession"),
  generateStatus: document.getElementById("generateStatus"),
  evoGenBadge: document.getElementById("evoGenBadge"),
  dailyProgressBadge: document.getElementById("dailyProgressBadge"),
  evoStatsText: document.getElementById("evoStatsText"),
  modeDailyBtn: document.getElementById("modeDailyBtn"),
  modeGridBtn: document.getElementById("modeGridBtn"),
  langToggleBtn: document.getElementById("langToggleBtn"),
  toggleStyleGuide: document.getElementById("toggleStyleGuide"),
  triggerEvolve: document.getElementById("triggerEvolve"),
  styleGuideDrawer: document.getElementById("styleGuideDrawer"),
  styleGuidePath: document.getElementById("styleGuidePath"),
  styleGuideContent: document.getElementById("styleGuideContent"),
  recentAnchorsList: document.getElementById("recentAnchorsList"),
  drawerTabGuide: document.getElementById("drawerTabGuide"),
  drawerTabAnchors: document.getElementById("drawerTabAnchors"),
  closeStyleGuide: document.getElementById("closeStyleGuide"),
  exportBundle: document.getElementById("exportBundle"),
  clearRejected: document.getElementById("clearRejected"),
  message: document.getElementById("message"),

  // Daily stage
  dailyStage: document.getElementById("dailyStage"),
  dailyCardCounter: document.getElementById("dailyCardCounter"),
  dailyBucketBadge: document.getElementById("dailyBucketBadge"),
  dailyCandidateMeta: document.getElementById("dailyCandidateMeta"),
  dailyPrevBtn: document.getElementById("dailyPrevBtn"),
  dailyNextBtn: document.getElementById("dailyNextBtn"),
  dailyFigureImg: document.getElementById("dailyFigureImg"),
  verdictLikeBtn: document.getElementById("verdictLikeBtn"),
  verdictRejectBtn: document.getElementById("verdictRejectBtn"),
  verdictSelectBtn: document.getElementById("verdictSelectBtn"),
  dailyCurrentStatus: document.getElementById("dailyCurrentStatus"),
  toggleAllCatsBtn: document.getElementById("toggleAllCatsBtn"),
  dailyCategoryGrid: document.getElementById("dailyCategoryGrid"),
  voiceLangSelect: document.getElementById("voiceLangSelect"),
  voiceMicBtn: document.getElementById("voiceMicBtn"),
  dailyCritiqueInput: document.getElementById("dailyCritiqueInput"),
  voiceStatusText: document.getElementById("voiceStatusText"),
  anchorNextBtn: document.getElementById("anchorNextBtn"),

  // Grid section
  gridSection: document.getElementById("gridSection"),
  sessionTitle: document.getElementById("sessionTitle"),
  sessionMeta: document.getElementById("sessionMeta"),
  gallery: document.getElementById("gallery"),
  searchInput: document.getElementById("searchInput"),
  sourceFilter: document.getElementById("sourceFilter"),
  filters: document.querySelectorAll(".filter"),
  countAll: document.getElementById("countAll"),
  countCandidate: document.getElementById("countCandidate"),
  countLiked: document.getElementById("countLiked"),
  countGlobalLiked: document.getElementById("countGlobalLiked"),
  countSelected: document.getElementById("countSelected"),
  countRejected: document.getElementById("countRejected"),

  // Lightbox
  lightbox: document.getElementById("lightbox"),
  lightboxImg: document.getElementById("lightboxImg"),
  closeLightbox: document.getElementById("closeLightbox"),
};

function setMessage(text) {
  if (el.message) el.message.textContent = text || "";
}

function setGenerateStatus(text) {
  if (el.generateStatus) el.generateStatus.textContent = text || "";
}

function csrfToken() {
  const meta = document.querySelector('meta[name="afg-csrf"]');
  return meta ? meta.getAttribute("content") || "" : "";
}

async function api(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  const token = csrfToken();
  if (token) headers["X-AFG-CSRF"] = token;
  const response = await fetch(path, { ...options, headers });
  const text = await response.text();
  let payload = {};
  try {
    payload = text ? JSON.parse(text) : {};
  } catch {
    if (!response.ok) throw new Error(`Request failed: ${response.status}`);
    throw new Error("Server returned non-JSON response.");
  }
  if (!response.ok || payload.error) {
    throw new Error(payload.error || `Request failed: ${response.status}`);
  }
  return payload;
}

function activeSessionValue() {
  return el.sessionSelect.value || (state.session && state.session.session_json) || "";
}

function categoriesList() {
  return state.tagCategories && state.tagCategories.length ? state.tagCategories : FALLBACK_CATEGORIES;
}

function isDailySession(sess) {
  if (!sess) return false;
  return sess.mode === "daily" || String(sess.session_id || "").startsWith("daily_curation_");
}

function syncSessionHeader() {
  if (!state.session) return;
  const resolved = state.session.resolved || {};
  const globalCounts = state.session.global_status_counts || {};
  el.sessionTitle.textContent = `${state.session.session_id || "Reference session"}`;
  el.sessionMeta.textContent = `${resolved.plot_type || "mix"} | ${(state.session.candidates || []).length} candidates | global liked ${globalCounts.global_liked || 0}, global rejected ${globalCounts.global_rejected || 0}`;
}

function openLightbox(src, alt) {
  el.lightboxImg.src = src;
  el.lightboxImg.alt = alt || "Figure preview";
  el.lightbox.classList.remove("hidden");
}

function closeLightbox() {
  el.lightbox.classList.add("hidden");
}

el.closeLightbox.addEventListener("click", closeLightbox);
el.lightbox.addEventListener("click", (e) => {
  if (e.target === el.lightbox) closeLightbox();
});

// --- Web Speech API Voice Recognition ---
function resetVoiceButton() {
  if (state.voiceBtn) {
    state.voiceBtn.classList.remove("recording");
    state.voiceBtn.textContent = state.voiceBtnOrigLabel || t("micStart");
  }
  state.voiceBtn = null;
  state.voiceBtnOrigLabel = "";
}

function stopVoiceRecognition() {
  if (state.recognition) {
    try {
      state.recognition.stop();
    } catch {}
    state.recognition = null;
  }
  state.recording = false;
  resetVoiceButton();
}

function startVoiceForTarget(textareaEl, triggerBtn, statusEl) {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    const msg = t("voiceUnsupported");
    if (statusEl) statusEl.textContent = msg;
    setMessage(msg);
    textareaEl.focus();
    return;
  }

  if (state.recording) {
    const sameBtn = state.voiceBtn === triggerBtn;
    stopVoiceRecognition();
    if (sameBtn) return;
  }

  const rec = new SpeechRec();
  rec.lang = (el.voiceLangSelect && el.voiceLangSelect.value) || (state.lang === "zh" ? "zh-CN" : "en-US");
  rec.continuous = true;
  rec.interimResults = true;
  state.recognition = rec;
  state.voiceTargetEl = textareaEl;
  state.voiceStatusEl = statusEl;
  state.voiceBtn = triggerBtn;
  state.voiceBtnOrigLabel = triggerBtn ? triggerBtn.textContent : t("micStart");
  const baseText = textareaEl.value.trim();

  rec.onstart = () => {
    state.recording = true;
    if (triggerBtn) {
      triggerBtn.classList.add("recording");
      triggerBtn.textContent = t("micStop");
    }
    const msg = `${t("voiceListening")} (${rec.lang})...`;
    if (statusEl) statusEl.textContent = msg;
    else setMessage(msg);
  };

  rec.onresult = (event) => {
    let finalChunk = "";
    let interimChunk = "";
    for (let i = 0; i < event.results.length; i++) {
      const piece = event.results[i][0].transcript;
      if (event.results[i].isFinal) finalChunk += piece;
      else interimChunk += piece;
    }
    const prefix = baseText ? `${baseText} ` : "";
    textareaEl.value = `${prefix}${finalChunk}${interimChunk}`.trim();
  };

  rec.onerror = (event) => {
    const msg = `${t("voiceErr")}${event.error}`;
    if (statusEl) statusEl.textContent = msg;
    setMessage(msg);
    stopVoiceRecognition();
  };

  rec.onend = () => {
    if (state.recognition && state.recognition !== rec) return;
    state.recording = false;
    state.recognition = null;
    resetVoiceButton();
    if (textareaEl.value.trim()) {
      if (statusEl) statusEl.textContent = t("voiceDone");
      else setMessage(t("voiceDone"));
    }
  };

  try {
    rec.start();
  } catch (err) {
    const msg = `${t("voiceErr")}${err.message}`;
    if (statusEl) statusEl.textContent = msg;
    setMessage(msg);
    stopVoiceRecognition();
  }
}

// --- Mode switching ---
function setMode(mode) {
  stopVoiceRecognition();
  state.mode = mode === "grid" ? "grid" : "daily";
  el.modeDailyBtn.classList.toggle("active", state.mode === "daily");
  el.modeDailyBtn.setAttribute("aria-selected", String(state.mode === "daily"));
  el.modeGridBtn.classList.toggle("active", state.mode === "grid");
  el.modeGridBtn.setAttribute("aria-selected", String(state.mode === "grid"));
  el.dailyStage.classList.toggle("hidden", state.mode !== "daily");
  el.gridSection.classList.toggle("hidden", state.mode !== "grid");
  if (state.mode === "daily") renderDailyStage();
  else renderGrid();
}

el.modeDailyBtn.addEventListener("click", () => setMode("daily"));
el.modeGridBtn.addEventListener("click", () => setMode("grid"));

// --- Evolution bar & Drawer ---
function updateEvolutionBar(evo) {
  if (!evo) return;
  const catsUpdated = Boolean(evo.tag_categories && evo.tag_categories.length && !state.tagCategories.length);
  if (evo.tag_categories && evo.tag_categories.length) {
    state.tagCategories = evo.tag_categories;
  }
  if (el.evoGenBadge) el.evoGenBadge.textContent = `Iteration ${evo.generation || 1}`;
  const dc = evo.daily_curation || {};
  const todayCount = dc.today_count || 0;
  const goal = dc.daily_goal || 10;
  const streak = dc.streak_days || 0;
  const pendingNotes = evo.pending_notes_count || 0;
  const totalNotes = dc.total_notes || 0;
  if (el.dailyProgressBadge) {
    el.dailyProgressBadge.textContent = state.lang === "zh"
      ? `今日鉴赏 ${todayCount}/${goal} · 连续 ${streak} 天`
      : `Today ${todayCount}/${goal} · ${streak}d streak`;
  }
  if (el.sidebarStreak) {
    el.sidebarStreak.textContent = state.lang === "zh"
      ? `连续 ${streak} 天 · ${totalNotes} 笔记`
      : `${streak}d streak · ${totalNotes} notes`;
  }
  const stats = evo.stats || {};
  if (el.evoStatsText) {
    el.evoStatsText.textContent = state.lang === "zh"
      ? `已沉淀: ${stats.total_likes || 0} 喜欢 · ${stats.total_rejects || 0} 不喜欢 · ${totalNotes} 条评价${pendingNotes ? `（${pendingNotes} 条待 Agent 总结）` : ""}`
      : `Learned: ${stats.total_likes || 0} likes · ${stats.total_rejects || 0} rejects · ${totalNotes} notes${pendingNotes ? ` (${pendingNotes} pending agent synthesis)` : ""}`;
  }
  if (el.styleGuidePath && evo.living_style_guide_path) {
    el.styleGuidePath.textContent = evo.living_style_guide_path;
  }
  if (el.styleGuideContent && evo.living_style_guide_markdown) {
    el.styleGuideContent.textContent = evo.living_style_guide_markdown;
  }
  if (evo.recent_notes) {
    renderRecentNotes(evo.recent_notes);
  }
  if (catsUpdated) {
    renderDailyCategories();
  }
}

function renderRecentNotes(notes) {
  if (!el.recentAnchorsList) return;
  el.recentAnchorsList.innerHTML = "";
  if (!notes || !notes.length) {
    const p = document.createElement("p");
    p.className = "message";
    p.textContent = t("emptyNotes");
    el.recentAnchorsList.appendChild(p);
    return;
  }
  for (const item of notes) {
    const div = document.createElement("div");
    div.className = "anchor-history-item";
    const tagsHtml = (item.tags || []).length ? `<div>${escapeHtml(t("tagsPrefix"))}${escapeHtml((item.tags || []).join(" · "))}</div>` : "";
    const stateLabel = item.synthesized ? t("noteDone") : t("notePending");
    div.innerHTML = `
      <div class="anchor-history-head">
        <span><strong>${escapeHtml(item.verdict || "")}</strong> · ${escapeHtml(item.candidate_id || item.plot_type || "")} · ${escapeHtml(stateLabel)}</span>
        <span>${escapeHtml(item.date || "")}</span>
      </div>
      ${item.critique ? `<div>“${escapeHtml(item.critique)}”</div>` : ""}
      ${tagsHtml}
    `;
    el.recentAnchorsList.appendChild(div);
  }
}

function escapeHtml(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function refreshEvolution(bump = false) {
  const payload = bump
    ? await api("/api/evolve", { method: "POST", body: JSON.stringify({ bump: true }) })
    : await api("/api/evolution");
  state.evolution = payload;
  updateEvolutionBar(payload);
  return payload;
}

// --- Daily Curation Stage ---
function currentDailyCandidate() {
  const cands = (state.session && state.session.candidates) || [];
  if (!cands.length) return null;
  if (state.dailyIndex < 0) state.dailyIndex = 0;
  if (state.dailyIndex >= cands.length) state.dailyIndex = cands.length - 1;
  return cands[state.dailyIndex];
}

function setDailyVerdict(verdict) {
  const prevNeg = state.dailyVerdict === "global_reject" || state.dailyVerdict === "reject";
  const nextNeg = verdict === "global_reject" || verdict === "reject";
  if (prevNeg !== nextNeg && !state.showAllCats) {
    // Drop hidden opposite-polarity tags so flipping Like <-> Reject never submits contradictory tags
    state.dailyTags.clear();
  }
  state.dailyVerdict = verdict;
  el.verdictLikeBtn.classList.toggle("active", verdict === "global_like" || verdict === "like");
  el.verdictRejectBtn.classList.toggle("active", verdict === "global_reject" || verdict === "reject");
  el.verdictSelectBtn.classList.toggle("active", verdict === "select");
  renderDailyCategories();
}

function renderDailyCategories() {
  el.dailyCategoryGrid.innerHTML = "";
  const isNeg = state.dailyVerdict === "global_reject" || state.dailyVerdict === "reject";
  for (const cat of categoriesList()) {
    const box = document.createElement("div");
    box.className = "cat-box";
    const title = document.createElement("div");
    title.className = "cat-box-title";
    title.textContent = state.lang === "zh" ? `${cat.label_zh} · ${cat.label}` : cat.label;
    const chips = document.createElement("div");
    chips.className = "cat-chips";

    const groups = state.showAllCats
      ? [
          { items: cat.positive || [], kind: "pos" },
          { items: cat.negative || [], kind: "neg" },
        ]
      : [{ items: isNeg ? cat.negative || [] : cat.positive || [], kind: isNeg ? "neg" : "pos" }];

    for (const grp of groups) {
      for (const item of grp.items) {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = `tag-chip ${grp.kind}${state.dailyTags.has(item.id) ? " active" : ""}`;
        chip.textContent = `${grp.kind === "pos" ? "+" : "-"} ${state.lang === "zh" ? item.label_zh : item.label}`;
        chip.title = state.lang === "zh" ? item.label : item.label_zh;
        chip.addEventListener("click", () => {
          if (state.dailyTags.has(item.id)) state.dailyTags.delete(item.id);
          else state.dailyTags.add(item.id);
          renderDailyCategories();
        });
        chips.appendChild(chip);
      }
    }
    box.append(title, chips);
    el.dailyCategoryGrid.appendChild(box);
  }
}

function formatCandidateStatus(cand) {
  if (cand.global_status === "global_liked") return t("statusLiked");
  if (cand.global_status === "global_rejected") return t("statusRejected");
  if (cand.status === "selected") return t("statusSelected");
  if (cand.status === "liked") return t("statusLiked");
  if (cand.status === "rejected") return t("statusRejected");
  return t("pendingStatus");
}

function renderDailyStage() {
  const cands = (state.session && state.session.candidates) || [];
  const cand = currentDailyCandidate();
  if (!cand) {
    el.dailyCardCounter.textContent = "0 / 0";
    el.dailyCandidateMeta.textContent = t("emptyDaily");
    el.dailyCurrentStatus.textContent = t("pendingStatus");
    el.dailyCurrentStatus.className = "status candidate";
    el.dailyFigureImg.removeAttribute("src");
    return;
  }

  el.dailyCardCounter.textContent = state.lang === "zh"
    ? `第 ${state.dailyIndex + 1} / ${cands.length} 张`
    : `${state.dailyIndex + 1} / ${cands.length}`;
  const bucket = cand.curation_bucket || "taste_match";
  el.dailyBucketBadge.textContent = bucket === "explore_boundary" ? t("bucketExplore") : t("bucketMatch");
  el.dailyBucketBadge.classList.toggle("explore", bucket === "explore_boundary");

  const tasteStr = typeof cand.taste_score === "number" ? ` · Taste ${cand.taste_score >= 0 ? "+" : ""}${cand.taste_score.toFixed(1)}` : "";
  el.dailyCandidateMeta.textContent = `${cand.plot_type || cand.primary_plot_type || "figure"} · ${cand.source_repo || "unknown"}${tasteStr}`;

  const imgSrc = cand.preview_url || `/media?path=${encodeURIComponent(cand.preview_path)}`;
  el.dailyFigureImg.src = imgSrc;
  el.dailyFigureImg.alt = cand.display_id || cand.candidate_id;

  el.dailyCurrentStatus.textContent = formatCandidateStatus(cand);
  el.dailyCurrentStatus.className = `status ${cand.status || "candidate"}`;

  if (cand.global_status === "global_rejected" || cand.status === "rejected") {
    setDailyVerdict("global_reject");
  } else if (cand.status === "selected") {
    setDailyVerdict("select");
  } else {
    setDailyVerdict("global_like");
  }
}

async function submitDailyNote() {
  const cand = currentDailyCandidate();
  if (!cand) return;
  stopVoiceRecognition();
  const btn = el.anchorNextBtn;
  try {
    btn.disabled = true;
    btn.textContent = t("saving");
    const cid = cand.candidate_id || cand.stable_candidate_id || cand.display_id;
    const payload = await api("/api/taste-note", {
      method: "POST",
      body: JSON.stringify({
        session: activeSessionValue(),
        candidate_id: cid,
        action: state.dailyVerdict,
        tags: Array.from(state.dailyTags),
        critique: el.dailyCritiqueInput.value.trim(),
        plot_type: cand.plot_type || cand.primary_plot_type || "",
        updated_at: new Date().toISOString(),
      }),
    });
    if (payload.session) state.session = payload.session;
    if (payload.evolution) {
      state.evolution = payload.evolution;
      updateEvolutionBar(payload.evolution);
    }

    state.dailyTags.clear();
    el.dailyCritiqueInput.value = "";
    if (state.session && state.session.candidates.length) {
      state.dailyIndex = (state.dailyIndex + 1) % state.session.candidates.length;
    }
    syncSessionHeader();
    renderDailyStage();
    updateCounts();
    const savedMsg = state.lang === "zh"
      ? `✓ 已保存 ${cid}（你的 Agent 下次画图时会自动读取并总结）`
      : `✓ Saved ${cid} (your coding agent will synthesize new notes automatically)`;
    if (el.voiceStatusText) el.voiceStatusText.textContent = savedMsg;
    setMessage(savedMsg);
  } catch (err) {
    setMessage(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = t("saveNext");
  }
}

// --- Sessions & Daily Deck loading ---
async function openOrCreateDaily(refresh = false) {
  el.openDailyDeck.disabled = true;
  el.refreshDailyDeck.disabled = true;
  try {
    setMessage(state.lang === "zh"
      ? (refresh ? "正在换一批今日鉴赏图..." : "正在加载今日鉴赏卡片...")
      : (refresh ? "Generating fresh daily batch..." : "Loading today's daily deck..."));
    const session = await api("/api/daily", {
      method: "POST",
      body: JSON.stringify({ limit: 12, refresh }),
    });
    state.session = session;
    state.dailyIndex = 0;
    state.dailyTags.clear();
    el.dailyCritiqueInput.value = "";
    await loadSessions(session.session_json, false);
    syncSessionHeader();
    if (session.evolution) updateEvolutionBar(session.evolution);
    populateSourceFilter();
    updateCounts();
    setMode("daily");
    setMessage(state.lang === "zh"
      ? `已载入今日鉴赏（${(session.candidates || []).length} 张）`
      : `Loaded daily deck (${(session.candidates || []).length} figures)`);
  } catch (err) {
    setMessage(err.message);
  } finally {
    el.openDailyDeck.disabled = false;
    el.refreshDailyDeck.disabled = false;
  }
}

async function loadSessions(preferred, autoLoad = true) {
  const payload = await api("/api/sessions");
  state.sessions = payload.sessions || [];
  el.sessionSelect.innerHTML = "";
  for (const session of state.sessions) {
    const option = document.createElement("option");
    option.value = session.session_json;
    option.textContent = `${session.session_id} (${session.plot_type || "mix"}, ${session.candidate_count})`;
    el.sessionSelect.appendChild(option);
  }
  if (preferred) {
    const match = state.sessions.find((s) => s.session_json === preferred || s.session_id === preferred);
    if (match) el.sessionSelect.value = match.session_json;
  }
  // Always honor the newest session (state.sessions[0]) so `first-run` / `gallery --plot-type` open their requested session
  if (!el.sessionSelect.value && state.sessions[0]) {
    el.sessionSelect.value = state.sessions[0].session_json;
  }
  if (autoLoad) {
    if (el.sessionSelect.value) {
      await loadSession(el.sessionSelect.value, true);
    } else {
      await openOrCreateDaily(false);
    }
  }
}

async function loadSession(sessionPath, autoPickMode = false) {
  state.session = await api(`/api/session?session=${encodeURIComponent(sessionPath)}`);
  el.sessionSelect.value = state.session.session_json;
  state.dailyIndex = 0;
  syncSessionHeader();
  if (state.session.evolution) updateEvolutionBar(state.session.evolution);
  populateSourceFilter();
  updateCounts();
  if (autoPickMode) {
    setMode(isDailySession(state.session) ? "daily" : "grid");
  } else if (state.mode === "daily") {
    renderDailyStage();
  } else {
    renderGrid();
  }
}

// --- Grid View ---
function populateSourceFilter() {
  const current = el.sourceFilter.value || "all";
  const sources = new Set();
  for (const candidate of (state.session && state.session.candidates) || []) {
    if (candidate.source_repo) sources.add(candidate.source_repo);
  }
  el.sourceFilter.innerHTML = '<option value="all">All sources</option>';
  for (const source of Array.from(sources).sort()) {
    const option = document.createElement("option");
    option.value = source;
    option.textContent = source;
    el.sourceFilter.appendChild(option);
  }
  el.sourceFilter.value = Array.from(sources).includes(current) ? current : "all";
  state.source = el.sourceFilter.value;
}

function updateCounts() {
  const candidates = state.session ? state.session.candidates : [];
  const isTypeLiked = (item) => item.status === "liked" || item.status === "selected";
  const isRejected = (item) => item.status === "rejected" || item.global_status === "global_rejected";
  el.countAll.textContent = candidates.length;
  el.countCandidate.textContent = candidates.filter((i) => i.status === "candidate" && i.global_status !== "global_rejected").length;
  el.countLiked.textContent = candidates.filter(isTypeLiked).length;
  el.countGlobalLiked.textContent = candidates.filter((i) => i.global_status === "global_liked").length;
  el.countSelected.textContent = candidates.filter((i) => i.status === "selected").length;
  el.countRejected.textContent = candidates.filter(isRejected).length;
}

function candidateText(candidate) {
  return [
    candidate.candidate_id,
    candidate.stable_candidate_id,
    candidate.display_id,
    candidate.session_candidate_id,
    candidate.reference_candidate_id,
    candidate.source_repo,
    candidate.subtype,
    candidate.plot_type,
    candidate.why_suggested,
    candidate.taste_reasons && candidate.taste_reasons.join(" "),
    candidate.facets && Object.values(candidate.facets).flat().join(" "),
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
}

function visibleCandidates() {
  if (!state.session) return [];
  const query = state.query.trim().toLowerCase();
  return state.session.candidates.filter((candidate) => {
    const typeLiked = candidate.status === "liked" || candidate.status === "selected";
    const globallyRejected = candidate.global_status === "global_rejected";
    if (state.filter === "all" && globallyRejected) return false;
    if (state.filter === "candidate" && (globallyRejected || candidate.status !== "candidate")) return false;
    if (state.filter === "liked" && (!typeLiked || globallyRejected)) return false;
    if (state.filter === "global_liked" && candidate.global_status !== "global_liked") return false;
    if (state.filter === "selected" && (candidate.status !== "selected" || globallyRejected)) return false;
    if (state.filter === "rejected" && candidate.status !== "rejected" && !globallyRejected) return false;
    if (state.source !== "all" && candidate.source_repo !== state.source) return false;
    if (query && !candidateText(candidate).includes(query)) return false;
    return true;
  });
}

function renderGrid() {
  updateCounts();
  for (const button of el.filters) {
    button.classList.toggle("active", button.dataset.filter === state.filter);
  }
  const candidates = visibleCandidates();
  el.gallery.innerHTML = "";
  if (!candidates.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = "No candidates match the current filters.";
    el.gallery.appendChild(empty);
    return;
  }
  const fragment = document.createDocumentFragment();
  for (const candidate of candidates) {
    fragment.appendChild(candidateCard(candidate));
  }
  el.gallery.appendChild(fragment);
}

function candidateCard(candidate) {
  const card = document.createElement("article");
  card.className = `candidate-card ${candidate.status} ${candidate.global_status || ""}`;

  const imgSrc = candidate.preview_url || `/media?path=${encodeURIComponent(candidate.preview_path)}`;
  const image = document.createElement("img");
  image.className = "candidate-image";
  image.loading = "lazy";
  image.alt = candidate.display_id || candidate.candidate_id;
  image.src = imgSrc;
  image.style.cursor = "zoom-in";
  image.addEventListener("click", () => openLightbox(imgSrc, image.alt));

  const body = document.createElement("div");
  body.className = "candidate-body";

  const head = document.createElement("div");
  head.className = "candidate-head";
  const id = document.createElement("div");
  id.className = "candidate-id";
  id.textContent = candidate.display_id || candidate.candidate_id;
  if (candidate.session_candidate_id && candidate.session_candidate_id !== id.textContent) {
    const slot = document.createElement("span");
    slot.className = "session-slot";
    slot.textContent = candidate.session_candidate_id;
    id.appendChild(slot);
  }
  const status = document.createElement("span");
  status.className = `status ${candidate.status}`;
  status.textContent = candidate.global_status && candidate.global_status !== "none"
    ? `${candidate.status} · ${candidate.global_status.replace("global_", "G ")}`
    : candidate.status;
  head.append(id, status);

  const repo = document.createElement("div");
  repo.className = "repo";
  const scoreStr = candidate.quality_score ? ` | score ${candidate.quality_score}` : "";
  repo.textContent = `${candidate.source_repo || "unknown"} · ${candidate.plot_type || candidate.primary_plot_type || ""}${scoreStr}`;

  const summary = document.createElement("div");
  summary.className = "summary";
  const facets = candidate.facets || {};
  const facetText = Object.entries(facets)
    .map(([k, v]) => `${k}: ${(v || []).slice(0, 3).join(", ")}`)
    .slice(0, 2)
    .join(" | ");
  summary.textContent = [candidate.why_suggested, facetText].filter(Boolean).join(" | ");

  const tasteRow = document.createElement("div");
  if (typeof candidate.taste_score === "number" && Math.abs(candidate.taste_score) >= 0.5) {
    const pill = document.createElement("span");
    pill.className = `taste-pill${candidate.taste_score < 0 ? " negative" : ""}`;
    pill.textContent = `Taste ${candidate.taste_score > 0 ? "+" : ""}${candidate.taste_score.toFixed(1)}`;
    tasteRow.appendChild(pill);
  }

  const actions = document.createElement("div");
  actions.className = "actions";

  // Inline mini critique drawer inside each grid card (with Like/Reject toggle + categories + voice)
  const drawer = document.createElement("div");
  drawer.className = "card-critique-drawer hidden";
  const cardTags = new Set();
  let cardVerdict = candidate.global_status === "global_rejected" ? "global_reject" : "global_like";

  const miniVerdictRow = document.createElement("div");
  miniVerdictRow.className = "btn-row";
  const miniLike = document.createElement("button");
  miniLike.type = "button";
  miniLike.className = "small like";
  miniLike.textContent = "👍 Like";
  const miniReject = document.createElement("button");
  miniReject.type = "button";
  miniReject.className = "small reject";
  miniReject.textContent = "👎 Reject";

  const chipWrap = document.createElement("div");
  chipWrap.className = "tag-tray";
  const renderCardChips = () => {
    miniLike.classList.toggle("active", cardVerdict === "global_like");
    miniReject.classList.toggle("active", cardVerdict === "global_reject");
    chipWrap.innerHTML = "";
    const isNeg = cardVerdict === "global_reject";
    for (const cat of categoriesList()) {
      for (const item of isNeg ? cat.negative || [] : cat.positive || []) {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = `tag-chip ${isNeg ? "neg" : "pos"}${cardTags.has(item.id) ? " active" : ""}`;
        chip.textContent = `${isNeg ? "-" : "+"} ${state.lang === "zh" ? item.label_zh : item.label}`;
        chip.onclick = () => {
          if (cardTags.has(item.id)) cardTags.delete(item.id);
          else cardTags.add(item.id);
          renderCardChips();
        };
        chipWrap.appendChild(chip);
      }
    }
  };
  miniLike.onclick = () => {
    cardVerdict = "global_like";
    cardTags.clear();
    renderCardChips();
  };
  miniReject.onclick = () => {
    cardVerdict = "global_reject";
    cardTags.clear();
    renderCardChips();
  };
  miniVerdictRow.append(miniLike, miniReject);
  renderCardChips();

  const noteArea = document.createElement("textarea");
  noteArea.rows = 2;
  noteArea.placeholder = t("cardNotePh");
  const drawerBtns = document.createElement("div");
  drawerBtns.className = "btn-row";
  const micMini = document.createElement("button");
  micMini.type = "button";
  micMini.className = "mic-btn";
  micMini.textContent = t("micMini");
  micMini.onclick = () => startVoiceForTarget(noteArea, micMini, null);

  const saveMini = document.createElement("button");
  saveMini.type = "button";
  saveMini.className = "primary-cta small";
  saveMini.textContent = t("saveCardNote");
  saveMini.onclick = async () => {
    stopVoiceRecognition();
    try {
      saveMini.disabled = true;
      const cid = candidate.candidate_id || candidate.stable_candidate_id || candidate.display_id;
      const payload = await api("/api/taste-note", {
        method: "POST",
        body: JSON.stringify({
          session: activeSessionValue(),
          candidate_id: cid,
          action: cardVerdict,
          tags: Array.from(cardTags),
          critique: noteArea.value.trim(),
          plot_type: candidate.plot_type || candidate.primary_plot_type || "",
        }),
      });
      if (payload.session) state.session = payload.session;
      if (payload.evolution) updateEvolutionBar(payload.evolution);
      setMessage(state.lang === "zh" ? `已保存 ${cid} 到品味日志` : `Saved note for ${cid}`);
      renderGrid();
    } catch (err) {
      setMessage(err.message);
    } finally {
      saveMini.disabled = false;
    }
  };
  drawerBtns.append(micMini, saveMini);
  drawer.append(miniVerdictRow, chipWrap, noteArea, drawerBtns);

  const critiqueToggle = document.createElement("button");
  critiqueToggle.type = "button";
  critiqueToggle.textContent = t("cardNoteBtn");
  critiqueToggle.onclick = () => {
    renderCardChips();
    drawer.classList.toggle("hidden");
  };

  actions.append(
    quickActionBtn("Like", "like", candidate),
    quickActionBtn("Reject", "reject", candidate),
    quickActionBtn("Select", "select", candidate),
    quickActionBtn("Clear", "clear", candidate),
    quickActionBtn("G Like", "global_like", candidate),
    quickActionBtn("G Reject", "global_reject", candidate),
    quickActionBtn("G Clear", "global_clear", candidate),
    critiqueToggle
  );
  body.append(head, repo);
  if (summary.textContent) body.append(summary);
  if (tasteRow.childNodes.length) body.append(tasteRow);
  body.append(actions, drawer);
  card.append(image, body);
  return card;
}

function quickActionBtn(label, action, candidate) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.className = action;
  if (
    (action === "like" && (candidate.status === "liked" || candidate.status === "selected")) ||
    (action === "reject" && candidate.status === "rejected") ||
    (action === "select" && candidate.status === "selected") ||
    (action === "global_like" && candidate.global_status === "global_liked") ||
    (action === "global_reject" && candidate.global_status === "global_rejected")
  ) {
    button.classList.add("active");
  }
  button.addEventListener("click", async () => {
    try {
      button.disabled = true;
      const cid = candidate.candidate_id || candidate.stable_candidate_id || candidate.display_id;
      state.session = await api("/api/preferences", {
        method: "POST",
        body: JSON.stringify({
          session: activeSessionValue(),
          candidate_id: cid,
          action,
          updated_at: new Date().toISOString(),
        }),
      });
      if (state.session.evolution) updateEvolutionBar(state.session.evolution);
      syncSessionHeader();
      renderGrid();
    } catch (err) {
      setMessage(err.message);
    } finally {
      button.disabled = false;
    }
  });
  return button;
}

// --- Event Listeners ---
el.openDailyDeck.addEventListener("click", () => openOrCreateDaily(false));
el.refreshDailyDeck.addEventListener("click", () => openOrCreateDaily(true));

el.verdictLikeBtn.addEventListener("click", () => setDailyVerdict("global_like"));
el.verdictRejectBtn.addEventListener("click", () => setDailyVerdict("global_reject"));
el.verdictSelectBtn.addEventListener("click", () => setDailyVerdict("select"));

el.toggleAllCatsBtn.addEventListener("click", () => {
  state.showAllCats = !state.showAllCats;
  el.toggleAllCatsBtn.textContent = state.showAllCats ? t("showActiveCats") : t("showAllCats");
  renderDailyCategories();
});

el.voiceMicBtn.addEventListener("click", () => {
  startVoiceForTarget(el.dailyCritiqueInput, el.voiceMicBtn, el.voiceStatusText);
});

el.anchorNextBtn.addEventListener("click", () => submitDailyNote());

el.dailyPrevBtn.addEventListener("click", () => {
  stopVoiceRecognition();
  const cands = (state.session && state.session.candidates) || [];
  if (!cands.length) return;
  state.dailyIndex = (state.dailyIndex - 1 + cands.length) % cands.length;
  state.dailyTags.clear();
  el.dailyCritiqueInput.value = "";
  renderDailyStage();
});

el.dailyNextBtn.addEventListener("click", () => {
  stopVoiceRecognition();
  const cands = (state.session && state.session.candidates) || [];
  if (!cands.length) return;
  state.dailyIndex = (state.dailyIndex + 1) % cands.length;
  state.dailyTags.clear();
  el.dailyCritiqueInput.value = "";
  renderDailyStage();
});

el.dailyFigureImg.addEventListener("click", () => {
  if (el.dailyFigureImg.src) openLightbox(el.dailyFigureImg.src, el.dailyFigureImg.alt);
});

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    closeLightbox();
    return;
  }
  if (state.mode !== "daily") return;
  const tag = (document.activeElement && document.activeElement.tagName) || "";
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
  if (e.key === "l" || e.key === "L") setDailyVerdict("global_like");
  else if (e.key === "r" || e.key === "R") setDailyVerdict("global_reject");
  else if (e.key === "ArrowRight") el.dailyNextBtn.click();
  else if (e.key === "ArrowLeft") el.dailyPrevBtn.click();
});

el.reloadSessions.addEventListener("click", async () => {
  try {
    await loadSessions(activeSessionValue());
    setMessage("Sessions refreshed.");
  } catch (err) {
    setMessage(err.message);
  }
});

el.sessionSelect.addEventListener("change", async () => {
  try {
    await loadSession(el.sessionSelect.value, true);
  } catch (err) {
    setMessage(err.message);
  }
});

el.generateSession.addEventListener("click", async () => {
  const orig = el.generateSession.textContent;
  try {
    setGenerateStatus("Generating session...");
    el.generateSession.disabled = true;
    el.generateSession.textContent = "Generating...";
    const plotType = el.plotType.value;
    const payload = await api("/api/generate", {
      method: "POST",
      body: JSON.stringify({
        plot_type: plotType,
        task: el.taskInput.value,
        limit: Number(el.candidateLimit.value || 60),
        min_quality: Number(el.minQuality.value || 40),
        visual_filter: el.visualFilter.value || "balanced",
        session_id: `gallery_${plotType}_${el.strategySelect.value}_${Date.now()}`,
        strategy: el.strategySelect.value || "explore",
        seed: Date.now(),
      }),
    });
    const generatedSession = payload.paths && payload.paths.session_json ? payload.paths.session_json : payload.session_id;
    await loadSessions(generatedSession, true);
    setGenerateStatus(`Generated ${payload.session_id} (${(payload.candidates || []).length} candidates).`);
  } catch (err) {
    setGenerateStatus(err.message);
  } finally {
    el.generateSession.disabled = false;
    el.generateSession.textContent = orig;
  }
});

el.exportBundle.addEventListener("click", async () => {
  try {
    const payload = await api("/api/export", {
      method: "POST",
      body: JSON.stringify({ session: activeSessionValue(), copy_scripts: true }),
    });
    setMessage(`Bundle exported: ${payload.paths.bundle_json}`);
  } catch (err) {
    setMessage(err.message);
  }
});

el.clearRejected.addEventListener("click", async () => {
  try {
    state.session = await api("/api/preferences", {
      method: "POST",
      body: JSON.stringify({
        session: activeSessionValue(),
        action: "clear_rejected",
        updated_at: new Date().toISOString(),
      }),
    });
    syncSessionHeader();
    updateCounts();
    if (state.mode === "daily") renderDailyStage();
    else renderGrid();
  } catch (err) {
    setMessage(err.message);
  }
});

el.searchInput.addEventListener("input", () => {
  state.query = el.searchInput.value;
  renderGrid();
});

el.sourceFilter.addEventListener("change", () => {
  state.source = el.sourceFilter.value;
  renderGrid();
});

for (const button of el.filters) {
  button.addEventListener("click", () => {
    state.filter = button.dataset.filter;
    renderGrid();
  });
}

function setDrawerTab(tab) {
  state.drawerTab = tab;
  el.drawerTabGuide.classList.toggle("active-tab", tab === "guide");
  el.drawerTabAnchors.classList.toggle("active-tab", tab === "anchors");
  el.styleGuideContent.classList.toggle("hidden", tab !== "guide");
  el.recentAnchorsList.classList.toggle("hidden", tab !== "anchors");
}

el.drawerTabGuide.addEventListener("click", () => setDrawerTab("guide"));
el.drawerTabAnchors.addEventListener("click", () => setDrawerTab("anchors"));

el.toggleStyleGuide.addEventListener("click", async () => {
  try {
    await refreshEvolution(false);
    el.styleGuideDrawer.classList.toggle("hidden");
  } catch (err) {
    setMessage(err.message);
  }
});

el.closeStyleGuide.addEventListener("click", () => {
  el.styleGuideDrawer.classList.add("hidden");
});

el.triggerEvolve.addEventListener("click", async () => {
  try {
    const evo = await refreshEvolution(true);
    el.styleGuideDrawer.classList.remove("hidden");
    setMessage(`Evolved to Iteration ${evo.generation}: ${evo.living_style_guide_path}`);
  } catch (err) {
    setMessage(err.message);
  }
});

function applyLocale() {
  document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
  const ctaTitle = document.querySelector(".daily-cta-head strong");
  const ctaDesc = document.querySelector(".daily-cta-block .message");
  if (ctaTitle) ctaTitle.textContent = t("dailyCtaTitle");
  if (ctaDesc) ctaDesc.textContent = t("dailyCtaDesc");
  if (el.openDailyDeck) el.openDailyDeck.textContent = t("openDaily");
  if (el.refreshDailyDeck) el.refreshDailyDeck.textContent = t("refreshDaily");
  if (el.modeDailyBtn) el.modeDailyBtn.textContent = t("modeDaily");
  if (el.modeGridBtn) el.modeGridBtn.textContent = t("modeGrid");
  if (el.toggleStyleGuide) el.toggleStyleGuide.textContent = t("tasteMem");
  if (el.drawerTabAnchors) el.drawerTabAnchors.textContent = t("drawerNotes");
  if (el.dailyPrevBtn) el.dailyPrevBtn.textContent = t("prevBtn");
  if (el.dailyNextBtn) el.dailyNextBtn.textContent = t("skipBtn");
  if (el.verdictLikeBtn) el.verdictLikeBtn.innerHTML = t("likeBtn");
  if (el.verdictRejectBtn) el.verdictRejectBtn.innerHTML = t("rejectBtn");
  if (el.verdictSelectBtn) el.verdictSelectBtn.innerHTML = t("selectBtn");
  const secLabels = document.querySelectorAll(".daily-controls .section-label");
  if (secLabels[0]) secLabels[0].textContent = t("catLabel");
  if (secLabels[1]) secLabels[1].textContent = t("critiqueLabel");
  if (el.toggleAllCatsBtn) el.toggleAllCatsBtn.textContent = state.showAllCats ? t("showActiveCats") : t("showAllCats");
  if (el.voiceMicBtn && !state.recording) el.voiceMicBtn.textContent = t("micStart");
  if (el.voiceLangSelect) el.voiceLangSelect.value = state.lang === "zh" ? "zh-CN" : "en-US";
  if (el.dailyCritiqueInput) el.dailyCritiqueInput.placeholder = t("critiquePh");
  if (el.voiceStatusText && !state.recording) el.voiceStatusText.textContent = t("voiceHint");
  if (el.anchorNextBtn) el.anchorNextBtn.textContent = t("saveNext");
  if (el.closeLightbox) el.closeLightbox.textContent = t("closeLightbox");
  if (el.langToggleBtn) el.langToggleBtn.textContent = t("langBtn");
  if (state.evolution) updateEvolutionBar(state.evolution);
  renderDailyCategories();
  if (state.mode === "daily") renderDailyStage();
  else renderGrid();
}

if (el.langToggleBtn) {
  el.langToggleBtn.addEventListener("click", () => {
    state.lang = state.lang === "zh" ? "en" : "zh";
    try {
      localStorage.setItem("afg_lang", state.lang);
    } catch {}
    applyLocale();
  });
}

// Boot
applyLocale();
refreshEvolution(false).catch(() => {});
loadSessions().catch((err) => setMessage(err.message));
