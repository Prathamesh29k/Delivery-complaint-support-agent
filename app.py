import os, threading, time, uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from agent import T, mask, reply
from tms import TMS, TMSError

app, C = FastAPI(), {}

def log(c, who, text): c["timeline"].append({"at": time.time(), "who": who, "text": mask(text)})

def get(i):
    if i not in C: raise HTTPException(404, "unknown conversation")
    return C[i]

def start(b):
    awb, key = b.get("awb"), b.get("tms_api_key") or os.getenv("TMS_API_KEY")
    if not awb or not key: raise HTTPException(400, "awb and tms_api_key are needed")
    try: s = TMS(key).call("GET", f"/v1/shipments/{awb}")
    except TMSError as e: raise HTTPException(502, str(e))
    raw = str(s.get("language") or (s.get("customer") or {}).get("language") or "en").lower()
    lang = {"hi": "hi", "hindi": "hi", "ta": "ta", "tamil": "ta", "hinglish": "hinglish"}.get(raw, "en")
    cid = uuid.uuid4().hex
    c = C[cid] = {"awb": awb, "key": key, "lang": lang, "status": "open", "pending": None, "reminded": False, "started": time.time(), "ended": None, "timeline": []}
    hello = T[lang]["hello"].format(awb=awb); log(c, "agent", hello)
    return {"conversation_id": cid, "messages": [{"text": hello}]}

def message(i, b):
    c, text = get(i), str(b.get("text", ""))
    log(c, "customer", text)
    out = reply(c, text, TMS(c["key"]))
    for m in out: log(c, "agent", m)
    if c["status"] != "open": c["ended"] = c["ended"] or time.time()
    return {"messages": [{"text": m} for m in out]}

if os.getenv("EVAL_MODE") == "1":
    @app.post("/api/eval/conversations")
    def eval_start(b: dict): return start(b)
    @app.post("/api/eval/conversations/{i}/messages")
    def eval_msg(i: str, b: dict): return message(i, b)

@app.post("/api/chat")
def chat_start(b: dict): return start(b)
@app.post("/api/chat/{i}")
def chat_msg(i: str, b: dict): return message(i, b)

def auth(token):
    if token != os.getenv("OPS_TOKEN", "demo"): raise HTTPException(401, "wrong ops token")

def remind(c):
    if c["status"] == "open" and not c["reminded"]:
        c["reminded"] = True; log(c, "agent", T[c["lang"]]["remind"].format(awb=c["awb"])); return True

def remind_loop():
    wait = float(os.getenv("REMIND_MINUTES", "30")) * 60
    while True:
        time.sleep(30)
        for c in list(C.values()):
            if time.time() - c["timeline"][-1]["at"] > wait and c["timeline"][-1]["who"] == "agent": remind(c)

threading.Thread(target=remind_loop, daemon=True).start()

@app.post("/api/poll")
def poll(token: str = "", limit: int = 10):
    auth(token); key = os.getenv("TMS_API_KEY")
    if not key: raise HTTPException(400, "set TMS_API_KEY")
    seen, new = {c["awb"] for c in C.values()}, 0
    try:
        for n in TMS(key).open_ndrs():
            if new >= limit: break
            if n.get("awb") and n["awb"] not in seen: start({"awb": n["awb"]}); seen.add(n["awb"]); new += 1
    except TMSError as e: raise HTTPException(502, str(e))
    return {"started": new}

@app.get("/api/ops")
def ops(token: str = ""):
    auth(token)
    done = [c for c in C.values() if c["status"] in ("resolved", "rto")]
    n = len(C) or 1
    return {"metrics": {"contacted": len(C), "resolved": len(done), "rto_cost_avoided_estimate_rs": 150 * sum(c["status"] == "resolved" for c in C.values()), "fake_attempt_claims": sum(bool(c.get("flag")) for c in C.values()), "rescued_pct": round(100 * sum(c["status"] == "resolved" for c in C.values()) / n, 1),
            "avg_minutes": round(sum(c["ended"] - c["started"] for c in done) / 60 / (len(done) or 1), 1)},
            "rows": [{"id": i, "awb": c["awb"], "status": c["status"], "lang": c["lang"], "flag": c.get("flag"), "timeline": c["timeline"]} for i, c in C.items()]}

@app.post("/api/ops/{i}/{action}")
def act(i: str, action: str, b: dict, token: str = ""):
    auth(token); c = get(i)
    if action == "takeover": c["status"] = "human"; log(c, "ops", "takeover")
    elif action == "send" and c["status"] == "human": log(c, "ops", str(b.get("text", "")))
    elif action == "remind" and remind(c): pass
    else: raise HTTPException(409, "not allowed now")
    return {"ok": True}

STYLE = "<meta name=viewport content='width=device-width,initial-scale=1'><style>:root{color-scheme:light dark}body{font:16px system-ui;max-width:720px;margin:auto;padding:16px}input,button,select{font:inherit;padding:8px;margin:2px}pre{white-space:pre-wrap;border-bottom:1px solid gray;padding:8px}</style>"

@app.get("/", response_class=HTMLResponse)
def chat_page():
    return STYLE + """<h2>Dellivery chat</h2><input id=a placeholder=AWB><input id=k type=password placeholder='TMS key'><button onclick=go()>Start chat</button><pre id=log></pre><input id=t placeholder=Message><button onclick=send()>Send</button>
<script>let id;const post=(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(r=>r.json());
const show=(w,x)=>log.textContent+=w+': '+x+'\\n';const out=d=>d.messages?d.messages.forEach(m=>show('Agent',m.text)):show('Error',d.detail);
async function go(){const d=await post('/api/chat',{awb:a.value,tms_api_key:k.value});id=d.conversation_id;out(d)}
async function send(){if(!id)return;show('You',t.value);const x=t.value;t.value='';out(await post('/api/chat/'+id,{text:x}))}</script>"""

@app.get("/ops", response_class=HTMLResponse)
def ops_page():
    return STYLE + """<h2>Ops console</h2><input id=k type=password placeholder='Ops token'><select id=f><option value=''>All<option>open<option>resolved<option>rto<option>human<option>opted_out</select><button id=p>Fetch open NDRs</button><div id=m></div><div id=list></div>
<script>const el=(t,x)=>{const e=document.createElement(t);e.textContent=x;return e};
async function load(){if(!k.value)return;const r=await fetch('/api/ops?token='+encodeURIComponent(k.value));if(!r.ok){m.textContent='Wrong token';return}const d=await r.json();
m.textContent=Object.entries(d.metrics).map(([a,b])=>a+': '+b).join(' | ');list.replaceChildren();
for(const c of d.rows.filter(c=>!f.value||c.status==f.value)){list.append(el('pre',c.awb+' ['+c.status+', '+c.lang+(c.flag?', '+c.flag:'')+']\\n'+c.timeline.map(e=>new Date(e.at*1000).toLocaleTimeString()+' '+e.who+': '+e.text).join('\\n')));
for(const a of ['takeover','send','remind']){const b=el('button',a);b.onclick=async()=>{const body=a=='send'?{text:prompt('Message')||''}:{};await fetch(`/api/ops/${c.id}/${a}?token=`+encodeURIComponent(k.value),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});load()};list.append(b)}}}
p.onclick=async()=>{await fetch('/api/poll?token='+encodeURIComponent(k.value),{method:'POST'});load()};setInterval(load,5000);f.onchange=k.onchange=load</script>"""
