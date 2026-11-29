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
  const file = path.join(OUT, `${name}.png`);
  fs.writeFileSync(file, Buffer.from(data, "base64"));
  console.log("SHOT", name);
}
async function rect(sel) {
  return evaluate(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null; const r = e.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()`);
}
async function mouse(type, x, y, buttons = 0) {
  await send("Input.dispatchMouseEvent", { type, x, y, button: type === "mouseMoved" ? "none" : "left", buttons, clickCount: type === "mousePressed" ? 1 : 0 });
}

await send("Page.enable");
await send("Runtime.enable");
await send("Page.navigate", { url: URL });
await sleep(2800);
console.log("VIDEO", await evaluate(`(() => { const v=document.querySelector('#flame-video'); return v ? {paused:v.paused,ready:v.readyState,time:v.currentTime,w:v.videoWidth,h:v.videoHeight,opacity:getComputedStyle(v).opacity} : null; })()`));
await shot("01-opening");
await evaluate(`document.querySelector('#enter').click()`);
await sleep(1400);
await shot("02-table");
console.log("PLATE", await rect("#plate"));
console.log("STONE", await rect('.plate-stone[data-id="amethyst"]'));
await evaluate(`document.querySelector('#draw').click()`);
await sleep(900);
await shot("03-fan");
const st = await rect('.plate-stone[data-id="amethyst"]');
if (st) {
  await mouse("mouseMoved", st.x + st.w / 2, st.y + st.h / 2);
  await mouse("mousePressed", st.x + st.w / 2, st.y + st.h / 2, 1);
  await mouse("mouseReleased", st.x + st.w / 2, st.y + st.h / 2, 0);
  await sleep(900);
  await shot("04-stone-parked");
}
console.log("PLATE_PARKED", await rect("#plate"));
console.log("ERRORS", errors);
ws.close();