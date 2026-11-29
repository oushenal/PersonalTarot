import fs from "node:fs"; import path from "node:path";
const PORT=9223, URL='http://127.0.0.1:8765/', OUT=path.resolve('references/qa-v6'); fs.mkdirSync(OUT,{recursive:true});
const targets=await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); const page=targets.find(t=>t.type==='page'); const ws=new WebSocket(page.webSocketDebuggerUrl); await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
let seq=0; const pending=new Map(); const errors=[]; ws.onmessage=e=>{const m=JSON.parse(typeof e.data==='string'?e.data:e.data.toString()); if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(new Error(JSON.stringify(m.error))):p.resolve(m.result);return;} if(m.method==='Runtime.exceptionThrown') errors.push(m.params.exceptionDetails?.text||'exception'); if(m.method==='Runtime.consoleAPICalled'&&['error','warning'].includes(m.params.type)) errors.push(m.params.args?.map(a=>a.value??a.description).join(' '));};
const send=(method,params={})=>{const id=++seq;ws.send(JSON.stringify({id,method,params}));return new Promise((resolve,reject)=>pending.set(id,{resolve,reject}))};
const ev=async expression=>{const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true}); if(r.exceptionDetails) throw new Error(r.exceptionDetails.text); return r.result?.value;};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const shot=async name=>{const {data}=await send('Page.captureScreenshot',{format:'png',fromSurface:true});fs.writeFileSync(path.join(OUT,`${name}.png`),Buffer.from(data,'base64'));console.log('SHOT',name)};
const rect=sel=>ev(`(()=>{const e=document.querySelector(${JSON.stringify(sel)});if(!e)return null;const r=e.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height}})()`);
const mouse=(type,x,y,buttons=0)=>send('Input.dispatchMouseEvent',{type,x,y,button:type==='mouseMoved'?'none':'left',buttons,clickCount:type==='mousePressed'?1:0});
const drag=async(from,to,steps=8)=>{await mouse('mouseMoved',from.x,from.y);await mouse('mousePressed',from.x,from.y,1);for(let i=1;i<=steps;i++){await mouse('mouseMoved',from.x+(to.x-from.x)*i/steps,from.y+(to.y-from.y)*i/steps,1);await sleep(25)}await mouse('mouseReleased',to.x,to.y,0);};
const center=r=>({x:r.x+r.w/2,y:r.y+r.h/2});
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable'); await send('Network.setCacheDisabled',{cacheDisabled:true});
await send('Page.navigate',{url:URL}); await sleep(3000);
console.log('VIDEO3',await ev(`(()=>{const v=document.querySelector('#flame-video');return v?{paused:v.paused,ready:v.readyState,time:v.currentTime,opacity:getComputedStyle(v).opacity}:null})()`));
await shot('01-opening');
await sleep(2200);
console.log('VIDEO5',await ev(`(()=>{const v=document.querySelector('#flame-video');return v?{paused:v.paused,ready:v.readyState,time:v.currentTime,opacity:getComputedStyle(v).opacity}:null})()`));
await ev(`document.querySelector('#enter').click()`); await sleep(1300); await shot('02-table');
console.log('PLATE',await rect('#plate'));
console.log('VIDEO_LEFT',await ev(`(()=>{const v=document.querySelector('#flame-video');return {w:v.videoWidth,h:v.videoHeight}})()`));
await ev(`document.querySelector('#draw').click()`); await sleep(900); await shot('03-fan');
for(let i=0;i<6;i++){
  const cards=await ev(`[...document.querySelectorAll('.fan-card')].map(e=>{const r=e.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2}}).slice(-8)`);
  if(!cards.length) break;
  const from=cards[Math.floor(cards.length/2)];
  const to={x:660+ (i%3)*220, y:560 + Math.floor(i/3)*230};
  await drag(from,to,6); await sleep(300);
}
console.log('CARDS',await ev(`document.querySelectorAll('#cards .card').length`));
await shot('04-six-cards');
await ev(`document.querySelector('#fan-close').click()`); await sleep(1700); await shot('05-fan-closed');
console.log('FLIP_BUTTON',await ev(`({text:document.querySelector('#flip').textContent,disabled:document.querySelector('#flip').disabled})`));
await ev(`document.querySelector('#flip').click()`); await sleep(2100); await shot('06-flipped');
console.log('FLIPPED',await ev(`({up:document.querySelectorAll('#cards .card.face-up').length,flip:document.querySelector('#flip').textContent,reveal:document.querySelector('#reveal').disabled})`));
await ev(`document.querySelector('#reveal').click()`); await sleep(1000); await shot('07-reading');
console.log('READING',await ev(`({view:document.querySelector('#view-reading').className,panel:document.querySelector('#reading-panel').textContent.length})`));
await ev(`document.querySelector('#back').click()`); await sleep(600);
// stone drag out
const st=await rect('.plate-stone[data-id="amethyst"]'); console.log('STONE',st);
if(st){const c=center(st); await drag(c,{x:c.x-380,y:c.y+260},8); await sleep(800); await shot('08-stone-out');
console.log('STONE_OUT',await ev(`({placed:document.querySelectorAll('.placed-stone').length,lifted:document.querySelectorAll('.plate-stone.is-lifted').length,plateLeft:parseFloat(getComputedStyle(document.querySelector('#plate')).left),srcOpacity:getComputedStyle(document.querySelector('.plate-stone[data-id="amethyst"] img')).opacity})`));
await mouse('mouseMoved',c.x-380,c.y+260); await sleep(300);
console.log('TIP',await ev(`(()=>{const t=document.querySelector('#stone-tip');return {hidden:t.hidden,text:t.textContent}})()`));
await shot('09-tooltip');
// return placed to plate
const placed=await rect('.placed-stone'); const pr=await rect('#plate');
if(placed&&pr){await drag(center(placed),{x:pr.x+pr.w-80,y:pr.y+pr.h/2},8); await sleep(700); await shot('10-returned');
console.log('RETURNED',await ev(`({placed:document.querySelectorAll('.placed-stone').length,lifted:document.querySelectorAll('.plate-stone.is-lifted').length,srcOpacity:getComputedStyle(document.querySelector('.plate-stone[data-id="amethyst"] img')).opacity})`));}
}
// top buttons
await ev(`document.querySelector('#draw').click()`); await sleep(800); await ev(`document.querySelector('#reset').click()`); await sleep(2100);
console.log('TOP_RESET',await ev(`({fan:document.querySelector('#fan').className,cards:document.querySelectorAll('#cards .card').length,deck:document.querySelector('#deck').className})`));
await shot('11-top-reset');
await ev(`document.querySelector('#draw').click()`); await sleep(800); await ev(`document.querySelector('#draw').click()`); await sleep(1900);
console.log('TOP_CLOSE',await ev(`({fan:document.querySelector('#fan').className,cards:document.querySelectorAll('#cards .card').length,deck:document.querySelector('#deck').className})`));
await shot('12-top-close');
console.log('ERRORS',errors); ws.close();
