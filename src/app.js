import { CARDS, CARD_BY_ID, CRYSTALS } from "./data/cards.js";
import { CARD_TEXT } from "./data/card-text.js";
import { classify, cryptoSeed, mulberry32, SPREADS } from "./data/spreads.js";

// Asset URLs are resolved from this module, not from the page URL, so the site
// works whether index.html sits in the repo root (GitHub Pages) or in src/.
const ASSET_BASE = new URL("./assets/", import.meta.url).href;

// The book text is the reading layer; missing entries keep the short fallback.
for (const card of CARDS) {
  const text = CARD_TEXT[card.id];
  if (text?.upright) card.upright = text.upright;
  if (text?.reversed) card.reversed = text.reversed;
}

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

const stage = $("#stage");
const canvas = $("#canvas");
const views = {
  opening: $("#view-opening"),
  table: $("#view-table"),
  reading: $("#view-reading"),
  reference: $("#view-reference"),
};

const els = {
  enter: $("#enter"),
  deck: $("#deck"),
  shuffle: $("#shuffle"),
  fan: $("#fan"),
  fanClose: $("#fan-close"),
  cards: $("#cards"),
  plate: $("#plate"),
  plateStones: $("#plate-stones"),
  placedStones: $("#placed-stones"),
  ghosts: $("#ghosts"),
  status: $("#status"),
  statusText: $("#status-text"),
  draw: $("#draw"),
  reset: $("#reset"),
  flip: $("#flip"),
  reveal: $("#reveal"),
  sound: $("#sound"),
  reference: $("#reference"),
  candidates: $("#spread-candidates"),
  refBack: $("#ref-back"),
  refCount: $("#ref-count"),
  referenceList: $("#reference-list"),
  referenceLayout: $("#reference-layout"),
  referenceTitle: $("#reference-title"),
  referenceDesc: $("#reference-desc"),
  crystalName: $("#crystal-name"),
  crystalDot: $("#crystal-dot"),
  crystalStatus: $("#crystal-status"),
  toast: $("#toast"),
  stoneTip: $("#stone-tip"),
  back: $("#back"),
  again: $("#again"),
  readingSeed: $("#reading-seed"),
  readingSpread: $("#reading-spread"),
  readingCards: $("#reading-cards"),
  readingPanel: $("#reading-panel"),
};

const AUTO_POS = {
  1: [[700, 640]],
  2: [[818, 604], [1102, 604]],
  3: [[960, 470], [800, 700], [1120, 700]],
  4: [[780, 450], [1140, 450], [780, 750], [1140, 750]],
  5: [[960, 600], [760, 600], [1160, 600], [960, 400], [960, 800]],
  6: [[720, 528], [960, 528], [1200, 528], [720, 792], [960, 792], [1200, 792]],
  7: [[960, 500], [800, 552], [1120, 552], [742, 650], [1178, 650], [900, 718], [1020, 718]],
  8: [[960, 480], [780, 480], [1140, 480], [780, 700], [1140, 700], [960, 700], [640, 590], [1280, 590]],
  9: [[960, 470], [800, 500], [1120, 500], [700, 640], [960, 600], [1220, 640], [760, 790], [960, 800], [1160, 790]],
  10: [[960, 560], [1028, 560], [900, 710], [720, 560], [960, 400], [1200, 560], [1430, 800], [1430, 670], [1430, 540], [1430, 410]],
};

const PLATE_STONES = {
  clear:            { file: 1,  x: 14, y: 22, w: 19, h: 24 },
  "smoky-quartz":   { file: 2,  x: 26, y: 34, w: 12, h: 15 },
  "green-fluorite": { file: 3,  x: 37, y: 40, w: 13, h: 15 },
  amethyst:         { file: 4,  x: 12, y: 47, w: 17, h: 23 },
  "silver-obsidian":{ file: 5,  x: 26, y: 53, w: 17, h: 21 },
  peridot:          { file: 6,  x: 15, y: 66, w: 13, h: 16 },
  "yellow-fluorite":{ file: 7,  x: 26, y: 72, w: 11, h: 14 },
  obsidian:         { file: 8,  x: 37, y: 65, w: 17, h: 20 },
  garnet:           { file: 9,  x: 38, y: 81, w: 9,  h: 11 },
  "blue-calcite":   { file: 10, x: 47, y: 79, w: 13, h: 15 },
};

const PLATE_HOME = { x: 1300, y: 209 };
const PLATE_SIZE = { w: 620, h: 550 };
const PLATE_PARK_X = 1920 - PLATE_SIZE.w / 2;

const state = {
  view: "opening",
  deck: [],
  cards: [],
  crystal: null,
  activeStone: null,
  crystals: [],
  placedStones: [],
  seed: 0,
  rng: Math.random,
  fanOpen: false,
  fanClosing: false,
  fanCloseToken: 0,
  plate: { x: PLATE_HOME.x, y: PLATE_HOME.y },
  plateDrag: null,
  parkTimer: 0,
  recognition: null,
  preferredSpread: null,
  referenceId: "single",
  userMoved: false,
  drag: null,
  stoneDrag: null,
  fanDrag: null,
  flipping: false,
  raf: 0,
  toastTimer: 0,
  audio: null,
  soundOn: false,
};

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

/* ------------------------------------------------------------------ sizing */
function fit() {
  const w = stage.clientWidth;
  canvas.style.setProperty("--scale", String(w / 1920));
}
new ResizeObserver(fit).observe(stage);
window.addEventListener("resize", fit);

/* ------------------------------------------------------------------- views */
function setView(name) {
  state.view = name;
  for (const [key, el] of Object.entries(views)) {
    el.classList.toggle("is-active", key === name);
    el.setAttribute("aria-hidden", key === name ? "false" : "true");
  }
  if (name === "reading") {
    els.readingPanel.scrollTop = 0;
    setTimeout(() => els.back.focus(), 80);
  }
  if (name === "reference") {
    setTimeout(() => els.refBack.focus(), 80);
  }
  if (name === "table" && state.cards.length) {
    els.ghosts.classList.remove("is-clearing");
  }
  if (name === "table") {
    views.table.classList.remove("is-reading", "is-reading-done");
    $$(".card", els.cards).forEach((el) => el.getAnimations().forEach((a) => a.cancel()));
  }
}

/* -------------------------------------------------------------------- deck */
function shuffle(arr, rng) {
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

function initDeck() {
  state.seed = cryptoSeed() >>> 0;
  state.rng = mulberry32(state.seed);
  state.deck = shuffle(CARDS.map((c) => c.id), state.rng);
  state.cards = [];
  state.userMoved = false;
  state.recognition = null;
  state.preferredSpread = null;
  state.fanOpen = false;
  state.fanClosing = false;
  state.fanCloseToken += 1;
  state.fanDrag = null;
  state.drag = null;
  views.table.classList.remove("is-fan-open", "is-fan-closing", "has-cards");
  els.fan.classList.remove("is-open", "is-closing", "is-leaving");
  els.cards.innerHTML = "";
  els.ghosts.innerHTML = "";
  els.ghosts.classList.remove("is-clearing");
  els.candidates.innerHTML = "";
  els.candidates.classList.remove("is-visible");
  els.fan.innerHTML = "";
  els.fan.classList.remove("is-open");
  els.fan.setAttribute("aria-hidden", "true");
  els.deck.classList.remove("is-dim", "is-blocked", "is-stowed");
  els.shuffle.classList.remove("is-hidden");
  els.flip.disabled = true;
  els.flip.textContent = "翻牌";
  els.reveal.disabled = true;
  els.reveal.textContent = "解读";
  state.flipping = false;
  setStatus("等待第一张牌", "");
}

function drawCard(specificId = null, opts = {}) {
  if (state.fanClosing) return;
  if (state.cards.length >= 10) {
    toast("最多十张。先把位置摆好，再看。");
    return;
  }
  if (!state.deck.length) {
    toast("牌已经抽完了。重置后再来。");
    return;
  }
  let id = specificId;
  if (id) {
    const idx = state.deck.indexOf(id);
    if (idx < 0) return;
    state.deck.splice(idx, 1);
  } else {
    id = state.deck.shift();
  }
  const data = CARD_BY_ID.get(id);
  if (!data) return;

  const reversed = state.rng() < 0.5;
  const total = state.cards.length + 1;
  const n = state.cards.length;

  if (opts.x != null && opts.y != null) {
    state.userMoved = true;
    const card = {
      id,
      reversed,
      x: clamp(opts.x, 258, 1662),
      y: clamp(opts.y, 260, 836),
    };
    state.cards.push(card);
    createCard(card);
  } else if (!state.userMoved) {
    const positions = AUTO_POS[total] || AUTO_POS[7];
    const all = [...state.cards, { id, reversed, x: 0, y: 0 }];
    all.forEach((c, i) => {
      const p = positions[i] || positions[positions.length - 1];
      const target = state.cards[i];
      if (target) {
        target.x = p[0] + jitterFor(i, total);
        target.y = p[1] + jitterFor(i + 3, total);
        target.el.style.left = `${target.x}px`;
        target.el.style.top = `${target.y}px`;
      }
    });
    const p = positions[n];
    const card = {
      id, reversed,
      x: p[0] + jitterFor(n, total),
      y: p[1] + jitterFor(n + 3, total),
    };
    state.cards.push(card);
    createCard(card);
  } else {
    const p = freeSpot(total);
    const card = { id, reversed, x: p[0], y: p[1] };
    state.cards.push(card);
    createCard(card);
  }

  els.flip.disabled = false;
  els.flip.textContent = "翻牌";
  els.reveal.disabled = false;
  els.reveal.textContent = "解读";
  views.table.classList.toggle("has-cards", state.cards.length > 0);
  updateRecognition();

  if (state.fanOpen) {
    toast(`第 ${state.cards.length} 张 · 牌堆还开着，继续拖，或收牌`);
    renderFan();
  } else {
    toast(state.cards.length === 1
      ? "第 1 张 · 可拖动，或点「洗牌」继续"
      : `第 ${state.cards.length} 张 · 已放在桌上`);
  }
}

function jitterFor(i, total) {
  return Math.sin((i + 1) * 1.7 + total) * 8;
}

function freeSpot(total) {
  const base = AUTO_POS[total] || AUTO_POS[7];
  const p = base[base.length - 1];
  return [p[0] + (total % 3 - 1) * 34, p[1] + (total % 2 ? 24 : -16)];
}

function createCard(card) {
  const el = document.createElement("div");
  el.className = `card${card.reversed ? " reversed" : ""} is-dealing`;
  el.dataset.id = card.id;
  el.style.left = `${card.x}px`;
  el.style.top = `${card.y}px`;
  el.tabIndex = 0;
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", "一张未翻开的塔罗牌，可拖动");
  el.innerHTML = `
    <div class="card-inner">
      <div class="face back"></div>
      <div class="face front"></div>
    </div>`;
  const front = $(".front", el);
  front.style.backgroundImage = `url("${ASSET_BASE}cards/${card.id}.webp")`;
  card.el = el;
  els.cards.appendChild(el);
  el.addEventListener("pointerdown", (e) => startDrag(e, card));
  el.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      el.classList.toggle("face-up");
      els.reveal.textContent = "再看解读";
    }
  });
  window.setTimeout(() => el.classList.remove("is-dealing"), 560);
}

/* -------------------------------------------------------------------- drag */
function startDrag(e, card) {
  if (e.button !== 0) return;
  e.preventDefault();
  const rect = canvas.getBoundingClientRect();
  const scale = rect.width / 1920;
  const sx = e.clientX, sy = e.clientY;
  const cx = card.x, cy = card.y;
  const el = card.el;
  let moved = false;
  state.drag = { card, el };
  el.classList.add("is-dragging");
  try { el.setPointerCapture(e.pointerId); } catch (_) {}

  const move = (ev) => {
    const dx = (ev.clientX - sx) / scale;
    const dy = (ev.clientY - sy) / scale;
    if (!moved && Math.hypot(dx, dy) < 3) return;
    moved = true;
    card.x = clamp(cx + dx, 90, 1830);
    card.y = clamp(cy + dy, 170, 1000);
    el.style.left = `${card.x}px`;
    el.style.top = `${card.y}px`;
    positionGhosts();
  };
  const up = () => {
    window.removeEventListener("pointermove", move);
    el.classList.remove("is-dragging");
    state.drag = null;
    if (moved) {
      state.userMoved = true;
      updateRecognition();
    }
  };
  window.addEventListener("pointermove", move);
  window.addEventListener("pointerup", up, { once: true });
  window.addEventListener("pointercancel", up, { once: true });
}

/* ------------------------------------------------------------- recognition */
function setStatus(text, cls) {
  els.statusText.textContent = text;
  els.status.classList.remove("is-auto", "is-soft", "is-free");
  if (cls) els.status.classList.add(cls);
}

function updateRecognition() {
  els.ghosts.innerHTML = "";
  const n = state.cards.length;
  if (!n) {
    state.recognition = null;
    state.preferredSpread = null;
    els.candidates.innerHTML = "";
    els.candidates.classList.remove("is-visible");
    setStatus("等待第一张牌", "");
    return;
  }
  const points = state.cards.map((c) => [c.x / 1080, c.y / 1080]);
  let res = classify(points, state.preferredSpread);
  if (state.preferredSpread && !res.candidates.some((s) => s.id === state.preferredSpread)) {
    state.preferredSpread = null;
    res = classify(points);
  }
  state.recognition = res;
  if (!res) return;

  if (res.band === "auto") {
    setStatus(`辨认：${res.name} · ${Math.round(res.confidence * 100)}%`, "is-auto");
  } else if (res.band === "soft") {
    setStatus(`像是${res.name} · ${Math.round(res.confidence * 100)}%，可继续调整`, "is-soft");
  } else {
    setStatus("自由牌阵 · 位置还没有形成熟悉形状", "is-free");
  }

  renderCandidates(res);
  if (res.band === "free") return;
  state.cards.forEach((card, i) => {
    const label = res.labels[i];
    if (!label) return;
    const g = document.createElement("div");
    g.className = `ghost${res.band === "soft" ? " soft" : ""}`;
    g.dataset.i = String(i);
    g.innerHTML = `<span>${label}</span>`;
    g.style.left = `${card.x}px`;
    g.style.top = `${card.y - 128}px`;
    els.ghosts.appendChild(g);
  });
}

function renderCandidates(res) {
  els.candidates.innerHTML = "";
  els.candidates.classList.remove("is-hiding");
  if (!res || res.band === "free" || res.candidates.length < 2) {
    els.candidates.classList.remove("is-visible");
    return;
  }
  res.candidates.forEach((s) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `spread-choice${s.id === res.id ? " is-selected" : ""}`;
    b.textContent = s.name;
    b.addEventListener("click", () => {
      if (state.preferredSpread === s.id) return;
      state.preferredSpread = s.id;
      $$(".spread-choice", els.candidates).forEach((x) => x.classList.toggle("is-selected", x === b));
      els.ghosts.classList.add("is-switching");
      window.clearTimeout(state.candidateTimer);
      state.candidateTimer = window.setTimeout(() => {
        updateRecognition();
        els.ghosts.classList.remove("is-switching");
      }, 360);
    });
    els.candidates.appendChild(b);
  });
  els.candidates.classList.add("is-visible");
}

function positionGhosts() {
  $$(".ghost", els.ghosts).forEach((g) => {
    const card = state.cards[Number(g.dataset.i)];
    if (!card) return;
    g.style.left = `${card.x}px`;
    g.style.top = `${card.y - 128}px`;
  });
}

/* --------------------------------------------------------------------- fan */
function renderFan() {
  if (!state.fanOpen) return;
  els.fan.innerHTML = "";
  const n = state.deck.length;
  if (!n) {
    closeFan();
    toast("牌堆空了。");
    return;
  }
  state.deck.forEach((id, i) => {
    const a = n > 1 ? -46 + (92 * i) / (n - 1) : 0;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "fan-card";
    b.dataset.id = id;
    b.style.setProperty("--a", `${a.toFixed(3)}deg`);
    b.style.zIndex = String(i + 1);
    b.style.transitionDelay = `${Math.min(i * 3, 220)}ms`;
    b.setAttribute("aria-label", `从牌堆拖出第 ${i + 1} 张牌`);
    b.addEventListener("pointerdown", (e) => startFanDrag(e, id, b));
    els.fan.appendChild(b);
  });
  requestAnimationFrame(() => els.fan.classList.add("is-open"));
}

function openFan() {
  if (state.fanClosing) return;
  if (!state.deck.length) {
    toast("牌已经抽完了。重置后再来。");
    return;
  }
  state.fanOpen = true;
  views.table.classList.add("is-fan-open");
  els.fan.setAttribute("aria-hidden", "false");
  els.deck.classList.add("is-dim");
  els.shuffle.classList.add("is-hidden");
  renderFan();
  setStatus(`展牌 · 按住一张拖到桌面`, "");
}

function collectTableCards(duration = 620) {
  const cards = $$(".card", els.cards);
  if (!cards.length) return;
  els.ghosts.classList.add("is-clearing");
  setStatus("正在收牌…", "");
  const rect = canvas.getBoundingClientRect();
  const scale = rect.width / 1920 || 1;
  cards.forEach((el, i) => {
    const r = el.getBoundingClientRect();
    const cx = (r.left + r.width / 2 - rect.left) / scale;
    const cy = (r.top + r.height / 2 - rect.top) / scale;
    const dx = 960 - cx;
    const dy = 650 - cy;
    el.style.transition = "transform .62s cubic-bezier(.4, 0, .2, 1), opacity .55s ease";
    el.style.transitionDelay = `${i * 32}ms`;
    el.classList.add("is-collecting");
    window.requestAnimationFrame(() => {
      el.style.transform = `translate(${dx}px, ${dy}px) scale(.18) rotate(-4deg)`;
      el.style.opacity = "0";
    });
  });
}

function closeFan(opts = {}) {
  if (!state.fanOpen || state.fanClosing) return;
  const stow = Boolean(opts.stow);
  const keepDeck = Boolean(opts.keepDeck);
  const quick = Boolean(opts.quick);
  const hasCards = state.cards.length > 0;
  if (stow && hasCards) collectTableCards();
  state.fanOpen = false;
  state.fanClosing = true;
  state.fanDrag = null;
  const token = ++state.fanCloseToken;

  views.table.classList.add("is-fan-closing");
  els.fan.classList.add("is-closing");
  els.fan.classList.toggle("is-stowing", stow);
  const fanCards = $$(".fan-card", els.fan);
  const rect = canvas.getBoundingClientRect();
  const scale = rect.width / 1920 || 1;
  const stackX = 960;
  const stackY = stow ? 660 : 700;
  fanCards.forEach((el, i) => {
    const r = el.getBoundingClientRect();
    const cx = (r.left + r.width / 2 - rect.left) / scale;
    const cy = (r.top + r.height / 2 - rect.top) / scale;
    el.style.setProperty("--sx", `${stackX - cx}px`);
    el.style.setProperty("--sy", `${stackY - cy}px`);
    // Sweep from the right edge of the fan toward the left.
    el.style.transitionDelay = `${Math.max(0, fanCards.length - 1 - i) * (quick ? 1.8 : 2.6)}ms`;
  });

  window.setTimeout(() => {
    if (token === state.fanCloseToken) els.fan.classList.add("is-leaving");
  }, quick ? 520 : stow ? 850 : 760);

  window.setTimeout(() => {
    if (token !== state.fanCloseToken) return;
    els.fan.classList.remove("is-open", "is-closing", "is-leaving", "is-stowing");
    els.fan.setAttribute("aria-hidden", "true");
    els.fan.innerHTML = "";
    views.table.classList.remove("is-fan-open", "is-fan-closing");
    els.deck.classList.remove("is-dim");
    state.fanClosing = false;
    if (opts.after) {
      opts.after();
      return;
    }
    if (hasCards && !keepDeck) {
      // Once cards are on the cloth, the deck has been put away.
      els.deck.classList.add("is-stowed");
      els.shuffle.classList.add("is-hidden");
      setStatus("牌堆已收起 · 可继续点「洗牌」", "");
    } else {
      els.deck.classList.remove("is-stowed");
      els.shuffle.classList.remove("is-hidden");
      setStatus(hasCards ? "可继续拖牌，或点「解读」" : "等待第一张牌", "");
      if (!hasCards) {
        els.deck.classList.add("is-appearing");
        window.setTimeout(() => els.deck.classList.remove("is-appearing"), 760);
      }
    }
    toast(stow ? "牌堆已叠好。" : "牌堆已收起。");
  }, quick ? 950 : stow ? 1600 : 1450);
}

function fanPoint(e) {
  const rect = canvas.getBoundingClientRect();
  const s = rect.width / 1920;
  return {
    x: (e.clientX - rect.left) / s,
    y: (e.clientY - rect.top) / s,
  };
}

function startFanDrag(e, id, el) {
  if (e.button !== 0) return;
  e.preventDefault();
  e.stopPropagation();
  if (state.cards.length >= 10) {
    toast("最多十张。先把位置摆好。");
    return;
  }

  const start = fanPoint(e);
  let moved = false;
  let ghost = null;
  state.fanDrag = { id, el };
  el.classList.add("is-picked");

  const move = (ev) => {
    const p = fanPoint(ev);
    if (!moved && Math.hypot(p.x - start.x, p.y - start.y) < 4) return;
    moved = true;
    if (!ghost) {
      ghost = document.createElement("div");
      ghost.className = "fan-ghost";
      ghost.style.backgroundImage = `url("${ASSET_BASE}cards/back.webp")`;
      views.table.appendChild(ghost);
    }
    ghost.style.left = `${clamp(p.x, 260, 1660)}px`;
    ghost.style.top = `${clamp(p.y, 260, 820)}px`;
  };

  const up = (ev) => {
    window.removeEventListener("pointermove", move);
    window.removeEventListener("pointerup", up);
    window.removeEventListener("pointercancel", up);
    el.classList.remove("is-picked");
    if (ghost) ghost.remove();
    const p = fanPoint(ev);
    const inTable = p.x > 240 && p.x < 1680 && p.y > 240 && p.y < 880;
    state.fanDrag = null;
    if (!moved) {
      toast("按住一张牌，拖到桌面上。");
      return;
    }
    if (!inTable) {
      toast("拖到桌布范围内再放开。");
      return;
    }
    drawCard(id, { x: p.x, y: p.y });
  };

  window.addEventListener("pointermove", move);
  window.addEventListener("pointerup", up);
  window.addEventListener("pointercancel", up);
}

/* ------------------------------------------------------------------ reveal */
function orderedCards() {
  const res = state.recognition;
  const labels = res?.labels || {};
  const template = res && res.band !== "free" ? SPREADS.find((s) => s.id === res.id) : null;
  const ordered = state.cards.map((c, i) => ({ c, i, label: labels[i] || "" }));
  if (template) {
    ordered.sort((a, b) => {
      const ai = template.labels.indexOf(a.label);
      const bi = template.labels.indexOf(b.label);
      return (ai < 0 ? 999 : ai) - (bi < 0 ? 999 : bi) || a.i - b.i;
    });
  }
  return ordered;
}

function allCardsFlipped() {
  return state.cards.length > 0 && state.cards.every((c) => c.el.classList.contains("face-up"));
}

async function flipSequential(step = 230) {
  if (!state.cards.length || state.flipping || allCardsFlipped()) return;
  state.flipping = true;
  els.flip.disabled = true;
  els.reveal.disabled = true;
  for (const { c } of orderedCards()) {
    if (c.el.classList.contains("face-up")) continue;
    c.el.classList.add("face-up");
    await new Promise((resolve) => window.setTimeout(resolve, step));
  }
  state.flipping = false;
  els.flip.textContent = "已翻牌";
  els.flip.disabled = true;
  els.reveal.disabled = false;
  els.reveal.textContent = "解读";
}

function readingTargets() {
  const view = views.reading;
  view.classList.add("is-measuring");
  void view.offsetWidth;
  const rect = canvas.getBoundingClientRect();
  const scale = rect.width / 1920 || 1;
  const frames = $$(".read-card .rc-frame", view);
  const ordered = orderedCards();
  const map = new Map();
  ordered.forEach(({ c }, i) => {
    const frame = frames[i];
    if (!frame) return;
    const r = frame.getBoundingClientRect();
    map.set(c.el, {
      x: (r.left + r.width / 2 - rect.left) / scale,
      y: (r.top + r.height / 2 - rect.top) / scale,
      scale: (r.width / scale) / (c.el.getBoundingClientRect().width / scale || 1),
    });
  });
  view.classList.remove("is-measuring");
  return map;
}

async function enterReading() {
  if (!state.cards.length || state.flipping) return;
  views.table.classList.add("is-settled");
  const hadFan = state.fanOpen;
  views.table.classList.add("is-reading");
  renderReading();
  const targets = readingTargets();
  const moveEnd = 860 + 40 * (state.cards.length - 1);
  const flipDone = allCardsFlipped()
    ? Promise.resolve()
    : flipSequential(Math.min(230, moveEnd / state.cards.length));
  let fanDone = Promise.resolve();
  if (hadFan) {
    closeFan({ keepDeck: true, quick: true });
    fanDone = new Promise((resolve) => window.setTimeout(resolve, 950));
  }
  els.ghosts.classList.add("is-clearing");
  els.candidates.classList.remove("is-visible");

  const cards = $$(".card", els.cards);
  const rect = canvas.getBoundingClientRect();
  const scale = rect.width / 1920 || 1;
  const moves = cards.map((el, i) => {
    const r = el.getBoundingClientRect();
    const cx = (r.left + r.width / 2 - rect.left) / scale;
    const cy = (r.top + r.height / 2 - rect.top) / scale;
    const target = targets.get(el);
    const tx = target ? target.x - cx : 250 - cx;
    const ty = target ? target.y - cy : 170 - cy;
    const ts = target ? target.scale : .92;
    return el.animate(
      [
        { transform: "translate(0, 0) scale(1) rotate(0deg)", opacity: 1 },
        { transform: `translate(${tx}px, ${ty}px) scale(${ts}) rotate(${i % 2 ? 1.2 : -1.2}deg)`, opacity: 1 },
      ],
      {
        duration: 860,
        delay: i * 40,
        easing: "cubic-bezier(.52, 0, .18, 1)",
        fill: "forwards",
      },
    );
  });
  await Promise.all([...moves.map((a) => a.finished.catch(() => {})), flipDone, fanDone]);

  setView("reading");
  // Let the reading layer fade in over the cards, then restore the table DOM
  // underneath so going back to the table does not leave them at reading positions.
  window.setTimeout(() => {
    cards.forEach((el) => el.getAnimations().forEach((a) => a.cancel()));
    views.table.classList.add("is-reading-done");
  }, 700);
}

/* ----------------------------------------------------------------- reading */
function orientation(card) {
  return card.reversed ? "逆位" : "正位";
}

function renderReading() {
  const cards = state.cards;
  const res = state.recognition;
  const labels = res?.labels || {};
  const spreadName = res && res.band !== "free" ? res.name : "自由牌阵";
  const template = res && res.band !== "free" ? SPREADS.find((s) => s.id === res.id) : null;
  const ordered = cards.map((c, i) => ({ c, i, label: labels[i] || "" }));
  if (template) {
    ordered.sort((a, b) => {
      const ai = template.labels.indexOf(a.label);
      const bi = template.labels.indexOf(b.label);
      return (ai < 0 ? 999 : ai) - (bi < 0 ? 999 : bi) || a.i - b.i;
    });
  }

  els.readingSeed.textContent = `SEED ${state.seed.toString(16).toUpperCase()} · ${cards.length} CARDS`;
  els.readingSpread.innerHTML = res && res.band !== "free"
    ? `${spreadName} <b>${cards.length} 张 · 按位置阅读</b>`
    : `自由牌阵 <b>位置还没有形成熟悉形状</b>`;

  els.readingCards.innerHTML = ordered.map(({ c, label }) => {
    const d = CARD_BY_ID.get(c.id);
    return `
      <figure class="read-card">
        <div class="rc-label">${label || "—"}</div>
        <div class="rc-frame"><img class="${c.reversed ? "reversed" : ""}" src="${ASSET_BASE}cards/${c.id}.webp" alt="${d.name}${orientation(c)}"></div>
        <figcaption class="rc-meta"><b>${d.name}</b><span>${orientation(c)}</span></figcaption>
      </figure>`;
  }).join("");

  const entries = ordered.map(({ c, label }) => {
    const d = CARD_BY_ID.get(c.id);
    return `
      <div class="panel-entry">
        <div class="panel-entry-head"><b>${label ? `${label} · ` : ""}${d.name}</b><span>${orientation(c)}</span></div>
        <div class="pe-kw">${d.keywords.join(" · ")}</div>
        <p>${c.reversed ? d.reversed : d.upright}</p>
      </div>`;
  }).join("");

  els.readingPanel.innerHTML = `
    <div class="panel-kicker">TAROT / READING</div>
    <h2 class="panel-title">${spreadName === "自由牌阵" ? "自由牌阵" : spreadName}</h2>
    <div class="panel-sub">${cards.length} 张 · ${cards.filter((c) => c.reversed).length} 逆 · 以位置读关系</div>
    <div class="panel-question"><span>留一个问题</span><p>你真正想问的是什么？</p></div>
    ${entries}
    <div class="panel-note">塔罗不替代医疗、法律或投资建议。牌面提供的是观察角度，决定仍在您手里。</div>
    <div class="panel-actions">
      <button type="button" id="copy-reading">复制这段解读</button>
      <button type="button" id="reading-again">重新抽牌</button>
    </div>`;

  $("#copy-reading", els.readingPanel)?.addEventListener("click", copyReading);
  $("#reading-again", els.readingPanel)?.addEventListener("click", resetGame);
}

function synthesis(cards) {
  const suitCount = { wands: 0, cups: 0, swords: 0, pentacles: 0 };
  let major = 0, reversed = 0;
  cards.forEach((c) => {
    const d = CARD_BY_ID.get(c.id);
    if (d.arcana === "major") major++;
    else suitCount[d.suit]++;
    if (c.reversed) reversed++;
  });
  const names = { wands: "权杖", cups: "圣杯", swords: "宝剑", pentacles: "星币" };
  const domains = {
    wands: "行动、热情与意愿",
    cups: "情感、关系与感受",
    swords: "思考、语言与真相",
    pentacles: "现实、资源与身体",
  };
  const dominant = Object.entries(suitCount).sort((a, b) => b[1] - a[1])[0];
  const lead = dominant[1] > 0
    ? `这组牌的重心落在${names[dominant[0]]}：${domains[dominant[0]]}。先从这里看，不必平均用力。`
    : "这组牌以大牌为主，议题更像一个阶段性的转折，而不是单点事件。";

  const majorLine = major >= Math.ceil(cards.length / 2)
    ? "大牌比例偏高，说明这件事牵动的是更长的阶段；别急着用一次决定把它锁死。"
    : "小牌比例偏高，线索落在具体日常；先从一个可执行的小动作开始。";

  const revLine = reversed
    ? `有 ${reversed} 张逆位。逆位更像力量被堵住、过度，或时机还没到；把它看成需要调整力度的地方，而不是坏消息。`
    : "没有逆位，能量比较直接；直接不等于容易，仍然要给自己留余地。";

  const last = CARD_BY_ID.get(cards[cards.length - 1].id);
  const close = `最后一张是${last.name}。它把问题推回${last.keywords[0]}：先做一件与它一致的小事，再看局面怎么回应。`;
  return [lead, majorLine, revLine, close];
}

async function copyReading() {
  try {
    await navigator.clipboard.writeText(els.readingPanel.innerText);
    toast("已复制");
  } catch (_) {
    toast("复制失败，请手动选择文字");
  }
}

/* ----------------------------------------------------------------- crystals */
function plateSpec(id) {
  return PLATE_STONES[id] || { file: 1, x: 20, y: 30, w: 14, h: 18 };
}

function parkPlate() {
  window.clearTimeout(state.parkTimer);
  state.plate.x = PLATE_PARK_X;
  state.plate.y = PLATE_HOME.y;
  els.plate.style.left = `${state.plate.x}px`;
  els.plate.style.top = `${state.plate.y}px`;
  els.plate.classList.add("is-parked");
}

function beginStoneLift(stone, e) {
  const p = fanPoint(e);
  const scale = canvas.getBoundingClientRect().width / 1920;
  const rect = stone.el.getBoundingClientRect();
  const w = rect.width / scale;
  const h = rect.height / scale;
  const clone = document.createElement("div");
  clone.className = "stone-float";
  clone.style.width = `${w}px`;
  clone.style.height = `${h}px`;
  clone.innerHTML = `<img src="${ASSET_BASE}crystals/split-${stone.spec.file}.png" alt="">`;
  views.table.appendChild(clone);
  state.stoneDrag = { stone, clone, w, h };
  stone.el.classList.add("is-lifted");
  parkPlate();
  moveStoneFloat(p);
}

function moveStoneFloat(p) {
  const drag = state.stoneDrag;
  if (!drag) return;
  drag.clone.style.left = `${clamp(p.x - drag.w / 2, 220, 1700)}px`;
  drag.clone.style.top = `${clamp(p.y - drag.h / 2, 200, 840)}px`;
}

function isOverPlate(e) {
  const r = els.plate.getBoundingClientRect();
  return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
}

function finishStoneDrop(e) {
  const drag = state.stoneDrag;
  if (!drag) return;
  if (isOverPlate(e)) {
    drag.clone.remove();
    drag.stone.el.classList.remove("is-lifted");
    state.stoneDrag = null;
    setActiveStone(drag.stone);
    hideStoneTip();
    return;
  }
  const p = fanPoint(e);
  const item = document.createElement("button");
  item.type = "button";
  item.className = "placed-stone";
  item.style.width = `${drag.w}px`;
  item.style.height = `${drag.h}px`;
  item.style.left = `${clamp(p.x - drag.w / 2, 260, 1700)}px`;
  item.style.top = `${clamp(p.y - drag.h / 2, 260, 820)}px`;
  item.innerHTML = `<img src="${ASSET_BASE}crystals/split-${drag.stone.spec.file}.png" alt="${drag.stone.data.name}">`;
  els.placedStones.appendChild(item);
  drag.clone.remove();
  const placed = { data: drag.stone.data, spec: drag.stone.spec, el: item };
  state.placedStones.push(placed);
  state.stoneDrag = null;
  setActiveStone(placed);
  bindPlacedStone(item, placed, drag.stone);
}

function bindPlacedStone(item, placed, source) {
  const scale = () => canvas.getBoundingClientRect().width / 1920;
  item.addEventListener("pointerenter", (e) => showStoneTip(placed, e));
  item.addEventListener("pointermove", (e) => showStoneTip(placed, e));
  item.addEventListener("pointerleave", hideStoneTip);
  item.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    hideStoneTip();
    const start = fanPoint(e);
    const x0 = parseFloat(item.style.left) || 0;
    const y0 = parseFloat(item.style.top) || 0;
    let moved = false;
    item.setPointerCapture(e.pointerId);
    const move = (ev) => {
      const p = fanPoint(ev);
      if (!moved && Math.hypot(p.x - start.x, p.y - start.y) < 4) return;
      moved = true;
      item.style.left = `${clamp(x0 + p.x - start.x, 220, 1740)}px`;
      item.style.top = `${clamp(y0 + p.y - start.y, 180, 860)}px`;
    };
    const up = (ev) => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", up);
      if (moved && isOverPlate(ev)) {
        item.remove();
        state.placedStones = state.placedStones.filter((s) => s !== placed);
        source.el.classList.remove("is-lifted");
        setActiveStone(source);
        hideStoneTip();
      }
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", up);
  });
}

function bindStoneDrag(stone, el) {
  el.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    hideStoneTip();
    const start = fanPoint(e);
    let dragging = false;
    const move = (ev) => {
      const p = fanPoint(ev);
      if (!dragging && Math.hypot(p.x - start.x, p.y - start.y) < 6) return;
      if (!dragging) {
        dragging = true;
        beginStoneLift(stone, ev);
      }
      moveStoneFloat(p);
    };
    const up = (ev) => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", up);
      if (dragging) {
        finishStoneDrop(ev);
        return;
      }
      const wasActive = state.activeStone === stone;
      setActiveStone(wasActive ? null : stone);
      if (!wasActive && !els.plate.classList.contains("is-parked")) {
        state.parkTimer = window.setTimeout(parkPlate, 520);
      }
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", up);
  });
}

function initPlate() {
  els.plateStones.innerHTML = "";
  els.plate.style.left = `${PLATE_HOME.x}px`;
  els.plate.style.top = `${PLATE_HOME.y}px`;
  state.plate = { x: PLATE_HOME.x, y: PLATE_HOME.y };
  state.crystals = CRYSTALS.map((data, index) => {
    const spec = plateSpec(data.id);
    const el = document.createElement("button");
    el.type = "button";
    el.className = "plate-stone";
    el.dataset.id = data.id;
    el.style.setProperty("--i", index);
    el.setAttribute("aria-label", `${data.name}，${data.gloss}`);
    el.style.left = `${spec.x}%`;
    el.style.top = `${spec.y}%`;
    el.style.width = `${spec.w}%`;
    el.style.height = `${spec.h}%`;
    el.innerHTML = `<img src="${ASSET_BASE}crystals/split-${spec.file}.png" alt="" draggable="false">`;
    const stone = { data, el, index, spec };
    el.addEventListener("pointerenter", (e) => showStoneTip(stone, e));
    el.addEventListener("pointermove", (e) => showStoneTip(stone, e));
    el.addEventListener("pointerleave", () => hideStoneTip());
    bindStoneDrag(stone, el);
    els.plateStones.appendChild(el);
    return stone;
  });
  bindPlateDrag();
  updateCrystalStatus();
}

function resetPlate() {
  state.activeStone = null;
  state.crystal = null;
  state.plateDrag = null;
  window.clearTimeout(state.parkTimer);
  state.crystals.forEach((s) => s.el.classList.remove("is-active", "is-lifted"));
  els.placedStones.innerHTML = "";
  state.placedStones = [];
  state.stoneDrag = null;
  els.plate.classList.remove("is-parked", "is-dragging");
  state.plate.x = PLATE_HOME.x;
  state.plate.y = PLATE_HOME.y;
  els.plate.style.left = `${PLATE_HOME.x}px`;
  els.plate.style.top = `${PLATE_HOME.y}px`;
  updateCrystalStatus();
}

function setActiveStone(stone) {
  state.activeStone = stone;
  state.crystal = stone?.data || null;
  state.crystals.forEach((s) => s.el.classList.toggle("is-active", s === stone));
  updateCrystalStatus();
}

function updateCrystalStatus() {
  const active = state.activeStone;
  if (active && active.data) {
    els.crystalName.textContent = `${active.data.name} · ${active.data.gloss}`;
    els.crystalDot.style.background = active.data.color;
    els.crystalDot.style.color = active.data.color;
    els.crystalStatus.classList.add("is-active");
  } else {
    els.crystalName.textContent = "石盘 · 点一颗水晶";
    els.crystalDot.style.background = "rgba(142,127,107,.55)";
    els.crystalDot.style.color = "transparent";
    els.crystalStatus.classList.remove("is-active");
  }
}

function bindPlateDrag() {
  els.plate.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || e.target.closest(".plate-stone")) return;
    e.preventDefault();
    window.clearTimeout(state.parkTimer);
    const start = fanPoint(e);
    const x0 = state.plate.x;
    const y0 = state.plate.y;
    let moved = false;
    try { els.plate.setPointerCapture(e.pointerId); } catch (_) {}

    const move = (ev) => {
      const p = fanPoint(ev);
      const dx = p.x - start.x;
      const dy = p.y - start.y;
      if (!moved && Math.hypot(dx, dy) < 3) return;
      if (!moved) {
        moved = true;
        els.plate.classList.remove("is-parked");
        els.plate.classList.add("is-dragging");
      }
      state.plate.x = clamp(x0 + dx, 40, 1590);
      state.plate.y = clamp(y0 + dy, 30, 620);
      els.plate.style.left = `${state.plate.x}px`;
      els.plate.style.top = `${state.plate.y}px`;
    };
    const up = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", up);
      els.plate.classList.remove("is-dragging");
      state.plateDrag = null;
    };
    state.plateDrag = { start };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", up);
  });
}

function showStoneTip(stone, e) {
  els.stoneTip.innerHTML = `<b>${stone.data.name}</b><span>${stone.data.gloss}</span>`;
  els.stoneTip.style.left = `${e.clientX + 14}px`;
  els.stoneTip.style.top = `${e.clientY + 14}px`;
  els.stoneTip.hidden = false;
}

function hideStoneTip() {
  els.stoneTip.hidden = true;
}

/* ------------------------------------------------------------------ opening */
function beginOpening() {
  const video = $("#flame-video");
  const opening = views.opening;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (reduce) {
    opening.classList.add("is-flame", "is-lit");
    if (video) video.pause();
    return;
  }

  if (video) {
    video.muted = true;
    video.loop = true;
    video.playsInline = true;
    video.disablePictureInPicture = true;
    const start = () => video.play().catch(() => {});
    if (video.readyState >= 2) start();
    else {
      video.addEventListener("loadeddata", start, { once: true });
      video.addEventListener("canplay", start, { once: true });
    }
  }
  window.setTimeout(() => opening.classList.add("is-flame"), 420);
  window.setTimeout(() => opening.classList.add("is-lit"), 980);
}

/* -------------------------------------------------------------------- sound */
function toggleSound() {
  if (!state.audio) {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const len = ctx.sampleRate * 3;
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const data = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      last = (last + 0.018 * white) / 1.018;
      data[i] = last * 3.1;
    }
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.loop = true;
    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = 720;
    const gain = ctx.createGain();
    gain.gain.value = 0;
    src.connect(filter).connect(gain).connect(ctx.destination);
    src.start();
    state.audio = { ctx, gain };
  }
  state.audio.ctx.resume();
  state.soundOn = !state.soundOn;
  state.audio.gain.gain.setTargetAtTime(state.soundOn ? 0.016 : 0, state.audio.ctx.currentTime, 0.4);
  els.sound.textContent = state.soundOn ? "静" : "声";
  els.sound.setAttribute("aria-pressed", state.soundOn ? "true" : "false");
}

/* -------------------------------------------------------------------- toast */
function toast(msg) {
  window.clearTimeout(state.toastTimer);
  els.toast.textContent = msg;
  els.toast.hidden = false;
  state.toastTimer = window.setTimeout(() => { els.toast.hidden = true; }, 1900);
}

/* -------------------------------------------------------------------- reset */
function finishReset() {
  initDeck();
  resetPlate();
  setView("table");
  els.flip.textContent = "翻牌";
  els.flip.disabled = true;
  els.reveal.textContent = "解读";
  els.reveal.disabled = true;
  els.deck.classList.add("is-appearing");
  window.setTimeout(() => els.deck.classList.remove("is-appearing"), 760);
}

function resetGame() {
  if (state.fanOpen && !state.fanClosing) {
    closeFan({ stow: true, after: finishReset });
    return;
  }
  if (state.cards.length) {
    collectTableCards();
    window.setTimeout(finishReset, 680);
    return;
  }
  finishReset();
}

/* ----------------------------------------------------------- spread reference */
const REF_CARD = { w: 112, h: 184 };
const REF_STAGE = { w: 900, h: 660, x: 50, y: 48 };

function buildReferenceList() {
  if (els.referenceList.childElementCount) return;
  SPREADS.forEach((s) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "reference-item";
    b.dataset.id = s.id;
    b.innerHTML = `<span>${s.name}</span><em>${s.points.length} 张</em>`;
    b.addEventListener("click", () => renderReference(s));
    els.referenceList.appendChild(b);
  });
  els.refCount.textContent = `${SPREADS.length} 种`;
}

function renderReference(spread) {
  if (!spread) return;
  state.referenceId = spread.id;
  $$(".reference-item", els.referenceList).forEach((b) => {
    b.classList.toggle("is-active", b.dataset.id === spread.id);
  });
  els.referenceLayout.innerHTML = "";
  const placed = spread.layout.map(([x, y], i) => {
    // The two centre cards of the Celtic Cross overlap in the standard layout;
    // fan them slightly in the reference so both labels remain readable.
    let px = x, py = y;
    if (spread.id === "celtic" && i === 1) { px += 5; py += 6; }
    const left = REF_STAGE.x + (px / 100) * REF_STAGE.w - REF_CARD.w / 2;
    const top = REF_STAGE.y + (py / 100) * REF_STAGE.h - REF_CARD.h / 2;
    const card = document.createElement("div");
    card.className = "reference-card";
    card.style.left = `${left}px`;
    card.style.top = `${top}px`;
    card.style.zIndex = String(i + 1);
    card.innerHTML = `<img src="${ASSET_BASE}cards/back.webp" alt=""><span>${spread.labels[i] || ""}</span>`;
    els.referenceLayout.appendChild(card);
  });
  els.referenceTitle.textContent = spread.name;
  els.referenceDesc.textContent = spread.description || "";
}

function openReference() {
  views.table.classList.add("is-settled");
  buildReferenceList();
  const spread = SPREADS.find((s) => s.id === state.referenceId) || SPREADS[0];
  renderReference(spread);
  setView("reference");
}

/* --------------------------------------------------------------------- bind */
els.enter.addEventListener("click", () => {
  const video = $("#flame-video");
  if (video) video.pause();
  setView("table");
  window.setTimeout(() => views.opening.classList.add("is-gone"), 1900);
  window.setTimeout(() => views.table.classList.add("is-settled"), 2600);
  if (!state.deck.length) initDeck();
});
els.deck.addEventListener("click", () => {
  if (!state.fanOpen) openFan();
});
els.shuffle.addEventListener("click", (e) => {
  e.stopPropagation();
  if (!state.fanOpen) openFan();
});
els.draw.addEventListener("click", () => {
  if (state.fanClosing) return;
  if (state.fanOpen) closeFan({ stow: true });
  else openFan();
});
els.fanClose.addEventListener("click", () => {
  closeFan();
});
els.flip.addEventListener("click", () => {
  flipSequential();
});
els.reveal.addEventListener("click", async () => {
  if (!state.cards.length || state.flipping) return;
  await enterReading();
});
els.back.addEventListener("click", () => setView("table"));
els.reference.addEventListener("click", openReference);
els.refBack.addEventListener("click", () => setView("table"));
els.again.addEventListener("click", resetGame);
els.reset.addEventListener("click", resetGame);
els.sound.addEventListener("click", toggleSound);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    if (state.fanOpen) closeFan();
    else if (state.view === "reading") setView("table");
  }
});

/* --------------------------------------------------------------------- init */
fit();
beginOpening();
initPlate();
initDeck();