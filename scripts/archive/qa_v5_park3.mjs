import fs from "node:fs";
const targets = await (await fetch("http://127.0.0.1:9223/json/list")).json();
const page = targets.find((t) => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let seq = 0;
const pending = new Map();
ws.onmessage = (ev) => {
  const msg = JSON.parse(typeof ev.data === "string" ? ev.data : ev.data.toString());
  if (msg.id && pending.has(msg.id)) { const p = pending.get(msg.id); pending.delete(msg.id); p(msg.result); }
};
const send = (method, params = {}) => new Promise((resolve) => { const id = ++seq; pending.set(id, resolve); ws.send(JSON.stringify({ id, method, params })); });
const evaluate = async (expression) => (await send("Runtime.evaluate", { expression, returnByValue: true, userGesture: true })).result.value;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const mouse = (type, x, y, buttons = 0) => send("Input.dispatchMouseEvent", { type, x, y, button: type === "mouseMoved" ? "none" : "left", buttons, clickCount: type === "mousePressed" ? 1 : 0 });
await send("Page.navigate", { url: "http://127.0.0.1:8765/" });
await sleep(2500);
await evaluate("document.querySelector('#enter').click()");
await sleep(700);
await evaluate("document.querySelector('#reset').click()");
await sleep(500);
await evaluate("document.querySelector('#draw').click()");
await sleep(600);
const fanPoint = () => evaluate("(() => { const e=document.querySelector('.fan-card'); if(!e) return null; const r=e.getBoundingClientRect(); return {x:r.x+r.width/2,y:r.y+r.height/2}; })()");
async function drag(a, b) {
  await mouse("mouseMoved", a.x, a.y); await mouse("mousePressed", a.x, a.y, 1);
  for (let i = 1; i <= 10; i++) { await mouse("mouseMoved", a.x + (b.x - a.x) * i / 10, a.y + (b.y - a.y) * i / 10, 1); await sleep(15); }
  await mouse("mouseReleased", b.x, b.y, 0); await sleep(300);
}
for (let i = 0; i < 3; i++) { const p = await fanPoint(); await drag(p, { x: 760 + i * 180, y: 500 + (i % 2) * 120 }); }
await sleep(500);
const r = await evaluate("(() => { const e=document.querySelector('.plate-stone[data-id=\"amethyst\"]'); const b=e.getBoundingClientRect(); const x=b.x+b.width/2,y=b.y+b.height/2; const top=document.elementFromPoint(x,y); return {x,y,top:top?.className,topId:top?.dataset?.id}; })()");
console.log("HIT", r);
await mouse("mouseMoved", r.x, r.y); await sleep(120); await mouse("mousePressed", r.x, r.y, 1); await sleep(80); await mouse("mouseReleased", r.x, r.y, 0);
await sleep(900);
console.log("STATE", await evaluate("({name:document.querySelector('#crystal-name').textContent, plate:document.querySelector('#plate').className, transform:getComputedStyle(document.querySelector('#plate')).transform})"));
const { data } = await send("Page.captureScreenshot", { format: "png", fromSurface: true });
fs.writeFileSync("references/qa-v5/17-parked-after-3.png", Buffer.from(data, "base64"));
console.log("SHOT 17");
ws.close();