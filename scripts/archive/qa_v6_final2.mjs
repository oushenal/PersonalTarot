import fs from "node:fs"; import path from "node:path";
const PORT=9223, URL='http://127.0.0.1:8765/', OUT=path.resolve('references/qa-v6'); fs.mkdirSync(OUT,{recursive:true});
const targets=await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); const page=targets.find(t=>t.type==='page'); const ws=new WebSocket(page.webSocketDebuggerUrl); await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j}); let seq=0; const pending=new Map(); const errors=[]; ws.onmessage=e=>{const m=JSON.parse(typeof e.data==='string'?e.data:e.data.toString()); if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(new Error(JSON.stringify(m.error))):p.resolve(m.result);return;} if(m.method==='Runtime.exceptionThrown') errors.push(m.params.exceptionDetails?.text||'exception'); if(m.method==='Runtime.consoleAPICalled'&&['error','warning'].includes(m.params.type)) errors.push(m.params.args?.map(a=>a.value??a.description).join(' '));};
const send=(method,params={})=>{const id=++seq;ws.send(JSON.stringify({id,method,params}));return new Promise((resolve,reject)=>pending.set(id,{resolve,reject}))};
const ev=async expression=>{const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true}); if(r.exceptionDetails) throw new Error(r.exceptionDetails.text); return r.result?.value;};
const sleep=ms=>new Promise(r=>setTimeout(r,ms)); const shot=async name=>{const {data}=await send('Page.captureScreenshot',{format:'png',fromSurface:true});fs.writeFileSync(path.join(OUT,`${name}.png`),Buffer.from(data,'base64'));console.log('SHOT',name)};
const rect=sel=>ev(`(()=>{const e=document.querySelector(${JSON.stringify(sel)});if(!e)return null;const r=e.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height}})()`);
const mouse=(type,x,y,buttons=0)=>send('Input.dispatchMouseEvent',{type,x,y,button:type==='mouseMoved'?'none':'left',buttons,clickCount:type==='mousePressed'?1:0});
const drag=async(from,to,steps=10)=>{await mouse('mouseMoved',from.x,from.y);await mouse('mousePressed',from.x,from.y,1);for(let i=1;i<=steps;i++){await mouse('mouseMoved',from.x+(to.x-from.x)*i/steps,from.y+(to.y-from.y)*i/steps,1);await sleep(30)}await mouse('mouseReleased',to.x,to.y,0);};
const center=r=>({x:r.x+r.w/2,y:r.y+r.h/2});
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable'); await send('Network.setCacheDisabled',{cacheDisabled:true});
await send('Page.navigate',{url:URL}); await sleep(500);
await shot('16-opening-dark'); console.log('VIDEO0.5',await ev(`(()=>{const v=document.querySelector('#flame-video');return v?{paused:v.paused,ready:v.readyState,time:v.currentTime,opacity:getComputedStyle(v).opacity}:null})()`));
await sleep(900); await shot('17-opening-flame'); await sleep(2200); await shot('18-opening-lit');
await ev(`document.querySelector('#enter').click()`); await sleep(2600); await shot('19-table-final');
console.log('PLATE',await rect('#plate'));
console.log('STONES',await ev(`[...document.querySelectorAll('.plate-stone img')].filter(i=>getComputedStyle(i).opacity!=='0').length`));
await ev(`document.querySelector('#draw').click()`); await sleep(900);
let st=await rect('.plate-stone[data-id="amethyst"]'); console.log('STONE1',st);
if(st){const c=center(st); await mouse('mouseMoved',c.x,c.y); await mouse('mousePressed',c.x,c.y,1); await mouse('mouseReleased',c.x,c.y,0); await sleep(700); await shot('20-park'); console.log('PARK',await ev(`({left:getComputedStyle(document.querySelector('#plate')).left,cls:document.querySelector('#plate').className})`));}
st=await rect('.plate-stone[data-id="amethyst"]'); console.log('STONE2',st);
if(st){const c=center(st); await drag(c,{x:c.x-360,y:c.y+280},10); await sleep(900); await shot('21-stone-out2'); console.log('OUT',await ev(`({placed:document.querySelectorAll('.placed-stone').length,lifted:document.querySelectorAll('.plate-stone.is-lifted').length,left:getComputedStyle(document.querySelector('#plate')).left,srcOpacity:getComputedStyle(document.querySelector('.plate-stone[data-id="amethyst"] img')).opacity})`));}
const placed=await rect('.placed-stone'); if(placed){const c=center(placed); await mouse('mouseMoved',c.x,c.y); await sleep(300); console.log('TIP',await ev(`(()=>{const t=document.querySelector('#stone-tip');return {hidden:t.hidden,text:t.textContent}})()`)); await shot('22-tip');}
const pr=await rect('#plate'); if(placed&&pr){ await drag(center(placed),{x:pr.x+pr.w-70,y:pr.y+pr.h/2},10); await sleep(700); await shot('23-return'); console.log('RETURN',await ev(`({placed:document.querySelectorAll('.placed-stone').length,lifted:document.querySelectorAll('.plate-stone.is-lifted').length,srcOpacity:getComputedStyle(document.querySelector('.plate-stone[data-id="amethyst"] img')).opacity})`));}
console.log('ERRORS',errors); ws.close();
