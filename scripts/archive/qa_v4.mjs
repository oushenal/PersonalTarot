import fs from "node:fs";
import path from "node:path";

const PORT = 9223;
const URL = "http://127.0.0.1:8765/";
const OUT = "D:/AI相关/dsh/游戏尝试3/塔罗/references/qa-v4";
fs.mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
const page = targets.find((t) => t.type === "page");
if (!page) throw new Error("no page target");
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let seq = 0;
const pending = new Map();
const errors = [];
ws.onmessage = (ev) => {
  const msg = JSON.parse(typeof ev.data === "string" ? ev.data : ev.data.toString());
  if (msg.id && pending.has(msg.id)) {
    const p = pending.get(msg.id); pending.delete(msg.id);
    msg.error ? p.reject(new Error(JSON.stringify(msg.error))) : p.resolve(msg.result);
    return;
  }
  if (msg.method === "Runtime.exceptionThrown") errors.push(msg.params.exceptionDetails?.text || "exception");
  if (msg.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(msg.params.type)) {
    errors.push(msg.params.args?.map((a) => a.value ?? a.description).join(" "));
  }
};
const send = (method, params = {}) => {
  const id = ++seq;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }));
};
async function evaluate(expression) {
  const res = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true, userGesture: true });
  if (res.exceptionDetails) throw new Error(res.exceptionDetails.text);
  return res.result?.value;
}
async function shot(name) {
  const { data } = await send("Page.captureScreenshot", { format: "png", fromSurface: true });
  const file = path.join(OUT, `${name}.png`);
  fs.writeFileSync(file, Buffer.from(data, "base64"));
  console.log("SHOT", file);
}
async function click(sel) {
  await evaluate(`document.querySelector(${JSON.stringify(sel)})?.click()`);
  await sleep(300);
}
async function rect(sel) {
  return evaluate(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null; const r = e.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()`);
}
async function drag(from, to) {
  await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: from.x, y: from.y, button: "none", buttons: 0 });
  await send("Input.dispatchMouseEvent", { type: "mousePressed", x: from.x, y: from.y, button: "left", buttons: 1, clickCount: 1 });
  for (let i = 1; i <= 10; i++) {
    const x = from.x + ((to.x - from.x) * i) / 10;
    const y = from.y + ((to.y - from.y) * i) / 10;
    await send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y, button: "left", buttons: 1 });
    await sleep(22);
  }
  await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: to.x, y: to.y, button: "left", buttons: 0, clickCount: 1 });
  await sleep(500);
}
async function fanCardPoint(index) {
  return evaluate(`(() => {
    const list = [...document.querySelectorAll('.fan-card')];
    const el = list[${index}];
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return {x:r.x+r.width/2,y:r.y+r.height/2};
  })()`);
}

await send("Page.enable");
await send("Runtime.enable");
await send("Log.enable");
await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });
await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: URL });
await sleep(1800);
await evaluate("document.fonts.ready.then(() => true)");
await sleep(300);
await shot("01-opening");
await sleep(2800);
await shot("01b-opening-lit");
await click("#enter");
await sleep(700);
await shot("02-table-empty");
console.log("TABLE", await evaluate("({deck:document.getElementById('deck').getBoundingClientRect().toJSON(), stones:document.querySelectorAll('.stone').length, draw:document.getElementById('draw').textContent})"));

// Top button and floating label both open the fan; no direct card draw.
await click("#draw");
await sleep(1200);
await shot("03-fan-from-top");
console.log("FAN_OPEN", await evaluate("({fan:document.getElementById('fan').classList.contains('is-open'), cards:document.querySelectorAll('.card').length})"));
for (let i = 0; i < 3; i++) {
  const p = await fanCardPoint(0);
  await drag(p, { x: 780 + i * 180, y: 540 + (i % 2) * 100 });
}
await sleep(800);
await shot("04-table-3");
console.log("THREE", await evaluate("({cards:document.querySelectorAll('.card').length, ghosts:document.querySelectorAll('.ghost').length, status:document.getElementById('status-text').textContent, fan:document.getElementById('fan').classList.contains('is-open')})"));

// A ninth and tenth card should be accepted (Celtic count).
for (let i = 0; i < 7; i++) {
  const p = await fanCardPoint(0);
  await drag(p, { x: 600 + (i % 5) * 180, y: 380 + Math.floor(i / 5) * 190 });
}
await sleep(700);
await shot("05-table-10");
console.log("TEN", await evaluate("({cards:document.querySelectorAll('.card').length, status:document.getElementById('status-text').textContent})"));

await click("#reveal");
await sleep(1600);
await shot("06-reading");
console.log("READING", await evaluate("({active:document.getElementById('view-reading').classList.contains('is-active'), len:document.getElementById('reading-panel').innerText.length, question:document.querySelectorAll('.panel-question').length, quote:document.querySelectorAll('.reading-quote').length, synthesis:document.querySelectorAll('.panel-synthesis').length})"));

await click("#back");
await sleep(500);
await click("#fan-close");
await sleep(1800);
await shot("07-fan-closed-stowed");
console.log("STOWED", await evaluate("({deck:document.getElementById('deck').className, shuffle:getComputedStyle(document.getElementById('shuffle')).display, cards:document.querySelectorAll('.card').length})"));

await click("#reset");
await sleep(700);
await click("#deck");
await sleep(1200);
await shot("08-fan-from-deck");
console.log("DECK_CLICK", await evaluate("({fan:document.getElementById('fan').classList.contains('is-open'),cards:document.querySelectorAll('.card').length})"));

await click("#fan-close");
await sleep(1800);
await shot("09-empty-closed");
console.log("EMPTY", await evaluate("({deck:document.getElementById('deck').className, shuffle:getComputedStyle(document.getElementById('shuffle')).display, cards:document.querySelectorAll('.card').length})"));

const stone = await rect(".stone[data-id='amethyst']");
console.log("STONE", stone);
if (stone) {
  await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: stone.x + stone.w / 2, y: stone.y + stone.h / 2, button: "none", buttons: 0 });
  await sleep(300);
  console.log("TIP", await evaluate("({hidden:document.getElementById('stone-tip').hidden,text:document.getElementById('stone-tip').textContent})"));
  await shot("10-stone-hover");
  await drag({ x: stone.x + stone.w / 2, y: stone.y + stone.h / 2 }, { x: 1100, y: 700 });
  await sleep(500);
  await shot("11-stone-placed");
  console.log("STONE_PLACED", await evaluate("document.getElementById('crystal-name').textContent"));
}

console.log("ERRORS", JSON.stringify(errors));
ws.close();