import fs from "node:fs";
import path from "node:path";

const PORT = 9223;
const URL = "http://127.0.0.1:8765/";
const OUT = "D:/AI相关/dsh/游戏尝试3/塔罗/references/qa-v2";
fs.mkdirSync(OUT, { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
const page = targets.find((t) => t.type === "page");
if (!page) throw new Error("no page target");

const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((res, rej) => {
  ws.onopen = res;
  ws.onerror = rej;
});

let seq = 0;
const pending = new Map();
const errors = [];
ws.onmessage = (ev) => {
  const msg = JSON.parse(typeof ev.data === "string" ? ev.data : ev.data.toString());
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(JSON.stringify(msg.error)));
    else resolve(msg.result);
    return;
  }
  if (msg.method === "Runtime.exceptionThrown") {
    errors.push(msg.params.exceptionDetails?.text || "exception");
  }
  if (msg.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(msg.params.type)) {
    errors.push(msg.params.args?.map((a) => a.value ?? a.description).join(" "));
  }
};

function send(method, params = {}) {
  const id = ++seq;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }));
}

async function evaluate(expression) {
  const res = await send("Runtime.evaluate", {
    expression,
    awaitPromise: true,
    returnByValue: true,
    userGesture: true,
  });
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
  await sleep(260);
}

async function rect(sel) {
  return evaluate(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null; const r = e.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()`);
}

async function drag(from, to) {
  await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: from.x, y: from.y, button: "none", buttons: 0 });
  await send("Input.dispatchMouseEvent", { type: "mousePressed", x: from.x, y: from.y, button: "left", buttons: 1, clickCount: 1 });
  for (let i = 1; i <= 8; i++) {
    const x = from.x + ((to.x - from.x) * i) / 8;
    const y = from.y + ((to.y - from.y) * i) / 8;
    await send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y, button: "left", buttons: 1 });
    await sleep(24);
  }
  await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: to.x, y: to.y, button: "left", buttons: 0, clickCount: 1 });
  await sleep(420);
}

await send("Page.enable");
await send("Runtime.enable");
await send("Log.enable");
await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });
await send("Emulation.setDeviceMetricsOverride", {
  width: 1920,
  height: 1080,
  deviceScaleFactor: 1,
  mobile: false,
});
await send("Page.navigate", { url: URL });
await sleep(1600);
await evaluate("document.fonts.ready.then(() => true)");
await sleep(300);

await shot("01-opening");
await sleep(3000);
await shot("01b-opening-final");
await click("#enter");
await sleep(700);
await shot("02-table-empty");

await click("#draw");
await click("#draw");
await click("#draw");
await sleep(900);
await shot("03-table-3");
console.log("STATUS", await evaluate("document.getElementById('status-text').textContent"));
console.log("CARDS", await evaluate("document.querySelectorAll('.card').length"));
console.log("GHOSTS", await evaluate("document.querySelectorAll('.ghost').length"));

await click("#reveal");
await sleep(1500);
await shot("04-reading");
console.log("READING", await evaluate("document.getElementById('view-reading').classList.contains('is-active')"));

await click("#back");
await sleep(500);
await click("#reset");
await sleep(500);
await click("#shuffle");
await sleep(1100);
await shot("05-fan");
console.log("FAN", await evaluate("document.getElementById('fan').classList.contains('is-open')"));
console.log("FANCARDS", await evaluate("document.querySelectorAll('.fan-card').length"));

const fanCard = await evaluate(`(() => {
  const list = [...document.querySelectorAll('.fan-card')];
  const el = list[Math.floor(list.length / 2)];
  const r = el.getBoundingClientRect();
  return {x:r.x+r.width/2, y:r.y+r.height/2};
})()`);
await drag(fanCard, { x: 950, y: 470 });
await sleep(700);
console.log("AFTER_FAN_DRAG", await evaluate("document.querySelectorAll('.card').length"), await evaluate("document.getElementById('fan').classList.contains('is-open')"));
await shot("06-fan-drawn");

await click("#fan-close");
await sleep(320);
await shot("06b-fan-closing");
await sleep(1050);
console.log("DECK_STOWED", await evaluate("document.getElementById('deck').className"), await evaluate("getComputedStyle(document.getElementById('shuffle')).display"));
await shot("06c-fan-closed");
const stone = await rect(".stone[data-id='amethyst']");
console.log("STONE", stone);
await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: stone.x + stone.w / 2, y: stone.y + stone.h / 2, button: "none", buttons: 0 });
await sleep(350);
console.log("TIP", await evaluate("({hidden:document.getElementById('stone-tip').hidden, text:document.getElementById('stone-tip').textContent, left:document.getElementById('stone-tip').style.left, top:document.getElementById('stone-tip').style.top})"));
await shot("07a-stone-hover");
await drag({ x: stone.x + stone.w / 2, y: stone.y + stone.h / 2 }, { x: 1010, y: 640 });
await sleep(600);
console.log("CRYSTAL", await evaluate("document.getElementById('crystal-name').textContent"));
await shot("07-crystal-placed");

const placedStone = await rect(".stone[data-id='amethyst']");
await drag({ x: placedStone.x + placedStone.w / 2, y: placedStone.y + placedStone.h / 2 }, { x: 1180, y: 520 });
console.log("CRYSTAL_MOVED", await evaluate("({left:document.querySelector('.stone[data-id=amethyst]').style.left, top:document.querySelector('.stone[data-id=amethyst]').style.top, status:document.getElementById('crystal-name').textContent})"));
await shot("08-crystal-moved");

await click("#reset");
await sleep(700);
await click("#deck");
await sleep(700);
console.log("SIMPLE", await evaluate("({cards:document.querySelectorAll('.card').length,table:document.getElementById('view-table').className,labelTop:getComputedStyle(document.getElementById('shuffle')).top})"));
await shot("09-simple-draw");

await click("#reset");
await sleep(700);
await click("#shuffle");
await sleep(900);
await click("#fan-close");
await sleep(1700);
console.log("EMPTY_CLOSE", await evaluate("({deck:document.getElementById('deck').className,deckOpacity:getComputedStyle(document.getElementById('deck')).opacity,shuffle:getComputedStyle(document.getElementById('shuffle')).display})"));
await shot("10-fan-empty-closed");

console.log("ERRORS", JSON.stringify(errors));
ws.close();