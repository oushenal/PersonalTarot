import fs from "node:fs";
const targets=await (await fetch('http://127.0.0.1:9223/json/list')).json(); const page=targets.find(t=>t.type==='page'); const ws=new WebSocket(page.webSocketDebuggerUrl); await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j}); let id=0; const p=new Map(); ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&p.has(m.id)){p.get(m.id)(m.result);p.delete(m.id)}}; const send=(method,params={})=>new Promise(r=>{const i=++id;p.set(i,r);ws.send(JSON.stringify({id:i,method,params}))}); const sleep=ms=>new Promise(r=>setTimeout(r,ms));
await send('Page.navigate',{url:'http://127.0.0.1:8765/'}); await sleep(2600);
const {data}=await send('Page.captureScreenshot',{format:'png'}); fs.writeFileSync('references/qa-v5/19-opening-final.png',Buffer.from(data,'base64'));
console.log('ok'); ws.close();
