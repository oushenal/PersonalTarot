import fs from "node:fs";
import path from "node:path";

const PORT = 9223;
const URL = "http://127.0.0.1:8765/";
const OUT = path.resolve("references/qa-v5");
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
  fs.writeFileSync(path.join(OUT, `${name}.png`), Buffer.from(data, "base64"));
  console.log("SHOT", name);
}
async function rect(sel) {
  return evaluate(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null; const r = e.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()`);
}
async function mouse(type, x, y, buttons = 0) {
  await send("Input.dispatchMouseEvent", {
    type, x, y, button: type === "mouseMoved" ? "none" : "left", buttons,
    clickCount: type === "mousePressed" ? 1 : 0,
  });
}
async function drag(from, to) {
  await mouse("mouseMoved", from.x, from.y);
  await mouse("mousePressed", from.x, from.y, 1);
  for (let i = 1; i <= 10; i++) {
    await mouse("mouseMoved", from.x + ((to.x - from.x) * i) / 10, from.y + ((to.y - from.y) * i) / 10, 1);
    await sleep(18);
  }
  await mouse("mouseReleased", to.x, to.y, 0);
  await sleep(350);
}
async function clickAt(p) {
  await mouse("mouseMoved", p.x, p.y);
  await mouse("mousePressed", p.x, p.y, 1);
  await mouse("mouseReleased", p.x, p.y, 0);
}
async function fanPoint() {
  return evaluate(`(() => { const e=document.querySelector('.fan-card'); if(!e) return null; const r=e.getBoundingClientRect(); return {x:r.x+r.width/2,y:r.y+r.height/2}; })()`);
}

await send("Page.enable");
await send("Runtime.enable");
await send("Page.navigate", { url: URL });
await sleep(4200);
console.log("VIDEO", await evaluate(`(() => { const v=document.querySelector('#flame-video'); return {paused:v.paused,time:v.currentTime,ready:v.readyState,opacity:getComputedStyle(v).opacity}; })()`));
await shot("10-opening");
await evaluate(`document.querySelector('#enter').click()`);
await sleep(900);
await shot("11-table");
console.log("TOP", await evaluate(`({draw:document.querySelector('#draw').textContent,reset:document.querySelector('#reset').textContent,plate:document.querySelectorAll('.plate-stone').length})`));

await evaluate(`document.querySelector('#draw').click()`);
await sleep(800);
await shot("12-fan");
for (let i = 0; i < 3; i++) {
  const p = await fanPoint();
  if (!p) break;
  await drag(p, { x: 760 + i * 180, y: 500 + (i % 2) * 120 });
}
await sleep(700);
console.log("THREE", await evaluate(`({cards:document.querySelectorAll('.card').length,ghosts:document.querySelectorAll('.ghost').length,status:document.querySelector('#status-text').textContent})`));
await shot("13-table-3");

const stone = await rect('.plate-stone[data-id="amethyst"]');
console.log("STONE", stone);
if (stone) {
  await mouse("mouseMoved", stone.x + stone.w / 2, stone.y + stone.h / 2);
  await sleep(250);
  console.log("TIP", await evaluate(`({hidden:document.querySelector('#stone-tip').hidden,text:document.querySelector('#stone-tip').textContent})`));
  await clickAt({ x: stone.x + stone.w / 2, y: stone.y + stone.h / 2 });
  await sleep(900);
  await shot("14-plate-parked");
  console.log("PARK", await evaluate(`document.querySelector('#plate').className`));
  await drag({ x: 1500, y: 260 }, { x: 1150, y: 260 });
  await sleep(500);
  await shot("15-plate-back");
}

await evaluate(`document.querySelector('#reveal').click()`);
await sleep(1800);
await shot("16-reading");
console.log("READING", await evaluate(`({len:document.querySelector('#reading-panel').innerText.length,question:document.querySelectorAll('.panel-question').length,quote:document.querySelectorAll('.reading-quote').length,synthesis:document.querySelectorAll('.panel-synthesis').length})`));
console.log("ERRORS", errors);
ws.close();