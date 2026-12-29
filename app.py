import os,json,html,httpx
from fastapi import FastAPI,Request
from fastapi.responses import HTMLResponse,PlainTextResponse
from bot import reply
app=FastAPI();S={}
PAGE='''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>MK Family: заказ</title>
<style>:root{color-scheme:light dark}body{font:16px system-ui;max-width:560px;margin:auto;padding:16px}#c div{white-space:pre-wrap;padding:8px 12px;margin:8px 0;border:1px solid #8886;border-radius:12px}#c .u{margin-left:20%;background:#1f7a5a;color:#fff}form{display:flex;gap:8px}input{flex:1;font:inherit;padding:10px}button{font:inherit}</style>
<h2>MK Family: 8 ресторанов в одном чате</h2><div id=c></div><form id=f><input id=i placeholder="Нас двое, хотим азиатское до 7000"><button>Отправить</button></form>
<script>const id=Math.random().toString(36).slice(2),add=(t,k)=>{const d=document.createElement('div');d.textContent=t;d.className=k;c.append(d);d.scrollIntoView()};
f.onsubmit=async e=>{e.preventDefault();const t=i.value.trim();if(!t)return;add(t,'u');i.value='';try{const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,text:t})});add((await r.json()).reply,'')}catch{add('Нет связи. Отправьте ещё раз.','')}}</script>'''
@app.get('/',response_class=HTMLResponse)
def index(): return PAGE
@app.post('/chat')
async def chat(r:Request):
    j=await r.json();return {'reply':reply(S.setdefault(j['id'],{}),j['text'][:500])}
@app.get('/webhook')
def verify(r:Request):
    p=r.query_params
    ok=os.getenv('VERIFY_TOKEN') and p.get('hub.verify_token')==os.getenv('VERIFY_TOKEN')
    return PlainTextResponse(p.get('hub.challenge','') if ok else 'forbidden',200 if ok else 403)
@app.post('/webhook')
async def hook(r:Request):
    j=await r.json()
    for e in j.get('entry',[]):
        for ch in e.get('changes',[]):
            for m in ch.get('value',{}).get('messages',[]):
                if m.get('type')!='text': continue
                text=reply(S.setdefault(m['from'],{}),m['text']['body'][:500])
                async with httpx.AsyncClient() as c:
                    await c.post(f"https://graph.facebook.com/v23.0/{os.getenv('PHONE_ID')}/messages",headers={'Authorization':f"Bearer {os.getenv('WA_TOKEN')}"},json={'messaging_product':'whatsapp','to':m['from'],'text':{'body':text}})
    return {'ok':True}
