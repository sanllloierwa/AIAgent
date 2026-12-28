"use strict";

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

const LAYOUTS = [
  ["bullets", "要点列表"],
  ["two_col", "左右对比"],
  ["timeline", "时间线"],
  ["stats", "数据指标"],
  ["cards", "卡片"],
  ["flow", "流程"],
  ["quote", "引语"],
  ["table", "表格"],
  ["image_text", "图文"],
];

const state = {
  deck: null,
  themes: [],
  selectedId: null,
  history: [],
  chat: [],
  chatThinking: false,
  busy: false,
  activeTab: "content",
  sample: null,
};

const els = {};

document.addEventListener("DOMContentLoaded", boot);

async function boot() {
  cacheEls();
  bindStaticEvents();
  populateLayoutSelects();
  try {
    const data = await api("/api/templates");
    state.themes = data.themes || [];
  } catch (err) {
    console.warn(err);
  }
  renderThemes();

  const params = new URLSearchParams(location.search);
  let deckId = params.get("deck");
  if (!deckId) {
    try {
      const data = await api("/api/decks");
      deckId = data.decks && data.decks[0] && data.decks[0].id;
    } catch (err) {
      console.warn(err);
    }
  }
  if (deckId) {
    try {
      const data = await api(`/api/decks/${encodeURIComponent(deckId)}`);
      applyDeck(data.deck);
    } catch (err) {
      toast(err.message || "加载演示文稿失败");
    }
  }
  if (!state.deck) showEmpty();
  const tab = params.get("tab");
  if (["content", "theme", "chat"].includes(tab)) switchTab(tab);
  if (params.get("new") === "1") openNewModal();
}

function cacheEls() {
  const ids = [
    "deckTitle", "modeBadge", "btnUndo", "btnNew", "btnGenerateAll", "btnExport", "btnExportPptx",
    "progress", "progressBar", "progressText", "btnAddSection", "outlineTree",
    "selectionInfo", "layoutSelect", "btnGenerateSlide", "btnMoveUp", "btnMoveDown",
    "btnDeleteSlide", "canvas", "emptyState", "btnStart", "inspectorEmpty",
    "inspectorForm", "editTitle", "editLayout", "editNotes", "btnAddBullet",
    "btnRemoveBullet", "themeGrid", "themePrompt", "btnThemePrompt", "themeNote",
    "chatLog", "chatInput", "btnChatSend", "modal", "modalCard", "toast",
  ];
  ids.forEach((id) => { els[id] = document.getElementById(id); });
}

/* ----------------------------- helpers ----------------------------- */
async function api(path, options = {}) {
  const opts = { ...options, headers: { "Content-Type": "application/json", ...(options.headers || {}) } };
  const res = await fetch(path, opts);
  const text = await res.text();
  let data = {};
  if (text) {
    try { data = JSON.parse(text); } catch (_) { data = { raw: text }; }
  }
  if (!res.ok) throw new Error(data.error || `请求失败 (${res.status})`);
  return data;
}

function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function clone(obj) { return JSON.parse(JSON.stringify(obj)); }

let toastTimer = null;
function toast(message) {
  els.toast.textContent = message;
  els.toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => els.toast.classList.remove("show"), 2400);
}

function findSlide(id) {
  if (!state.deck || !id) return null;
  return state.deck.slides.find((s) => s.id === id) || null;
}
function findSection(id) {
  if (!state.deck) return null;
  return state.deck.sections.find((s) => s.id === id) || null;
}
function currentSlide() { return findSlide(state.selectedId); }
function slideIndex(slide) { return state.deck ? state.deck.slides.indexOf(slide) : -1; }
function slidesOf(sectionId) {
  return state.deck ? state.deck.slides.filter((s) => s.section_id === sectionId) : [];
}

function getByPath(obj, path) {
  const parts = String(path).split(".");
  let cur = obj;
  for (const part of parts) {
    if (cur == null) return undefined;
    cur = cur[part];
  }
  return cur;
}
function setByPath(obj, path, value) {
  const parts = String(path).split(".");
  let cur = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    const key = parts[i];
    if (cur[key] == null) cur[key] = /^\d+$/.test(parts[i + 1]) ? [] : {};
    cur = cur[key];
  }
  cur[parts[parts.length - 1]] = value;
}

function pushHistory() {
  if (!state.deck) return;
  state.history.push(clone(state.deck));
  if (state.history.length > 30) state.history.shift();
}

function setBusy(busy) {
  state.busy = busy;
  updateToolbar();
}

function layoutOptions(selected) {
  return LAYOUTS.map(([value, label]) =>
    `<option value="${value}"${value === selected ? " selected" : ""}>${label}</option>`).join("");
}
function populateLayoutSelects() {
  els.layoutSelect.innerHTML = layoutOptions("bullets");
  els.editLayout.innerHTML = layoutOptions("bullets");
}

function sectionName(sectionId) {
  const sec = findSection(sectionId);
  return sec ? sec.title : "";
}

function applyDeck(deck, options = {}) {
  if (!deck) return;
  const changed = !state.deck || state.deck.id !== deck.id;
  state.deck = deck;
  if (changed) {
    state.history = [];
    state.chat = [];
    state.selectedId = deck.slides && deck.slides.length ? deck.slides[0].id : null;
    state.chat.push({ role: "assistant", text: "选中一页，然后用一句话告诉我要改什么。比如“改成左右两栏”“加一条具体案例”。" });
  }
  if (!findSlide(state.selectedId)) {
    state.selectedId = deck.slides && deck.slides.length ? deck.slides[0].id : null;
  }
  els.deckTitle.value = deck.title || "";
  els.deckTitle.disabled = false;
  els.modeBadge.textContent = deck.mode === "offline" ? "离线兜底" : (deck.mode === "demo" ? "示例" : "LLM 生成");
  els.modeBadge.className = "badge" + (deck.mode === "offline" ? " offline" : (deck.mode === "demo" ? " demo" : ""));
  document.title = `${deck.title || "演示文稿"} · MajorAgent Studio`;
  renderAll();
}

function showEmpty() {
  state.deck = null;
  state.selectedId = null;
  state.chat = [];
  els.emptyState.classList.remove("hidden");
  els.canvas.innerHTML = "";
  els.outlineTree.innerHTML = '<div class="outline-empty">新建演示文稿后，这里会显示章节与页面。</div>';
  els.deckTitle.value = "";
  els.deckTitle.disabled = true;
  els.modeBadge.classList.add("hidden");
  els.inspectorEmpty.classList.remove("hidden");
  els.inspectorForm.classList.add("hidden");
  els.chatLog.innerHTML = "";
  renderChat();
  updateToolbar();
}

/* ----------------------------- render ----------------------------- */
function renderAll(preserveScroll = true) {
  const top = els.canvas.scrollTop;
  renderOutline();
  renderCanvas();
  renderInspector();
  renderThemes();
  renderChat();
  updateToolbar();
  if (preserveScroll) requestAnimationFrame(() => { els.canvas.scrollTop = top; });
}

function renderOutline() {
  if (!state.deck) {
    els.outlineTree.innerHTML = '<div class="outline-empty">新建演示文稿后，这里会显示章节与页面。</div>';
    return;
  }
  const html = state.deck.sections.map((sec, si) => {
    const slides = slidesOf(sec.id);
    const rows = slides.map((slide) => {
      const idx = slideIndex(slide) + 1;
      const active = slide.id === state.selectedId ? " active" : "";
      const status = slide.status === "ready" ? "ready" : (slide.status === "generating" ? "generating" : "");
      return `<div class="slide-row${active}" data-slide-id="${esc(slide.id)}">
        <span class="status-dot ${status}" title="${status || "空白"}"></span>
        <span class="slide-idx">${String(idx).padStart(2, "0")}</span>
        <span class="slide-name">${esc(slide.title || "未命名页面")}</span>
        <button class="slide-gen" data-action="gen-slide" data-slide-id="${esc(slide.id)}" title="生成此页">生成</button>
      </div>`;
    }).join("");
    return `<div class="section-block">
      <div class="section-head">
        <span class="section-no">${si + 1}</span>
        <span class="section-title">${esc(sec.title)}</span>
        <button class="mini section-gen" data-action="gen-section" data-section-id="${esc(sec.id)}">本节</button>
      </div>
      ${rows}
      <button class="add-slide" data-action="add-slide" data-section-id="${esc(sec.id)}">+ 添加页面</button>
    </div>`;
  }).join("");
  els.outlineTree.innerHTML = html;
}

function themeStyle(tokens) {
  const t = tokens || {};
  return `--bg:${esc(t.bg || "#fff")};--fg:${esc(t.fg || "#14213d")};--primary:${esc(t.primary || "#1f4e79")};--accent:${esc(t.accent || "#e67e22")};--muted:${esc(t.muted || "#667085")};--font:${esc(t.font || "Microsoft YaHei, sans-serif")};`;
}

function renderCanvas() {
  if (!state.deck) {
    els.canvas.innerHTML = "";
    return;
  }
  els.emptyState.classList.add("hidden");
  const cover = renderCover(state.deck);
  const slides = state.deck.slides.map((slide, index) => renderSlideCard(slide, index, { deck: state.deck })).join("");
  els.canvas.innerHTML = cover + slides;
}

function renderCover(deck) {
  const t = deck.tokens || {};
  return `<div class="slide-card cover-card" data-cover="1" style="${themeStyle(t)}">
    <p class="cover-kicker">PRESENTATION</p>
    <h1 contenteditable="true" data-cover-field="title">${esc(deck.title)}</h1>
    <p class="cover-sub" contenteditable="true" data-cover-field="subtitle">${esc(deck.subtitle || "")}</p>
    <p class="cover-meta">MajorAgent Studio · 可编辑样板</p>
  </div>`;
}

function renderSlideCard(slide, index, opts = {}) {
  const sample = !!opts.sample;
  const deck = opts.deck || state.deck;
  const t = opts.tokens || (deck && deck.tokens) || {};
  const selected = !sample && slide.id === state.selectedId;
  const attrs = sample ? "" : ` data-slide-id="${esc(slide.id)}"`;
  return `<div class="slide-card layout-${esc(slide.layout)}${selected ? " selected" : ""}"${attrs} style="${themeStyle(t)}">
    <div class="s-head"><span>${esc(sectionName(slide.section_id))}</span><span>${String(index + 1).padStart(2, "0")}</span></div>
    ${sample ? `<h2 class="s-title">${esc(slide.title)}</h2>` : `<h2 class="s-title" contenteditable="true" data-path="title">${esc(slide.title)}</h2>`}
    <div class="s-body">${bodyHtml(slide, { sample })}</div>
  </div>`;
}

function bodyHtml(slide, opts = {}) {
  const sample = !!opts.sample;
  const c = slide.content || {};
  const e = (value, path) => sample
    ? `<span>${esc(value)}</span>`
    : `<span contenteditable="true" data-path="${esc(path)}">${esc(value)}</span>`;
  const placeholder = `<div class="s-placeholder">点击“生成此页”，或直接双击标题开始写。</div>`;

  if (slide.layout === "two_col") {
    const left = (c.left || []).map((x, i) => `<li>${e(x, `content.left.${i}`)}</li>`).join("");
    const right = (c.right || []).map((x, i) => `<li>${e(x, `content.right.${i}`)}</li>`).join("");
    if (!left && !right) return placeholder;
    return `<div class="s-two-col">
      <div><div class="s-col-head">${e(c.left_head || "现状", "content.left_head")}</div><ul>${left}</ul></div>
      <div><div class="s-col-head">${e(c.right_head || "改进", "content.right_head")}</div><ul>${right}</ul></div>
    </div>`;
  }
  if (slide.layout === "timeline") {
    const items = (c.items || []).map((x, i) => `<div class="s-tl-item"><span class="s-year">${e(x.year || "", `content.items.${i}.year`)}</span><span>${e(x.text || "", `content.items.${i}.text`)}</span></div>`).join("");
    return items ? `<div class="s-timeline">${items}</div>` : placeholder;
  }
  if (slide.layout === "stats") {
    const stats = (c.stats || []).map((x, i) => `<div class="s-stat"><span class="s-num">${e(x.num || "", `content.stats.${i}.num`)}</span><span class="s-label">${e(x.label || "", `content.stats.${i}.label`)}</span></div>`).join("");
    return stats ? `<div class="s-stats">${stats}</div>` : placeholder;
  }
  if (slide.layout === "cards") {
    const cards = (c.cards || []).map((x, i) => `<div class="s-card"><div class="s-card-head">${e(x.head || "", `content.cards.${i}.head`)}</div><div>${e(x.text || "", `content.cards.${i}.text`)}</div></div>`).join("");
    return cards ? `<div class="s-cards">${cards}</div>` : placeholder;
  }
  if (slide.layout === "flow") {
    const parts = [];
    (c.steps || []).forEach((x, i) => {
      if (i) parts.push('<span class="s-arrow">→</span>');
      parts.push(`<span class="s-step">${e(x, `content.steps.${i}`)}</span>`);
    });
    return parts.length ? `<div class="s-flow">${parts.join("")}</div>` : placeholder;
  }
  if (slide.layout === "quote") {
    if (!c.quote) return placeholder;
    return `<blockquote class="s-quote">“${e(c.quote, "content.quote")}”<div class="s-source">—— ${e(c.source || "", "content.source")}</div></blockquote>`;
  }
  if (slide.layout === "table") {
    const headers = (c.headers || []).map((x, i) => `<th>${e(x, `content.headers.${i}`)}</th>`).join("");
    const rows = (c.rows || []).map((row, ri) => `<tr>${row.map((x, ci) => `<td>${e(x, `content.rows.${ri}.${ci}`)}</td>`).join("")}</tr>`).join("");
    if (!headers && !rows) return placeholder;
    return `<table class="s-table"><thead><tr>${headers}</tr></thead><tbody>${rows}</tbody></table>`;
  }
  if (slide.layout === "image_text") {
    const bullets = (c.bullets || []).map((x, i) => `<li>${e(x, `content.bullets.${i}`)}</li>`).join("");
    const query = c.image_query || slide.title || "";
    if (!bullets && !query) return placeholder;
    return `<div class="s-image-text">
      <div class="s-image-copy"><ul class="s-bullets">${bullets}</ul></div>
      <div class="s-image-ph"><span>配图占位</span><small>${e(query, "content.image_query")}</small></div>
    </div>`;
  }
  const bullets = (c.bullets || []).map((x, i) => `<li>${e(x, `content.bullets.${i}`)}</li>`).join("");
  return bullets ? `<ul class="s-bullets">${bullets}</ul>` : placeholder;
}

function renderInspector() {
  const slide = currentSlide();
  if (!slide) {
    els.inspectorEmpty.classList.remove("hidden");
    els.inspectorForm.classList.add("hidden");
    els.selectionInfo.textContent = "未选择页面";
    return;
  }
  els.inspectorEmpty.classList.add("hidden");
  els.inspectorForm.classList.remove("hidden");
  els.editTitle.value = slide.title || "";
  els.editLayout.innerHTML = layoutOptions(slide.layout);
  els.editNotes.value = slide.notes || "";
  els.btnAddBullet.disabled = slide.layout !== "bullets";
  els.btnRemoveBullet.disabled = slide.layout !== "bullets";
  const idx = slideIndex(slide) + 1;
  els.selectionInfo.textContent = `第 ${idx} 页 · ${sectionName(slide.section_id)}`;
}

function updateToolbar() {
  const slide = currentSlide();
  const has = !!slide;
  els.btnGenerateSlide.disabled = !has || state.busy;
  els.btnMoveUp.disabled = !has || state.busy;
  els.btnMoveDown.disabled = !has || state.busy;
  els.btnDeleteSlide.disabled = !has || state.busy;
  els.layoutSelect.disabled = !has || state.busy;
  els.btnGenerateAll.disabled = !state.deck || state.busy;
  els.btnExport.disabled = !state.deck || state.busy;
  els.btnExportPptx.disabled = !state.deck || state.busy;
  els.btnAddSection.disabled = !state.deck || state.busy;
  els.btnUndo.disabled = !state.history.length || state.busy;
  els.btnNew.disabled = state.busy;
  if (has) {
    els.layoutSelect.innerHTML = layoutOptions(slide.layout);
    els.layoutSelect.value = slide.layout;
  }
}

function renderThemes() {
  if (!els.themeGrid) return;
  const deck = state.deck;
  const activeId = deck && deck.theme;
  els.themeGrid.innerHTML = state.themes.map((t) => {
    const active = activeId === t.id;
    return `<div class="theme-card${active ? " active" : ""}" data-theme-id="${esc(t.id)}">
      <div class="swatches">
        <span class="swatch" style="background:${esc(t.bg)}"></span>
        <span class="swatch" style="background:${esc(t.primary)}"></span>
        <span class="swatch" style="background:${esc(t.accent)}"></span>
        <span class="swatch" style="background:${esc(t.fg)}"></span>
      </div>
      <strong>${esc(t.name)}</strong>
      <small>${esc(t.description || "")}</small>
      <button class="preview-link" data-preview="${esc(t.id)}">预览 3 页样板</button>
    </div>`;
  }).join("");
  if (deck) {
    els.themeNote.textContent = deck.theme === "custom"
      ? `当前使用自定义样板：${deck.theme_name || "自定义"}`
      : `当前样板：${deck.theme_name || activeId || "简约白"}`;
  } else {
    els.themeNote.textContent = "";
  }
}

function renderChat() {
  if (!els.chatLog) return;
  const messages = state.chat.map((m) => `<div class="chat-msg ${m.role === "user" ? "user" : "assistant"}">${esc(m.text)}</div>`).join("");
  const thinking = state.chatThinking ? '<div class="chat-msg assistant thinking">正在理解你的指令…</div>' : "";
  els.chatLog.innerHTML = messages + thinking;
  els.chatLog.scrollTop = els.chatLog.scrollHeight;
  els.btnChatSend.disabled = state.chatThinking || state.busy;
}

/* ----------------------------- selection ----------------------------- */
function selectSlide(id) {
  if (!findSlide(id)) return;
  state.selectedId = id;
  $$(".slide-card[data-slide-id]").forEach((card) => card.classList.toggle("selected", card.dataset.slideId === id));
  $$(".slide-row").forEach((row) => row.classList.toggle("active", row.dataset.slideId === id));
  renderInspector();
  updateToolbar();
}

function selectCover() {
  state.selectedId = null;
  $$(".slide-card").forEach((card) => card.classList.remove("selected"));
  $$(".slide-row").forEach((row) => row.classList.remove("active"));
  renderInspector();
  updateToolbar();
}

/* ----------------------------- editing ----------------------------- */
async function saveEditable(el) {
  if (!state.deck) return;
  const coverField = el.dataset.coverField;
  const value = (el.innerText || "").replace(/\s+/g, " ").trim();
  if (coverField) {
    if ((state.deck[coverField] || "") === value) return;
    pushHistory();
    state.deck[coverField] = value;
    try {
      const data = await api(`/api/decks/${state.deck.id}/meta`, {
        method: "PATCH", body: JSON.stringify({ [coverField]: value }),
      });
      state.deck = data.deck;
      els.deckTitle.value = state.deck.title || "";
      renderOutline();
      renderInspector();
      toast("封面已保存");
    } catch (err) {
      toast(err.message || "保存失败");
    }
    return;
  }

  const card = el.closest(".slide-card");
  const path = el.dataset.path;
  if (!card || !path) return;
  const slide = findSlide(card.dataset.slideId);
  if (!slide) return;
  const old = getByPath(slide, path);
  if (String(old == null ? "" : old) === value) return;
  pushHistory();
  setByPath(slide, path, value);
  try {
    const data = await api(`/api/decks/${state.deck.id}/slides/${slide.id}`, {
      method: "PUT", body: JSON.stringify({ slide }),
    });
    state.deck = data.deck;
    renderOutline();
    renderInspector();
    updateToolbar();
    // Do not re-render the canvas: the user's DOM already shows the new text,
    // and re-rendering here would disturb the next click.
  } catch (err) {
    toast(err.message || "保存失败");
    await reloadDeck();
  }
}

async function mutateSlide(mutator) {
  const slide = currentSlide();
  if (!slide || state.busy) return;
  pushHistory();
  mutator(slide);
  try {
    const data = await api(`/api/decks/${state.deck.id}/slides/${slide.id}`, {
      method: "PUT", body: JSON.stringify({ slide }),
    });
    applyDeck(data.deck);
  } catch (err) {
    toast(err.message || "保存失败");
    await reloadDeck();
  }
}

async function changeLayout(layout) {
  const slide = currentSlide();
  if (!slide || state.busy || slide.layout === layout) return;
  pushHistory();
  try {
    const data = await api(`/api/decks/${state.deck.id}/slides/${slide.id}/layout`, {
      method: "POST", body: JSON.stringify({ layout }),
    });
    applyDeck(data.deck);
    toast("已切换版式");
  } catch (err) {
    toast(err.message || "切换失败");
  }
}

async function addBullet() {
  const slide = currentSlide();
  if (!slide || slide.layout !== "bullets") return;
  await mutateSlide((s) => {
    s.content = s.content || {};
    s.content.bullets = s.content.bullets || [];
    s.content.bullets.push("补充一条要点");
  });
}

async function removeBullet() {
  const slide = currentSlide();
  if (!slide || slide.layout !== "bullets") return;
  await mutateSlide((s) => {
    if (s.content && s.content.bullets && s.content.bullets.length) s.content.bullets.pop();
  });
}

async function reloadDeck() {
  if (!state.deck) return;
  try {
    const data = await api(`/api/decks/${state.deck.id}`);
    applyDeck(data.deck);
  } catch (err) {
    toast(err.message || "重新加载失败");
  }
}

/* ----------------------------- generation ----------------------------- */
async function generate(target) {
  if (!state.deck || state.busy) return;
  pushHistory();
  setBusy(true);
  showProgress(0, 1, "准备生成…");
  try {
    const res = await fetch(`/api/decks/${state.deck.id}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || `生成失败 (${res.status})`);
    }
    if (!res.body) throw new Error("当前浏览器不支持流式读取");
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let generated = 0;
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let idx;
      while ((idx = buffer.indexOf("\n\n")) >= 0) {
        const raw = buffer.slice(0, idx);
        buffer = buffer.slice(idx + 2);
        let event = "message";
        const dataLines = [];
        raw.split("\n").forEach((line) => {
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
        });
        if (!dataLines.length) continue;
        let data;
        try { data = JSON.parse(dataLines.join("\n")); } catch (_) { continue; }
        if (event === "start") {
          showProgress(0, data.total || 0, `准备生成 ${data.total} 页`);
        } else if (event === "progress") {
          const s = findSlide(data.slide_id);
          if (s) { s.status = "generating"; renderOutline(); }
          showProgress((data.index || 1) - 1, data.total || 1,
            `正在生成 ${data.index}/${data.total}：${data.title || ""}`);
        } else if (event === "slide") {
          const s = findSlide(data.slide.id);
          if (s) Object.assign(s, data.slide);
          generated++;
          renderAll();
          showProgress(data.done || generated, data.total || 1,
            `已完成 ${data.done || generated}/${data.total || 1}`);
        } else if (event === "error") {
          toast(data.message || "某一页生成失败");
        } else if (event === "done") {
          generated = data.generated != null ? data.generated : generated;
          if (!generated && data.message) toast(data.message);
        }
      }
    }
    await reloadDeck();
    showProgress(1, 1, "生成完成");
    toast(generated ? `已生成 ${generated} 页` : "没有待生成的页面");
  } catch (err) {
    toast(err.message || "生成失败");
  } finally {
    setBusy(false);
    setTimeout(() => els.progress.classList.add("hidden"), 900);
  }
}

function showProgress(done, total, text) {
  els.progress.classList.remove("hidden");
  const pct = total > 0 ? Math.max(0, Math.min(100, (done / total) * 100)) : 8;
  els.progressBar.style.width = `${pct}%`;
  els.progressText.textContent = text || "";
}

/* ----------------------------- themes ----------------------------- */
async function applyTheme(themeId) {
  if (!state.deck || state.busy) return;
  pushHistory();
  try {
    const data = await api(`/api/decks/${state.deck.id}/theme`, {
      method: "POST", body: JSON.stringify({ theme_id: themeId }),
    });
    applyDeck(data.deck);
    toast("样板已应用");
  } catch (err) {
    toast(err.message || "应用样板失败");
  }
}

async function applyThemeObject(theme) {
  if (!state.deck || state.busy) return;
  pushHistory();
  try {
    const data = await api(`/api/decks/${state.deck.id}/theme`, {
      method: "POST", body: JSON.stringify({ theme }),
    });
    applyDeck(data.deck);
    toast(`已应用样板：${theme.name || "自定义"}`);
  } catch (err) {
    toast(err.message || "应用样板失败");
  }
}

async function openSample(themeId) {
  try {
    const data = await api(`/api/templates/${themeId}/sample`);
    const theme = data.theme;
    state.sample = { theme, slides: data.slides };
    const cards = data.slides.map((s, i) =>
      renderSlideCard(s, i, { sample: true, deck: { tokens: theme } })).join("");
    openModal(`
      <button class="modal-close" data-close>×</button>
      <h2>${esc(theme.name)}</h2>
      <p class="sub">${esc(theme.description || "")} · 3 页样板预览</p>
      <div class="sample-deck">${cards}</div>
      <div class="modal-actions">
        <button class="ghost" data-close>取消</button>
        <button class="primary" id="btnApplySample">套用此样板</button>
      </div>`);
    $("#btnApplySample", els.modalCard).addEventListener("click", async () => {
      closeModal();
      await applyTheme(themeId);
    });
  } catch (err) {
    toast(err.message || "加载样板失败");
  }
}

/* ----------------------------- chat ----------------------------- */
async function sendChat() {
  const text = (els.chatInput.value || "").trim();
  if (!text || state.chatThinking || state.busy) return;
  const slide = currentSlide();
  if (!slide) { toast("请先在左侧或画布上选中一页"); return; }
  els.chatInput.value = "";
  state.chat.push({ role: "user", text });
  state.chatThinking = true;
  renderChat();
  pushHistory();
  try {
    const data = await api(`/api/decks/${state.deck.id}/slides/${slide.id}/nl-edit`, {
      method: "POST", body: JSON.stringify({ instruction: text }),
    });
    state.chatThinking = false;
    state.chat.push({ role: "assistant", text: data.message || "已更新当前页。" });
    applyDeck(data.deck);
    if (data.theme) toast("已切换全局样板");
  } catch (err) {
    state.chatThinking = false;
    state.chat.push({ role: "assistant", text: err.message || "修改失败，请换一种说法。" });
    renderChat();
  }
}

/* ----------------------------- modal ----------------------------- */
function openModal(html) {
  els.modalCard.innerHTML = html;
  els.modal.classList.remove("hidden");
}
function closeModal() {
  els.modal.classList.add("hidden");
  els.modalCard.innerHTML = "";
}

function openNewModal() {
  if (state.busy) return;
  const themes = state.themes.length ? state.themes : [
    { id: "white", name: "简约白" },
    { id: "night", name: "深色科技" },
    { id: "sky", name: "清爽蓝" },
  ];
  const themeOptions = themes.map((t) =>
    `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join("");
  openModal(`
    <button class="modal-close" data-close>×</button>
    <h2>新建演示文稿</h2>
    <p class="sub">先出大框架：只生成章节与页面标题，正文留空；之后可逐节或逐页生成，也可以直接手写。</p>
    <form id="newDeckForm">
      <label class="field">主题 / 需求
        <textarea id="newReq" rows="4" placeholder="例如：给大一学生讲人工智能发展史，6 节，偏故事化"></textarea>
      </label>
      <div class="form-row">
        <label class="field">章节数
          <select id="newSections">
            <option value="4">4 节</option>
            <option value="5" selected>5 节</option>
            <option value="6">6 节</option>
          </select>
        </label>
        <label class="field">初始样板
          <select id="newTheme">${themeOptions}</select>
        </label>
      </div>
      <div class="chips">
        <button type="button" class="chip" data-example="人工智能发展史">人工智能发展史</button>
        <button type="button" class="chip" data-example="气候变化与低碳生活">气候变化</button>
        <button type="button" class="chip" data-example="毕业论文答辩：图神经网络">图神经网络答辩</button>
      </div>
      <div class="modal-actions">
        <button type="button" class="ghost" data-close>取消</button>
        <button type="submit" class="primary" id="btnCreateDeck">生成大框架</button>
      </div>
    </form>`);

  $$("[data-example]", els.modalCard).forEach((chip) => {
    chip.addEventListener("click", () => {
      const req = $("#newReq", els.modalCard);
      req.value = chip.dataset.example;
      req.focus();
    });
  });

  $("#newDeckForm", els.modalCard).addEventListener("submit", async (e) => {
    e.preventDefault();
    const requirement = ($("#newReq", els.modalCard).value || "").trim();
    if (!requirement) { toast("请先输入主题或需求"); return; }
    const n = Number($("#newSections", els.modalCard).value || 5);
    const theme = $("#newTheme", els.modalCard).value || "white";
    const btn = $("#btnCreateDeck", els.modalCard);
    btn.disabled = true;
    btn.textContent = "正在生成大框架…";
    try {
      const data = await api("/api/decks", {
        method: "POST", body: JSON.stringify({ requirement, sections: n, theme }),
      });
      closeModal();
      applyDeck(data.deck);
      toast(data.deck.mode === "offline" ? "已生成框架（离线兜底）" : "已生成大框架");
    } catch (err) {
      toast(err.message || "创建失败");
      btn.disabled = false;
      btn.textContent = "生成大框架";
    }
  });
}

async function exportPptx() {
  if (!state.deck || state.busy) return;
  state.busy = true;
  updateToolbar();
  try {
    const res = await fetch(`/api/decks/${state.deck.id}/export.pptx`);
    if (!res.ok) {
      let message = `导出失败 (${res.status})`;
      try {
        const data = await res.json();
        if (data.error) message = data.error;
      } catch (err) {
        // keep the HTTP status as the fallback message
      }
      throw new Error(message);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const safeTitle = (state.deck.title || "演示文稿")
      .replace(/[\\/:*?"<>|]+/g, "_")
      .slice(0, 40) || "演示文稿";
    link.href = url;
    link.download = `${safeTitle}.pptx`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast("PPTX 已导出");
  } catch (err) {
    toast(err.message || "PPTX 导出失败");
  } finally {
    state.busy = false;
    updateToolbar();
  }
}

/* ----------------------------- events ----------------------------- */
function bindStaticEvents() {
  els.btnStart.addEventListener("click", openNewModal);
  els.btnNew.addEventListener("click", openNewModal);
  els.btnGenerateAll.addEventListener("click", () => generate("all"));
  els.btnExport.addEventListener("click", () => {
    if (state.deck) window.location.href = `/api/decks/${state.deck.id}/export`;
  });
  els.btnExportPptx.addEventListener("click", exportPptx);
  els.btnUndo.addEventListener("click", undo);
  els.btnAddSection.addEventListener("click", addSection);

  els.btnGenerateSlide.addEventListener("click", () => {
    const s = currentSlide();
    if (s) generate(`slide:${s.id}`);
  });
  els.btnDeleteSlide.addEventListener("click", deleteSlide);
  els.btnMoveUp.addEventListener("click", () => moveSlide("up"));
  els.btnMoveDown.addEventListener("click", () => moveSlide("down"));
  els.layoutSelect.addEventListener("change", (e) => changeLayout(e.target.value));
  els.editLayout.addEventListener("change", (e) => changeLayout(e.target.value));
  els.editTitle.addEventListener("change", () => {
    const s = currentSlide();
    if (!s) return;
    const v = els.editTitle.value.trim().slice(0, 80);
    if (v && v !== s.title) mutateSlide((slide) => { slide.title = v; });
  });
  els.editNotes.addEventListener("blur", () => {
    const s = currentSlide();
    if (!s) return;
    const v = els.editNotes.value.trim();
    if (v !== (s.notes || "")) mutateSlide((slide) => { slide.notes = v; });
  });
  els.btnAddBullet.addEventListener("click", addBullet);
  els.btnRemoveBullet.addEventListener("click", removeBullet);

  els.deckTitle.addEventListener("change", async () => {
    if (!state.deck) return;
    const title = els.deckTitle.value.trim();
    if (!title || title === state.deck.title) return;
    pushHistory();
    try {
      const data = await api(`/api/decks/${state.deck.id}/meta`, {
        method: "PATCH", body: JSON.stringify({ title }),
      });
      state.deck = data.deck;
      renderOutline();
      renderCanvas();
      toast("标题已更新");
    } catch (err) { toast(err.message || "更新失败"); }
  });

  els.outlineTree.addEventListener("click", async (e) => {
    const action = e.target.closest("[data-action]");
    if (action) {
      e.stopPropagation();
      if (action.dataset.action === "gen-slide") generate(`slide:${action.dataset.slideId}`);
      else if (action.dataset.action === "gen-section") generate(`section:${action.dataset.sectionId}`);
      else if (action.dataset.action === "add-slide") await addSlide(action.dataset.sectionId);
      return;
    }
    const row = e.target.closest(".slide-row[data-slide-id]");
    if (row) selectSlide(row.dataset.slideId);
  });

  els.canvas.addEventListener("click", (e) => {
    if (e.target.closest("[data-cover]")) { selectCover(); return; }
    const card = e.target.closest(".slide-card[data-slide-id]");
    if (card && card.dataset.slideId !== state.selectedId) selectSlide(card.dataset.slideId);
  });
  els.canvas.addEventListener("focusout", (e) => {
    const el = e.target.closest("[contenteditable='true']");
    if (el) saveEditable(el);
  });
  els.canvas.addEventListener("keydown", (e) => {
    if (!e.target.matches("[contenteditable='true']")) return;
    if (e.key === "Enter") { e.preventDefault(); e.target.blur(); }
    if (e.key === "Escape") e.target.blur();
  });

  $$(".tab").forEach((tab) => {
    tab.addEventListener("click", () => switchTab(tab.dataset.tab));
  });

  els.themeGrid.addEventListener("click", (e) => {
    const preview = e.target.closest("[data-preview]");
    if (preview) { e.stopPropagation(); openSample(preview.dataset.preview); return; }
    const card = e.target.closest("[data-theme-id]");
    if (card) applyTheme(card.dataset.themeId);
  });

  els.btnThemePrompt.addEventListener("click", async () => {
    const prompt = (els.themePrompt.value || "").trim();
    if (!prompt) { toast("请先描述你想要的风格"); return; }
    els.btnThemePrompt.disabled = true;
    els.btnThemePrompt.textContent = "生成中…";
    try {
      const data = await api("/api/templates/from-prompt", {
        method: "POST", body: JSON.stringify({ prompt }),
      });
      await applyThemeObject(data.theme);
      els.themePrompt.value = "";
    } catch (err) {
      toast(err.message || "生成样板失败");
    } finally {
      els.btnThemePrompt.disabled = false;
      els.btnThemePrompt.textContent = "生成样板";
    }
  });

  els.btnChatSend.addEventListener("click", sendChat);
  els.chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); sendChat(); }
  });
  $$("[data-chat]").forEach((chip) => {
    chip.addEventListener("click", () => {
      els.chatInput.value = chip.dataset.chat;
      sendChat();
    });
  });

  els.modal.addEventListener("click", (e) => {
    if (e.target === els.modal || e.target.closest("[data-close]")) closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !els.modal.classList.contains("hidden")) closeModal();
    const typing = e.target && (["INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName) || e.target.isContentEditable);
    if (!typing && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
      e.preventDefault();
      undo();
    }
  });
}

function switchTab(name) {
  state.activeTab = name;
  $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  ["content", "theme", "chat"].forEach((key) => {
    const el = document.getElementById(`tab-${key}`);
    if (el) el.classList.toggle("hidden", key !== name);
  });
}

async function addSlide(sectionId) {
  if (!state.deck || state.busy) return;
  pushHistory();
  try {
    const data = await api(`/api/decks/${state.deck.id}/slides`, {
      method: "POST", body: JSON.stringify({ section_id: sectionId }),
    });
    state.deck = data.deck;
    state.selectedId = data.slide.id;
    renderAll();
    toast("已添加空白页");
  } catch (err) { toast(err.message || "添加失败"); }
}

async function addSection() {
  if (!state.deck || state.busy) return;
  const title = (window.prompt("新章节标题", "新章节") || "").trim();
  if (!title) return;
  pushHistory();
  try {
    const data = await api(`/api/decks/${state.deck.id}/sections`, {
      method: "POST", body: JSON.stringify({ title }),
    });
    state.deck = data.deck;
    state.selectedId = data.slide.id;
    renderAll();
    toast("已添加章节");
  } catch (err) { toast(err.message || "添加失败"); }
}

async function deleteSlide() {
  const slide = currentSlide();
  if (!slide || state.busy) return;
  if (!window.confirm(`删除「${slide.title}」？`)) return;
  const all = state.deck.slides;
  const idx = all.findIndex((s) => s.id === slide.id);
  pushHistory();
  try {
    const data = await api(`/api/decks/${state.deck.id}/slides/${slide.id}`, { method: "DELETE" });
    state.deck = data.deck;
    const next = state.deck.slides[Math.min(idx, state.deck.slides.length - 1)];
    state.selectedId = next ? next.id : null;
    renderAll();
    toast("已删除");
  } catch (err) { toast(err.message || "删除失败"); }
}

async function moveSlide(direction) {
  const slide = currentSlide();
  if (!slide || state.busy) return;
  pushHistory();
  try {
    const data = await api(`/api/decks/${state.deck.id}/slides/${slide.id}/move`, {
      method: "POST", body: JSON.stringify({ direction }),
    });
    state.deck = data.deck;
    renderAll();
  } catch (err) { toast(err.message || "移动失败"); }
}

async function undo() {
  if (!state.deck || !state.history.length || state.busy) return;
  try {
    const prev = state.history.pop();
    const data = await api(`/api/decks/${state.deck.id}`, {
      method: "PUT", body: JSON.stringify({ deck: prev }),
    });
    applyDeck(data.deck);
    toast("已撤销");
  } catch (err) { toast(err.message || "撤销失败"); }
}
