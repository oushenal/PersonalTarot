import { CARDS, CARD_BY_ID, CRYSTALS } from "../src/data/cards.js";
import { CARD_TEXT } from "../src/data/card-text.js";
import { SPREADS, classify, assignLabels, mulberry32, cryptoSeed } from "../src/data/spreads.js";

const $ = (s) => document.querySelector(s);
const W = () => table.getBoundingClientRect().width;
const H = () => table.getBoundingClientRect().height;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

for (const [id, text] of Object.entries(CARD_TEXT)) {
  const card = CARD_BY_ID.get(id);
  if (card && text.upright) {
    card.upright = text.upright;
    card.reversed = text.reversed || card.reversed;
  }
}

const CARD_SM = new URL("./assets/cards-sm/", import.meta.url).href;
const CARD_LG = CARD_SM;
const BACK_IMG = new URL("./assets/cards-sm/back.webp", import.meta.url).href;
const CRYSTAL_BASE = new URL("./assets/crystals/", import.meta.url).href;
const SRC_W = 1440;
const SRC_H = 2560;
const PLATE_SRC = { x: 514, y: 1566, w: 858, h: 784 };

const SPLIT = {
  clear: "split-1.webp",
  "smoky-quartz": "split-2.webp",
  "green-fluorite": "split-3.webp",
  amethyst: "split-4.webp",
  "silver-obsidian": "split-5.webp",
  peridot: "split-6.webp",
  "yellow-fluorite": "split-7.webp",
  obsidian: "split-8.webp",
  garnet: "split-9.webp",
  "blue-calcite": "split-10.webp",
};

const PLATE_STONES = {
  clear:            [14, 22, 19, 24, -8],
  "smoky-quartz":   [26, 34, 12, 15, -7],
  "green-fluorite": [37, 40, 13, 15, -5],
  amethyst:         [12, 47, 17, 23, -4],
  "silver-obsidian":[26, 53, 17, 21, 9],
  peridot:          [15, 66, 13, 16, 7],
  "yellow-fluorite":[26, 72, 11, 14, 8],
  obsidian:         [37, 65, 17, 20, 5],
  garnet:           [38, 81, 9, 11, 12],
  "blue-calcite":   [47, 79, 13, 15, -10],
};

const state = {
  cards: [],
  deck: [],
  fanOpen: false,
  fanClosing: false,
  drag: null,
  fanDrag: null,
  preferred: null,
  recognition: null,
  crystal: null,
  placed: [],
  plateHome: null,
  plateDrag: null,
  flipBusy: false,
  allFlipped: false,
  sound: false,
  rng: mulberry32(cryptoSeed()),
};

const opening = $("#view-opening");
const table = $("#view-table");
const reading = $("#view-reading");
const reference = $("#view-reference");
const video = $("#opening-video");
const openingView = $("#view-opening");
const revealVideo = () => openingView.classList.add("has-video");
video.addEventListener("loadeddata", revealVideo);
video.addEventListener("canplay", revealVideo);
if (video.readyState >= 2) revealVideo();
const deck = $("#deck");
const plate = $("#plate");
const stonesLayer = $("#plate-stones");
const cardsLayer = $("#cards");
const ghosts = $("#ghosts");
const placedLayer = $("#placed-stones");
const candidates = $("#candidates");
const statusEl = $("#status");
const toastEl = $("#toast");
const fan = $("#fan");
const fanCards = $("#fan-cards");
const fanHit = $("#fan-hit");
const fanClose = $("#fan-close");
const flipBtn = $("#flip");
const revealBtn = $("#reveal");
const recallBtn = $("#recall");

let toastTimer = 0;
function toast(text, ms = 1800) {
  toastEl.textContent = text;
  toastEl.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toastEl.hidden = true; }, ms);
}
function setStatus(text) { statusEl.textContent = text; }

function setView(name) {
  const map = { opening, table, reading, reference };
  for (const [key, node] of Object.entries(map)) {
    node.hidden = key !== name;
    node.classList.toggle("is-active", key === name);
  }
  if (name === "reading") reading.scrollTop = 0;
  if (name === "reference") reference.scrollTop = 0;
}

function startOpening() {
  video.muted = true;
  const p = video.play();
  if (p && p.catch) p.catch(() => {});
  setTimeout(() => opening.classList.add("is-lit"), 520);
}
$("#enter").addEventListener("click", () => {
  video.pause();
  setView("table");
  requestAnimationFrame(initPlatePosition);
});

/* ---------- plate + crystals ---------- */
function initPlatePosition() {
  const b = table.getBoundingClientRect();
  if (!b.width) return;
  // Match the supplied mobile base: plate sits low-right, full size, and
  // leaves the frame entirely when a crystal is selected.
  const w = b.width * 0.56;
  const h = w * (784 / 858);
  const left = b.width * 0.34;
  const top = b.height * 0.66;
  plate.style.left = `${left}px`;
  plate.style.top = `${top}px`;
  plate.style.width = `${w}px`;
  plate.style.height = `${h}px`;
  plate.style.right = "auto";
  plate.style.bottom = "auto";
  state.plateHome = { left, top, w, h };
}
function parkPlate() {
  if (!state.plateHome) return;
  const b = table.getBoundingClientRect();
  // Fully leave the viewport; recall is the only way back.
  plate.style.left = `${b.width + 14}px`;
  plate.classList.add("is-parked");
}
function unParkPlate() {
  if (!state.plateHome) return;
  plate.style.left = `${state.plateHome.left}px`;
  plate.style.top = `${state.plateHome.top}px`;
  plate.classList.remove("is-parked");
}
function bindPlateDrag() {
  let down = null;
  plate.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".crystal")) return;
    if (e.button !== undefined && e.button !== 0) return;
    down = {
      x: e.clientX, y: e.clientY,
      left: parseFloat(plate.style.left) || 0,
      top: parseFloat(plate.style.top) || 0,
      moved: false,
    };
    plate.classList.add("is-dragging");
    plate.setPointerCapture?.(e.pointerId);
  });
  plate.addEventListener("pointermove", (e) => {
    if (!down) return;
    const dx = e.clientX - down.x, dy = e.clientY - down.y;
    if (!down.moved && Math.hypot(dx, dy) < 5) return;
    down.moved = true;
    plate.classList.remove("is-parked");
    const b = table.getBoundingClientRect();
    const w = plate.offsetWidth, h = plate.offsetHeight;
    plate.style.left = `${clamp(down.left + dx, -w, b.width)}px`;
    plate.style.top = `${clamp(down.top + dy, -h, b.height)}px`;
  });
  plate.addEventListener("pointerup", () => {
    if (down?.moved) plate.classList.remove("is-dragging");
    down = null;
  });
  plate.addEventListener("pointercancel", () => { down = null; plate.classList.remove("is-dragging"); });
}

function initCrystals() {
  stonesLayer.innerHTML = "";
  for (const c of CRYSTALS) {
    const [x, y, w, h, r] = PLATE_STONES[c.id] || [50, 50, 36, 48, 0];
    const b = document.createElement("button");
    b.className = "crystal";
    b.dataset.id = c.id;
    b.style.setProperty("--x", `${x}%`);
    b.style.setProperty("--y", `${y}%`);
    b.style.setProperty("--w", `${w}%`);
    b.style.setProperty("--h", `${h}%`);
    b.style.setProperty("--r", `${r}deg`);
    b.style.setProperty("--i", `${stonesLayer.children.length}`);
    b.innerHTML = `<img src="${CRYSTAL_BASE}${SPLIT[c.id]}" alt="${c.name}" />`;
    b.addEventListener("pointerdown", (e) => startStoneDrag(e, c, b));
    b.addEventListener("click", (e) => {
      if (b.dataset.dragged === "1") { b.dataset.dragged = "0"; return; }
      selectCrystal(c, b);
    });
    stonesLayer.append(b);
  }
}

function selectCrystal(c, button) {
  const was = state.crystal === c.id;
  state.crystal = was ? null : c.id;
  for (const el of stonesLayer.children) el.classList.toggle("active", el.dataset.id === state.crystal);
  if (was) {
  setStatus("石盘 · 点一颗水晶");
    recallBtn.hidden = true;
    unParkPlate();
    return;
  }
  recallBtn.hidden = false;
  setStatus(`${c.name} · ${c.gloss}`);
  setTimeout(() => { if (state.crystal === c.id) parkPlate(); }, 360);
}

function recallCrystal() {
  state.crystal = null;
  for (const el of stonesLayer.children) el.classList.remove("active");
  recallBtn.hidden = true;
  unParkPlate();
  setStatus("石盘 · 点一颗水晶");
}
recallBtn?.addEventListener("click", recallCrystal);

function startStoneDrag(e, c, button) {
  if (e.button !== undefined && e.button !== 0) return;
  e.preventDefault();
  e.stopPropagation();
  const startX = e.clientX, startY = e.clientY;
  let moved = false;
  const img = button.querySelector("img").src;
  let float = null;
  button.setPointerCapture?.(e.pointerId);

  const move = (ev) => {
    if (!moved && Math.hypot(ev.clientX - startX, ev.clientY - startY) < 8) return;
    if (!moved) {
      moved = true;
      button.dataset.dragged = "1";
      button.style.opacity = "0";
      float = document.createElement("div");
      float.className = "stone-float";
      float.innerHTML = `<img src="${img}" alt="" />`;
      float.style.left = `${ev.clientX}px`;
      float.style.top = `${ev.clientY}px`;
      document.body.append(float);
      parkPlate();
    }
    if (float) {
      float.style.left = `${ev.clientX}px`;
      float.style.top = `${ev.clientY}px`;
    }
  };
  const up = (ev) => {
    button.removeEventListener("pointermove", move);
    button.removeEventListener("pointerup", up);
    button.removeEventListener("pointercancel", up);
    float?.remove();
    button.style.opacity = "";
    if (!moved) return;
    const tableRect = table.getBoundingClientRect();
    const plateRect = plate.getBoundingClientRect();
    if (ev.clientX < plateRect.right && ev.clientX > plateRect.left && ev.clientY < plateRect.bottom && ev.clientY > plateRect.top) {
      setStatus(`${c.name} · ${c.gloss}`);
      toast("已放回盘中");
      return;
    }
    const x = clamp(ev.clientX - tableRect.left, 26, tableRect.width - 26);
    const y = clamp(ev.clientY - tableRect.top, 96, tableRect.height - 124);
    const item = document.createElement("button");
    item.className = "placed-stone";
    item.dataset.id = c.id;
    item.style.left = `${x}px`;
    item.style.top = `${y}px`;
    item.innerHTML = `<img src="${img}" alt="${c.name}" />`;
    placedLayer.append(item);
    state.crystal = c.id;
    state.placed.push({ id: c.id, el: item, img });
    button.style.opacity = "0";
    button.style.visibility = "hidden";
    button.style.pointerEvents = "none";
    button.classList.remove("active");
    recallBtn.hidden = false;
    setStatus(`${c.name} · ${c.gloss}`);
    bindPlaced(item);
    for (const el of stonesLayer.children) el.classList.toggle("active", el.dataset.id === c.id);
  };
  button.addEventListener("pointermove", move);
  button.addEventListener("pointerup", up);
  button.addEventListener("pointercancel", up);
}

function bindPlaced(item) {
  let down = null;
  item.addEventListener("pointerdown", (e) => {
    e.stopPropagation();
    e.preventDefault();
    const tableRect = table.getBoundingClientRect();
    down = { x: e.clientX, y: e.clientY, left: parseFloat(item.style.left), top: parseFloat(item.style.top), moved: false };
    item.setPointerCapture?.(e.pointerId);
    const move = (ev) => {
      if (!down) return;
      if (!down.moved && Math.hypot(ev.clientX - down.x, ev.clientY - down.y) < 5) return;
      down.moved = true;
      item.style.left = `${clamp(down.left + ev.clientX - down.x, 20, tableRect.width - 20)}px`;
      item.style.top = `${clamp(down.top + ev.clientY - down.y, 80, tableRect.height - 110)}px`;
    };
    const up = (ev) => {
      item.removeEventListener("pointermove", move);
      item.removeEventListener("pointerup", up);
      if (!down?.moved) return;
      const plateRect = plate.getBoundingClientRect();
      if (ev.clientX > plateRect.left && ev.clientX < plateRect.right && ev.clientY > plateRect.top && ev.clientY < plateRect.bottom) {
        item.remove();
        state.placed = state.placed.filter((x) => x.el !== item);
        const src = [...stonesLayer.children].find((el) => el.dataset.id === item.dataset.id);
        if (src) { src.style.opacity = ""; src.style.visibility = ""; src.style.pointerEvents = ""; }
        state.crystal = null;
      toast("已放回盘中");
      }
      down = null;
    };
    item.addEventListener("pointermove", move);
    item.addEventListener("pointerup", up);
  });
}

/* ---------- fan + deck ---------- */
function resetGame() {
  closeFan(true);
  state.cards.forEach((c) => c.el.remove());
  state.cards = [];
  state.placed.forEach((p) => p.el.remove());
  state.placed = [];
  state.crystal = null;
  state.preferred = null;
  state.recognition = null;
  state.allFlipped = false;
  state.flipBusy = false;
  state.deck = shuffle(CARDS.map((c) => c.id));
  ghosts.innerHTML = "";
  candidates.innerHTML = "";
  candidates.classList.remove("is-visible");
  setStatus("洗牌，或直接拖一张到桌上");
  unParkPlate();
  for (const el of stonesLayer.children) { el.classList.remove("active"); el.style.opacity = ""; el.style.visibility = ""; el.style.pointerEvents = ""; }
  deck.classList.remove("is-hidden");
  $("#shuffle")?.classList.remove("is-hidden");
  flipBtn.disabled = true;
  revealBtn.disabled = true;
  flipBtn.textContent = "已翻牌";
  table.classList.remove("has-cards", "is-fan-open", "is-fan-closing");
}

function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(state.rng() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function openFan() {
  if (state.fanClosing) return;
  if (!state.deck.length) state.deck = shuffle(CARDS.map((c) => c.id));
  state.fanOpen = true;
  fan.classList.remove("is-gone");
  fan.classList.add("is-open");
  fan.setAttribute("aria-hidden", "false");
  deck.classList.add("is-hidden");
  table.classList.add("is-fan-open");
  renderFan();
}
function closeFan(immediate = false) {
  if (!state.fanOpen) return;
  state.fanClosing = true;
  fan.classList.add("is-closing");
  if (immediate) {
    fan.classList.remove("is-open", "is-closing");
    fan.classList.add("is-gone");
    finishFanClose();
    return;
  }
  setTimeout(() => {
    fan.classList.remove("is-open", "is-closing");
    fan.classList.add("is-gone");
    finishFanClose();
  }, 380);
}
function finishFanClose() {
  state.fanOpen = false;
  state.fanClosing = false;
  fan.setAttribute("aria-hidden", "true");
  deck.classList.toggle("is-hidden", state.cards.length > 0);
  table.classList.remove("is-fan-open");
  fanCards.innerHTML = "";
}

function fanGeometry() {
  const w = fan.clientWidth;
  const n = state.deck.length;
  const span = Math.min(54, 20 + n * 0.46);
  const radius = Math.max(128, w * 0.43);
  return state.deck.map((id, i) => {
    const t = n <= 1 ? 0 : i / (n - 1);
    const angle = -span + t * span * 2;
    const rad = angle * Math.PI / 180;
    return {
      id, angle,
      x: w / 2 + Math.sin(rad) * radius,
      y: 92 + (1 - Math.cos(rad)) * 76,
    };
  });
}
function renderFan() {
  fanCards.innerHTML = "";
  const geom = fanGeometry();
  state.fanGeom = geom;
  for (const g of geom) {
    const el = document.createElement("div");
    el.className = "fan-card";
    el.style.left = `${g.x}px`;
    el.style.top = `${g.y}px`;
    el.style.transform = `translate(-50%,-50%) rotate(${g.angle}deg)`;
    fanCards.append(el);
  }
  fan.classList.toggle("is-empty", state.deck.length === 0);
}

function nearestFanIndex(x, y) {
  const rect = fan.getBoundingClientRect();
  const px = x - rect.left, py = y - rect.top;
  let best = 0, bd = Infinity;
  for (let i = 0; i < state.fanGeom.length; i++) {
    const g = state.fanGeom[i];
    const d = Math.hypot(g.x - px, (g.y - py) * 0.7);
    if (d < bd) { bd = d; best = i; }
  }
  return best;
}

function bindFan() {
  fanHit.addEventListener("pointerdown", (e) => {
    if (!state.fanOpen || state.fanClosing) return;
    e.preventDefault();
    const i = nearestFanIndex(e.clientX, e.clientY);
    const id = state.deck[i];
    if (!id) return;
    const ghost = document.createElement("div");
    ghost.className = "stone-float";
    ghost.style.width = "64px"; ghost.style.height = "106px"; ghost.style.margin = "-53px 0 0 -32px";
    ghost.style.background = `url("${CARD_SM}back.webp") center/cover`;
    ghost.style.borderRadius = "6px";
    ghost.style.left = `${e.clientX}px`; ghost.style.top = `${e.clientY}px`;
    document.body.append(ghost);
    state.fanDrag = { index: i, id, ghost, x: e.clientX, y: e.clientY };
    fanHit.setPointerCapture?.(e.pointerId);
  });
  fanHit.addEventListener("pointermove", (e) => {
    if (!state.fanDrag) return;
    state.fanDrag.ghost.style.left = `${e.clientX}px`;
    state.fanDrag.ghost.style.top = `${e.clientY}px`;
  });
  fanHit.addEventListener("pointerup", (e) => {
    if (!state.fanDrag) return;
    const d = state.fanDrag;
    d.ghost.remove();
    state.fanDrag = null;
    const r = table.getBoundingClientRect();
    const inside = e.clientX > r.left + 16 && e.clientX < r.right - 16 && e.clientY > 110 && e.clientY < r.bottom - 120;
    if (!inside) return;
    state.deck.splice(d.index, 1);
    addCard(d.id, e.clientX - r.left, e.clientY - r.top);
    renderFan();
  });
  fanHit.addEventListener("pointercancel", () => {
    if (state.fanDrag) { state.fanDrag.ghost.remove(); state.fanDrag = null; }
  });
  fanClose.addEventListener("click", () => closeFan());
}

/* ---------- cards + recognition ---------- */
function addCard(id, x, y) {
  const card = CARD_BY_ID.get(id);
  if (!card) return;
  const reversed = state.rng() < 0.34;
  const el = document.createElement("div");
  el.className = "card" + (reversed ? " is-reversed" : "");
  el.dataset.id = id;
  el.style.setProperty("--front", `url("${CARD_SM}${id}.webp")`);
  const cw = el.getBoundingClientRect().width || 64;
  const ch = el.getBoundingClientRect().height || 106;
  el.style.width = `${cw}px`;
  el.style.height = `${ch}px`;
  const left = clamp(x - cw / 2, 12, W() - cw - 12);
  const top = clamp(y - ch / 2, 92, H() - ch - 118);
  el.style.left = `${left}px`;
  el.style.top = `${top}px`;
  el.innerHTML = `<div class="face back"><img src="${BACK_IMG}" alt="" draggable="false"></div><div class="face front"></div>`;
  el.addEventListener("pointerdown", (e) => startCardDrag(e, el));
  cardsLayer.append(el);
  const item = { id, reversed, el };
  state.cards.push(item);
  state.allFlipped = false;
  state.preferred = null;
  flipBtn.disabled = false;
  revealBtn.disabled = false;
  flipBtn.textContent = "已翻牌";
  table.classList.add("has-cards");
  updateRecognition();
  return item;
}

function startCardDrag(e, el) {
  if (e.button !== undefined && e.button !== 0) return;
  e.preventDefault();
  const startX = e.clientX, startY = e.clientY;
  const left = parseFloat(el.style.left), top = parseFloat(el.style.top);
  const card = state.cards.find((c) => c.el === el);
  if (!card) return;
  el.classList.add("is-drag");
  el.setPointerCapture?.(e.pointerId);
  const move = (ev) => {
    const nx = clamp(left + ev.clientX - startX, 10, W() - el.offsetWidth - 10);
    const ny = clamp(top + ev.clientY - startY, 88, H() - el.offsetHeight - 118);
    el.style.left = `${nx}px`;
    el.style.top = `${ny}px`;
    updateGhostPositions();
  };
  const up = () => {
    el.classList.remove("is-drag");
    el.removeEventListener("pointermove", move);
    el.removeEventListener("pointerup", up);
    updateRecognition();
  };
  el.addEventListener("pointermove", move);
  el.addEventListener("pointerup", up, { once: true });
}

function points() {
  return state.cards.map((c) => [
    (parseFloat(c.el.style.left) + c.el.offsetWidth / 2) / W(),
    (parseFloat(c.el.style.top) + c.el.offsetHeight / 2) / W(),
  ]);
}

function orderedCards() {
  const rec = state.recognition;
  if (!rec || !rec.labels) return [...state.cards];
  const order = Object.entries(rec.labels).sort((a, b) => {
    const ia = SPREADS.find((s) => s.id === rec.id)?.labels.indexOf(a[1]) ?? 0;
    const ib = SPREADS.find((s) => s.id === rec.id)?.labels.indexOf(b[1]) ?? 0;
    return ia - ib;
  }).map(([i]) => Number(i));
  return order.map((i) => state.cards[i]).filter(Boolean).concat(state.cards.filter((_, i) => !order.includes(i)));
}

function updateRecognition() {
  if (!state.cards.length) {
    state.recognition = null;
    ghosts.innerHTML = "";
    candidates.innerHTML = "";
    candidates.classList.remove("is-visible");
    setStatus("洗牌，或直接拖一张到桌上");
    return;
  }
  const rec = classify(points(), state.preferred);
  state.recognition = rec;
  if (rec && state.preferred && !rec.candidates.some((s) => s.id === state.preferred)) state.preferred = null;
  renderGhosts();
  renderCandidates();
  if (!rec) return;
  if (state.cards.length === 1) setStatus("单张牌 · 先看清这一张");
  else if (rec.band === "auto") setStatus(`辨认：${rec.name} · ${Math.round(rec.confidence * 100)}%`);
  else if (rec.band === "soft") setStatus(`可能是：${rec.name} · ${Math.round(rec.confidence * 100)}%`);
  else setStatus(`${state.cards.length} 张 · 自由牌阵`);
}

function renderGhosts() {
  ghosts.innerHTML = "";
  const rec = state.recognition;
  if (!rec) return;
  const labels = rec.labels || {};
  state.cards.forEach((c, i) => {
    const g = document.createElement("div");
    g.className = "ghost";
    g.textContent = labels[i] || (state.cards.length === 1 ? "此刻" : "");
    if (!g.textContent) return;
    const top = parseFloat(c.el.style.top);
    g.style.left = `${parseFloat(c.el.style.left) + c.el.offsetWidth / 2}px`;
    g.style.top = `${top > 38 ? top - 20 : top + c.el.offsetHeight + 8}px`;
    ghosts.append(g);
  });
}
function updateGhostPositions() {
  if (!state.recognition) return;
  const nodes = [...ghosts.children];
  state.cards.forEach((c, i) => {
    const g = nodes[i];
    if (!g) return;
    const top = parseFloat(c.el.style.top);
    g.style.left = `${parseFloat(c.el.style.left) + c.el.offsetWidth / 2}px`;
    g.style.top = `${top > 38 ? top - 20 : top + c.el.offsetHeight + 8}px`;
  });
}

function renderCandidates() {
  const rec = state.recognition;
  const group = rec?.candidates || [];
  candidates.innerHTML = "";
  if (group.length <= 1) { candidates.classList.remove("is-visible"); return; }
  candidates.classList.add("is-visible");
  for (const s of group) {
    const b = document.createElement("button");
    b.className = "choice" + (state.preferred === s.id ? " is-selected" : "");
    b.textContent = s.name;
    b.addEventListener("click", () => {
      state.preferred = s.id;
      ghosts.classList.add("is-switching");
      renderCandidates();
      setTimeout(() => {
        updateRecognition();
        ghosts.classList.remove("is-switching");
      }, 760);
    });
    candidates.append(b);
  }
}

/* ---------- flip + reading ---------- */
function flipCard(card, instant = false) {
  if (!card) return;
  card.el.classList.add("is-flipped");
  if (instant) card.el.style.transition = "none";
}
async function flipSequential() {
  if (state.flipBusy) return;
  state.flipBusy = true;
  flipBtn.disabled = true;
  if (revealBtn) revealBtn.disabled = true;
  const ordered = orderedCards();
  for (const c of ordered) {
    flipCard(c);
    await new Promise((r) => setTimeout(r, 230));
  }
  state.allFlipped = true;
  state.flipBusy = false;
  flipBtn.textContent = "已翻牌";
  flipBtn.disabled = true;
  revealBtn.disabled = false;
}
async function enterReading() {
  if (!state.cards.length) return;
  if (!state.allFlipped) await flipSequential();
  renderReading();
  setView("reading");
}

function renderReading() {
  const rec = state.recognition;
  const title = rec?.name || "自由牌阵";
  $("#reading-title").textContent = title;
  $("#reading-question").textContent = "留一个问题：你真正想问的是什么？";
  const host = $("#reading-cards");
  host.innerHTML = "";
  const ordered = orderedCards();
  for (const c of ordered) {
    const card = CARD_BY_ID.get(c.id);
    const label = rec?.labels?.[state.cards.indexOf(c)] || "";
    const orientation = c.reversed ? "逆位" : "正位";
    const copy = c.reversed ? card.reversed : card.upright;
    const wrap = document.createElement("article");
    wrap.className = "read-card";
    wrap.innerHTML = `
      <div class="rc-head"><span class="rc-label">${label}</span><span class="rc-orient">${orientation}</span></div>
      <div class="rc-frame ${c.reversed ? "is-rev" : ""}" style="--front:url('${CARD_LG}${c.id}.webp')"></div>
      <p class="rc-name">${card.name}</p>
      <p class="rc-copy">${copy || ""}</p>`;
    host.append(wrap);
  }
}

/* ---------- top actions / reference ---------- */
$("#top-fan").addEventListener("click", openFan);
deck.addEventListener("click", openFan);
$("#top-reset").addEventListener("click", () => {
  if (state.fanOpen) closeFan(true);
  resetGame();
  toast("已重新洗牌");
});
flipBtn.addEventListener("click", flipSequential);
revealBtn.addEventListener("click", enterReading);
$("#reading-back").addEventListener("click", () => setView("table"));

function renderReference(id) {
  const spread = SPREADS.find((s) => s.id === id) || SPREADS[0];
  const stage = $("#reference-stage");
  stage.innerHTML = "";
  const x0 = 46, y0 = 24, w = 300, h = 200;
  spread.layout.forEach(([x, y], i) => {
    const el = document.createElement("div");
    el.className = "ref-card";
    el.style.left = `${x0 + (x / 100) * w}px`;
    el.style.top = `${y0 + (y / 100) * h}px`;
    el.innerHTML = `<b>${spread.labels?.[i] || ""}</b>`;
    stage.append(el);
  });
  $("#reference-count").textContent = `${spread.name} · ${spread.layout.length} 张`;
  $("#reference-title").textContent = spread.name;
  $("#reference-desc").textContent = spread.description || "按位置把牌摊开，系统会识别这个牌阵。";
}
function openReference() {
  const list = $("#reference-list");
  list.innerHTML = "";
  for (const s of SPREADS) {
    const b = document.createElement("button");
    b.className = "ref-item";
    b.innerHTML = `<span>${s.name}</span><span>${s.layout.length}</span>`;
    b.addEventListener("click", () => {
      [...list.children].forEach((x) => x.classList.remove("is-active"));
      b.classList.add("is-active");
      renderReference(s.id);
    });
    list.append(b);
  }
  renderReference(SPREADS[0].id);
  setView("reference");
}
$("#top-ref").addEventListener("click", openReference);
$("#ref-back").addEventListener("click", () => setView("table"));

/* ---------- sound ---------- */
let audioCtx = null, noiseNode = null, noiseGain = null;
$("#top-sound").addEventListener("click", () => {
  state.sound = !state.sound;
  const btn = $("#top-sound");
  btn.setAttribute("aria-pressed", String(state.sound));
  if (state.sound) startNoise(); else stopNoise();
});
function startNoise() {
  try {
    audioCtx ||= new (window.AudioContext || window.webkitAudioContext)();
    if (noiseNode) { noiseGain.gain.setTargetAtTime(0.035, audioCtx.currentTime, 0.2); return; }
    const len = audioCtx.sampleRate * 2;
    const buf = audioCtx.createBuffer(1, len, audioCtx.sampleRate);
    const data = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      last = (last + 0.02 * white) / 1.02;
      data[i] = last * 3.5;
    }
    noiseNode = audioCtx.createBufferSource();
    noiseNode.buffer = buf; noiseNode.loop = true;
    noiseGain = audioCtx.createGain(); noiseGain.gain.value = 0;
    noiseNode.connect(noiseGain).connect(audioCtx.destination);
    noiseNode.start();
    noiseGain.gain.setTargetAtTime(0.035, audioCtx.currentTime, 0.4);
  } catch { toast("声音不可用"); }
}
function stopNoise() {
  if (noiseGain) noiseGain.gain.setTargetAtTime(0.0001, audioCtx.currentTime, 0.2);
}

/* ---------- init ---------- */
function init() {
  state.deck = shuffle(CARDS.map((c) => c.id));
  initCrystals();
  bindFan();
  startOpening();
  addEventListener("resize", () => { if (!plate.classList.contains("is-parked")) initPlatePosition(); });
}
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) return;
  video.pause();
});
init();



