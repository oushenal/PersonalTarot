import fs from "node:fs";
const targets=await (await fetch('http://127.0.0.1:9223/json/list')).json(); const page=targets.find(t=>t.type==='page'); const ws=new WebSocket(page.webSocketDebuggerUrl); await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j}); let id=0; const p=new Map(); ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&p.has(m.id)){const f=p.get(m.id);p.delete(m.id);f(m.result)}}; const send=(method,params={})=>new Promise(r=>{const i=++id;p.set(i,r);ws.send(JSON.stringify({id:i,method,params}))}); const ev=async x=>(await send('Runtime.evaluate',{expression:x,returnByValue:true,userGesture:true,awaitPromise:true})).result.value; const sleep=ms=>new Promise(r=>setTimeout(r,ms)); const mouse=(type,x,y,buttons=0)=>send('Input.dispatchMouseEvent',{type,x,y,button:type==='mouseMoved'?'none':'left',buttons,clickCount:type==='mousePressed'?1:0}); const shot=async n=>{const {data}=await send('Page.captureScreenshot',{format:'png'}); fs.writeFileSync(`塔罗/references/qa-v7/${n}.png`,Buffer.from(data,'base64'))};
await send('Page.navigate',{url:'http://127.0.0.1:8765/'}); await sleep(4500); await ev(`document.querySelector('#enter').click()`); await sleep(1200);
console.log('PLATE', await ev(`(()=>{const p=document.querySelector('#plate');const r=p.getBoundingClientRect();return {left:p.style.left,top:p.style.top,w:r.width,h:r.height}})()`));
await shot('01-table');
await ev(`document.querySelector('#draw').click()`); await sleep(1000);
const fanPt=async i=>ev(`(()=>{const e=document.querySelectorAll('.fan-card')[${i}];const b=e.getBoundingClientRect();return{x:b.x+b.width/2,y:b.y+b.height/2}})()`);
for(let i=0;i<3;i++){const a=await fanPt(0); const tx=560+i*200, ty=420+i*70; await mouse('mouseMoved',a.x,a.y); await mouse('mousePressed',a.x,a.y,1); for(let k=1;k<=10;k++){await mouse('mouseMoved',a.x+(tx-a.x)*k/10,a.y+(ty-a.y)*k/10,1); await sleep(18)} await mouse('mouseReleased',tx,ty,0); await sleep(260);}
await sleep(600); console.log('CARDS', await ev(`({cards:document.querySelectorAll('.card').length, ghosts:document.querySelectorAll('.ghost').length, status:document.querySelector('#status-text').textContent})`)); await shot('02-cards');
await ev(`document.querySelector('#flip').click()`); await sleep(1300); await shot('03-flipped');
await ev(`document.querySelector('#reveal').click()`); await sleep(1800); console.log('READ', await ev(`({active:document.querySelector('#view-reading').classList.contains('is-active'),len:document.querySelector('#reading-panel').innerText.length})`)); await shot('04-reading');
await ev(`document.querySelector('#back').click()`); await sleep(600); await shot('05-back-table');
await ev(`document.querySelector('#reset').click()`); await sleep(250); await shot('06-reset-collect');
await sleep(1500); console.log('AFTER_RESET', await ev(`({cards:document.querySelectorAll('.card').length, deck:document.querySelector('#deck').className, flip:document.querySelector('#flip').disabled})`)); await shot('07-after-reset');
ws.close();

