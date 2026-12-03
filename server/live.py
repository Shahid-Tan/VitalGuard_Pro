"""Bounded, single-process synthetic ICU service. No real patient data."""
import asyncio
import hashlib
import math
import re
import secrets
import threading
import time
from copy import deepcopy
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StrictInt, Field
from typing import Literal
if __package__:
    from .live_store import configured_store
    from . import care
    from .trend_lab import summarize as lab_summary, describe as lab_describe
    from .vita_router import route as vita_intent, general_chat
else:
    from live_store import configured_store
    import care
    from trend_lab import summarize as lab_summary, describe as lab_describe
    from vita_router import route as vita_intent, general_chat

router = APIRouter(prefix="/api/v1/live")
MODEL = "VG-TREND-1 · educational heuristic"
MAX_SESSIONS = 16
IDLE_SECONDS = 1800
MAX_BEDS = 100
MAX_ALERTS = 500
SPECS = (("hr","Heart rate",60,100,30),("spo","Oxygen saturation",95,100,8),
         ("sys","Systolic pressure",100,140,25),("temp","Temperature",36,37.5,2),
         ("rr","Respiratory rate",12,20,12))

def jsround(n):
    return math.floor(n + .5)

def clamp(x):
    return max(0, min(1, x))

def assess(p):
    absolute = trend = valid = trend_count = 0
    contributions, reasons, changes = {}, [], []
    for key, label, lo, hi, scale in SPECS:
        v = p.get(key)
        if type(v) not in (int,float) or not math.isfinite(v):
            continue
        valid += 1
        a = clamp(max(lo-v,v-hi,0)/scale)
        hist = [x[key] for x in p.get("history",[])[-10:]
                if type(x.get(key)) in (int,float) and math.isfinite(x[key])]
        t = 0
        if len(hist) >= 5:
            trend_count += 1
            baseline = sum(hist[:3])/3
            t = clamp(max(0,max(lo-v,v-hi,0)-max(lo-baseline,baseline-hi,0))/scale)
            changes.append(dict(label=label,delta=jsround((v-baseline)*10)/10))
        absolute += a
        trend += t
        points = jsround((15*a+4*t)*10)/10
        contributions[label] = points
        if points:
            reasons.append((points, f"{label} outside demo reference or worsening (+{points:g})"))
    risk = min(100,jsround(5+15*absolute+4*trend))
    return dict(risk=risk, score=min(9,jsround(absolute*2)),
                status="critical" if risk>=55 else "watch" if risk>=25 else "stable",
                anomaly=min(100,jsround(trend*20)), contributions=contributions,
                reasons=[s for _,s in sorted(reasons,key=lambda x:-x[0])], changes=changes,
                coverage=valid,trendCount=trend_count,ready=valid==5,method="VG-TREND-1")

def bed(i,tick=0):
    p=dict(id=i,name=f"Patient P{i:03d}",ward="ICU East" if i<=6 else "ICU West" if i<=12 else f"ICU {(i+5)//6}",
           hr=76+(i-1)%7,spo=98,sys=120+(i-1)%5,dia=78,temp=36.8,rr=16,
           oxygen=False,confusion=False,volume=160+(i-1)%12*5,rate=40,
           history=[],scenario="normal",elapsed=0,lead=None,watch_at=None)
    p.update(twin_id=secrets.token_hex(8),profile=['balanced','variable pulse','variable pressure','variable oxygen'][ (i-1)%4 ],baseline_hr=78+i%6)
    care.initialize(p,tick)
    p.update(assess(p))
    return p

def stamp():
    return datetime.now(timezone.utc).isoformat()

class Workspace:
    def __init__(self, now):
        self.run_id=secrets.token_hex(16)
        self.beds=[bed(i) for i in range(1,13)]
        self.alerts=[]
        self.events=[]
        self.tick=0
        self.revision=0
        self.speed=1
        self.paused=False
        self.clock=now
        self.touched=now
        self.alert_id=0
        self.replay=[]
        self.saved_revision=-1
        self.storage='volatile single-process memory'

    def log(self, category, message):
        self.events.insert(0,dict(time=stamp(),tick=self.tick,category=category,message=message))
        del self.events[MAX_ALERTS:]

    def alert(self,p,kind,message):
        group="pump" if kind=="pump" else "vitals"
        a=next((x for x in self.alerts if x["bed"]==p["id"] and x["group"]==group and not x["resolved"]),None)
        if a:
            if a["kind"]!=kind:
                a.update(kind=kind,ack=False)
            a["message"]=message
        else:
            self.alert_id+=1
            self.alerts.insert(0,dict(id=self.alert_id,bed=p["id"],kind=kind,group=group,
                                      message=message,time=stamp(),tick=self.tick,ack=False,resolved=False))
            del self.alerts[MAX_ALERTS:]

    def resolve(self,p,group):
        for a in self.alerts:
            if a["bed"]==p["id"] and a["group"]==group:
                a["resolved"]=True

    def step(self):
        self.tick+=1
        for p in self.beds:
            p["elapsed"]+=1
            e=p["elapsed"]
            f={"deterioration":min(1,e/30),"critical":min(1,e/4),
               "recovery":max(0,p.get("recovery_start",0)*(1-e/12))}.get(p["scenario"],0)
            p["severity"]=f
            p.update(hr=jsround(p.get('baseline_hr',78+p['id']%6)+50*f+math.sin(self.tick+p['id'])*(4 if p.get('profile')=='variable pulse' else 2)),
                     spo=jsround(98-11*f+(math.sin(self.tick/3+p['id'])*.6 if p.get('profile')=='variable oxygen' else 0)),sys=jsround(122-43*f+(math.sin(self.tick/4+p['id'])*3 if p.get('profile')=='variable pressure' else 0)),dia=jsround(78-22*f),
                     temp=jsround((36.8+2.4*f)*10)/10,rr=jsround(16+16*f))
            old=p["status"]
            p.update(assess(p))
            if p["status"]=="stable":
                p["watch_at"]=None
                self.resolve(p,"vitals")
            else:
                if old=="stable" and p["status"]=="watch":
                    p.update(watch_at=self.tick,lead=None)
                if old!="critical" and p["status"]=="critical" and p["watch_at"] is not None:
                    p["lead"]=self.tick-p["watch_at"]
                    p["watch_at"]=None
                self.alert(p,p["status"]," · ".join(p["reasons"][:2]) or "Synthetic vital trend alert")
            if p["scenario"]=="low_pump" and e==1:
                p["volume"]=12
            p["volume"]=max(0,p["volume"]-p["rate"]/3600)
            if p["volume"]<=20:
                self.alert(p,"pump","Virtual reservoir low")
            else:
                self.resolve(p,"pump")
            p["history"].append(dict(t=self.tick,**{k:p[k] for k in ("hr","spo","sys","dia","temp","rr")}))
            del p["history"][:-10]
        if self.tick%5==0:
            self.replay.append(dict(tick=self.tick,beds=[{k:p[k] for k in ('id','twin_id','hr','spo','sys','dia','temp','rr','risk','status')} for p in self.beds]))
            del self.replay[:-120]
        self.revision+=1

    def advance(self, now):
        # One authoritative clock, irrespective of number of viewers.
        # Bound catch-up after a suspended host to avoid CPU bursts.
        elapsed=max(0,int(now-self.clock))
        if elapsed:
            self.clock=now if elapsed>5 else self.clock+elapsed
            if not self.paused:
                for _ in range(min(elapsed,5)*self.speed):
                    self.step()
        self.touched=now

    def snapshot(self):
        return dict(run_id=self.run_id,revision=self.revision,tick=self.tick,
                    paused=self.paused,speed=self.speed,model=MODEL,server_time=stamp(),
                    scope="synthetic educational simulation",storage=self.storage,
                    beds=[{**deepcopy(p),"care":care.tasks(p,self.tick)} for p in self.beds],alerts=deepcopy(self.alerts),events=deepcopy(self.events),
                    care_clock=care.demo_time(self.tick),care_reminders=care.reminders(self.beds,self.tick))

    def checkpoint(self):
        return {**self.snapshot(), 'beds':deepcopy(self.beds),'replay':self.replay,'alert_id':self.alert_id}

    @classmethod
    def restore(cls,payload,now):
        w=cls(now)
        for k in ('run_id','revision','tick','paused','speed','beds','alerts','events','replay','alert_id'):
            if k in payload:setattr(w,k,payload[k])
        for p in w.beds:
            care.initialize(p,w.tick)
        w.saved_revision=w.revision
        return w

class Action(BaseModel):
    model_config=ConfigDict(extra="forbid")
    action:Literal["scenario","pause","speed","resize","refill","ack","reset","care_complete","care_profile","care_save","care_cancel"]
    bed:StrictInt|None=None
    value:StrictInt|Literal["normal","deterioration","critical","recovery","low_pump"]|None=None
    alert_id:StrictInt|None=None
    task_id:StrictInt|None=None
    twin_id:str|None=None
    name:str|None=Field(default=None,max_length=80)
    age:StrictInt|None=None
    condition:str|None=Field(default=None,max_length=160)
    notes:str|None=Field(default=None,max_length=240)
    kind:Literal['meal','medication','routine']|None=None
    label:str|None=Field(default=None,max_length=100)
    due:StrictInt|None=None

class Registry:
    def __init__(self):
        self.lock=threading.RLock()
        self.sessions={}
        self.store=configured_store()
    def save(self,key,w,force=False):
        if self.store and (force or w.revision-w.saved_revision>=5):
            try:
                self.store.save(key,w.checkpoint())
            except Exception as exc:
                raise HTTPException(503,'Live checkpoint storage unavailable') from exc
            w.saved_revision=w.revision
    def get(self,key,create=False):
        now=time.monotonic()
        for wid,w in list(self.sessions.items()):
            if now-w.touched>IDLE_SECONDS:
                del self.sessions[wid]
        w=self.sessions.get(key)
        if w is None:
            try:
                saved=self.store.load(key) if self.store else None
            except Exception as exc:
                raise HTTPException(503,'Live checkpoint storage unavailable') from exc
            if saved is None and not create:
                raise HTTPException(404,"Join the synthetic workspace first.")
            if len(self.sessions)>=MAX_SESSIONS:
                raise HTTPException(429,"Live demo capacity reached.")
            w=Workspace.restore(saved,now) if saved else Workspace(now)
            if self.store:
                w.storage=self.store.label
                self.save(key,w,True)
            self.sessions[key]=w
        w.advance(now)
        self.save(key,w)
        return w

registry=Registry()

def key_id(header):
    m=re.fullmatch(r"Bearer ([a-f0-9]{64})",header or "")
    if not m:
        raise HTTPException(401,"A private live workspace key is required.")
    return hashlib.sha256(m.group(1).encode("ascii")).hexdigest()

def response(w):
    return JSONResponse(w.snapshot(),headers={"Cache-Control":"no-store"})

@router.post("/join")
def join(request:Request):
    key=key_id(request.headers.get("authorization"))
    with registry.lock:
        return response(registry.get(key,True))

@router.get("/state")
def state(request:Request):
    key=key_id(request.headers.get("authorization"))
    with registry.lock:
        return response(registry.get(key))

def apply(w,a):
    p=next((p for p in w.beds if p["id"]==a.bed),None)
    if a.action=="scenario":
        if p is None or a.value not in ("normal","deterioration","critical","recovery","low_pump"):
            raise HTTPException(422,"Select an active bed and allowed scenario.")
        p.update(scenario=a.value,elapsed=0,recovery_start=p.get("severity",0))
    elif a.action=="resize":
        if type(a.value) is not int or not 1<=a.value<=MAX_BEDS:
            raise HTTPException(422,"Bed count must be 1–100.")
        n=a.value
        w.beds=w.beds[:n]+[bed(i,w.tick) for i in range(len(w.beds)+1,n+1)]
        for alert in w.alerts:
            if alert["bed"]>n:
                alert["resolved"]=True
    elif a.action=="speed":
        if type(a.value) is not int or a.value not in (1,2,4):
            raise HTTPException(422,"Allowed speeds: 1, 2, 4.")
        w.speed=a.value
    elif a.action=="pause":
        w.paused=not w.paused
    elif a.action=="refill":
        if p is None:
            raise HTTPException(422,"Select an active bed.")
        p["volume"]=250
        w.resolve(p,"pump")
    elif a.action=="ack":
        alert=next((x for x in w.alerts if x["id"]==a.alert_id and not x["resolved"]),None)
        if alert is None:
            raise HTTPException(404,"Active alert not found.")
        alert["ack"]=True
    elif a.action in ("care_profile","care_save","care_cancel"):
        if p is None or a.twin_id!=p["twin_id"]:
            raise HTTPException(409,"Virtual patient changed; refresh")
        if a.action=="care_profile":
            if not a.name or not a.name.strip() or a.age is None or not 18<=a.age<=120 or not a.condition or not a.condition.strip():
                raise HTTPException(422,"Provide a fictional name, adult age 18–120 and recorded condition")
            p.update(name=a.name.strip(),age=a.age,condition=a.condition.strip(),notes=(a.notes or "").strip())
        else:
            task=next((t for t in p["care"] if t["id"]==a.task_id),None)
            if a.task_id is not None and task is None:
                raise HTTPException(404,"Care activity not found")
            if task and (task["completed_tick"] is not None or task.get("cancelled")):
                raise HTTPException(409,"Recorded history cannot be edited")
            if a.action=="care_cancel":
                if not task:raise HTTPException(422,"Select a care activity")
                task["cancelled"]=True
                task["cancelled_tick"]=w.tick
            else:
                if not a.label or not a.label.strip() or not a.kind or a.due is None or not w.tick<=a.due<=w.tick+10080:
                    raise HTTPException(422,"Enter a fictional activity and a future demo time within seven demo days")
                if task:
                    task.update(kind=a.kind,label=a.label.strip(),due=a.due)
                else:
                    if len(p["care"])>=24:raise HTTPException(409,"24 activities per virtual patient maximum; reset the training run to clear history")
                    p["care"].append(dict(id=max((t["id"] for t in p["care"]),default=0)+1,kind=a.kind,label=a.label.strip(),due=a.due,completed_tick=None))
        w.log("Care plan",f"Bed {p['id']} · {a.action} · fictional record updated")
    elif a.action=="care_complete":
        if p is None or a.twin_id!=p["twin_id"]:
            raise HTTPException(409,"Virtual patient changed; refresh the schedule")
        task=next((x for x in p["care"] if x["id"]==a.task_id),None)
        if task is None:raise HTTPException(404,"Care activity not found")
        if task["completed_tick"] is not None or task.get("cancelled"):raise HTTPException(409,"Already recorded or cancelled")
        if w.tick<task["due"]:raise HTTPException(409,"Activity is not yet due in the demo clock")
        task["completed_tick"]=w.tick
        w.log("Care completion",f"Bed {p['id']} · {task['label']} · demo completion recorded")
    elif a.action=="reset":
        w.beds=[bed(i) for i in range(1,len(w.beds)+1)]
        w.alerts=[]
        w.events=[]
        w.tick=0
        w.replay=[]
        w.run_id=secrets.token_hex(16)
    w.log("Live simulation",a.action+ (f" · Bed {a.bed}" if a.bed else ""))
    w.revision+=1

@router.post("/action")
def action(request:Request, a:Action):
    key=key_id(request.headers.get("authorization"))
    with registry.lock:
        w=registry.get(key)
        apply(w,a)
        registry.save(key,w,True)
        return response(w)

@router.get("/replay/{bed_id}")
def replay(bed_id:int,request:Request):
    key=key_id(request.headers.get("authorization"))
    with registry.lock:
        w=registry.get(key)
        if not 1<=bed_id<=MAX_BEDS:
            raise HTTPException(422,"Invalid virtual bed")
        rows=[dict(tick=f["tick"],**p) for f in w.replay for p in f["beds"] if p["id"]==bed_id]
        return JSONResponse(dict(run_id=w.run_id,rows=rows),headers={"Cache-Control":"no-store"})

@router.get("/trend-lab/{bed_id}")
def trend_lab(bed_id:int,request:Request,language:Literal["en","hi","kn"]="en"):
    key=key_id(request.headers.get("authorization"))
    with registry.lock:
        w=registry.get(key)
        p=next((p for p in w.beds if p["id"]==bed_id),None)
        if p is None:
            raise HTTPException(404,"Virtual bed not active")
        metrics=lab_summary(p.get("history",[]))
        return JSONResponse(dict(run_id=w.run_id,tick=w.tick,bed=bed_id,
            twin_id=p["twin_id"],method="VG-LAB-2 robust descriptive statistics",
            metrics=metrics,language=language,summary=lab_describe(metrics,language),
            scope="synthetic educational only; no prediction or clinical interpretation"),
            headers={"Cache-Control":"no-store"})

def handover(w):
    ordered=sorted(w.beds,key=lambda p:(-p["risk"],p["id"]))
    return dict(run_id=w.run_id,tick=w.tick,generated_at=stamp(),
                counts={s:sum(p["status"]==s for p in w.beds) for s in ("stable","watch","critical")},
                priority=[{k:p[k] for k in ("id","twin_id","status","risk","reasons")} for p in ordered if p["status"]!="stable"],
                active_alerts=[a for a in w.alerts if not a["resolved"]],care_clock=care.demo_time(w.tick),care_reminders=care.reminders(w.beds,w.tick),scope="synthetic educational summary")

@router.get("/handover")
def handover_endpoint(request:Request):
    key=key_id(request.headers.get("authorization"))
    with registry.lock:
        return JSONResponse(handover(registry.get(key)),headers={"Cache-Control":"no-store"})

class VitaQuestion(BaseModel):
    model_config=ConfigDict(extra="forbid")
    message: str
    bed: StrictInt|None=None
    context_bed:StrictInt|None=None
    context_twin:str|None=Field(default=None,max_length=32)

@router.post("/vita")
def vita(request:Request,q:VitaQuestion):
    key=key_id(request.headers.get("authorization"))
    if not 1<=len(q.message)<=500:raise HTTPException(422,"Question length must be 1–500 characters")
    msg=q.message.lower()
    schedule_query=bool(re.search(r"schedule|timetable|reminder|meal|breakfast|lunch|dinner|next medication|tablet.*time|care activit",msg))
    blocked=bool(re.search(r"dosage|dose|diagnos|treat|prescrib|real patient|should.*(take|eat|give)|what.*medication",msg))
    # Authenticate existing workspace before an optional local model call; do not hold lock during inference.
    with registry.lock:
        registry.get(key)
    if msg.startswith("general:"):
        # Explicitly separate model conversation from the grounded patient-data path.
        question=q.message.split(":",1)[1].strip()
        sensitive=blocked or bool(re.search(r"\b(patient|bed|medical|medicine|health|illness|disease|symptom|drug|tablet|medication|meal|diet|hospital|icu|blood pressure|oxygen)\b",question.lower()))
        reply=None if sensitive or not question else general_chat(question)
        with registry.lock:
            w=registry.get(key)
            return JSONResponse(dict(reply=("General conversation, not verified clinical information: "+reply) if reply else ("General chat does not handle patient or clinical questions. Ask the grounded Vita care assistant instead." if sensitive else "The optional local general-chat model is unavailable. Configure VG_VITA_GENERAL_MODEL and a running local Ollama instance."),run_id=w.run_id,tick=w.tick,context_bed=q.context_bed,context_twin=q.context_twin,mode="Optional local nonclinical chat" if reply else "Safe fallback"),headers={"Cache-Control":"no-store"})
    intent=vita_intent(q.message) if not blocked else None
    with registry.lock:
        w=registry.get(key)
        match=re.search(r"bed\s*0*(\d+)",msg)
        requested=int(match.group(1)) if match else ((intent or {}).get("bed") or q.bed)
        p=next((p for p in w.beds if p["id"]==requested),None)
        # Follow-up context belongs to the requesting browser, not shared staff state.
        if not match and q.context_bed is not None and re.search(r"\b(his|her|their|that patient|same patient|he|she|they|what about|when|how old)\b",msg):
            p=next((b for b in w.beds if b["id"]==q.context_bed and b["twin_id"]==q.context_twin),None)
        if not match:
            named=[b for b in w.beds if len(b["name"])>=3 and b["name"].lower() in msg]
            if len(named)==1:p=named[0]
        h=handover(w)
        if blocked:
            reply="Vita only summarizes fictional observations. It cannot diagnose, recommend treatment or control medical devices."
        elif re.fullmatch(r"(hi|hello|hey|good morning|good evening)[!. ]*",msg):
            reply="Hello! I'm Vita, your virtual ICU companion. How are you today?"
        elif re.search(r"how are you|how is it going",msg):
            reply="I'm ready to help, thanks for asking. How are you doing?"
        elif re.fullmatch(r"(i am |i'm |im )?(fine|good|great|okay|well)[!. ]*",msg):
            reply="Glad to hear that. Would you like a ward overview or a particular virtual patient's care timetable?"
        elif re.search(r"thank(s| you)",msg):
            reply="You're welcome! Ask me about any fictional patient or their recorded care plan."
        elif match and p is None:
            reply="That virtual bed is not active. Please select an existing bed."
        elif p and re.search(r"\b(trend lab|statistical trend|unusual pattern)\b",msg):
            reply=f"Bed {p['id']} at demo tick {w.tick}: "+lab_describe(lab_summary(p.get("history",[])))
        elif schedule_query and p:
            entries=sorted(care.tasks(p,w.tick),key=lambda t:t["due"])
            if re.search(r"meal|breakfast|lunch|dinner",msg):
                entries=[t for t in entries if t["kind"]=="meal"]
            elif re.search(r"medication|tablet",msg):
                entries=[t for t in entries if t["kind"]=="medication"]
            if "next" in msg:
                entries=[t for t in entries if t["state"] in ("upcoming","due","overdue")][:1]
            reply=f"{p['name']}, Bed {p['id']}, fictional care timetable ({care.demo_time(w.tick)}): "+"; ".join(f"{a['label']} at {a['due_time']} ({a['state']})" for a in entries) + ("" if entries else "No matching recorded activities.") + ". This is a demo record, not treatment advice."
        elif re.search(r"alert|handover|overview|summary|ward",msg) or (intent or {}).get("intent")=="overview":
            reply=f"Tick {w.tick}: {len(w.beds)} virtual beds; "+", ".join(f"{v} {k}" for k,v in h["counts"].items())+f". {len(h['active_alerts'])} active synthetic vital alerts and {len(h['care_reminders'])} due or overdue care checks."
        elif p or re.search(r"highest|priority|risk",msg) or (intent or {}).get("intent") in ("bed","priority"):
            p=max(w.beds,key=lambda p:p["risk"]) if re.search(r"highest|priority",msg) or (intent or {}).get("intent")=="priority" else (p or max(w.beds,key=lambda p:p["risk"]))
            reply=f"Bed {p['id']} at tick {w.tick}: {p['name']}, age {p['age']}, {p['condition']}; {p['status']}, demo risk {p['risk']}/100, HR {p['hr']}, SpO2 {p['spo']}%, BP {p['sys']}/{p['dia']}. Contributors: "+("; ".join(p["reasons"]) or "none elevated")+"."
        else:
            reply="Ask about the shared ward, alerts, highest demo risk or a specific virtual bed."
        return JSONResponse(dict(reply=reply,run_id=w.run_id,tick=w.tick,context_bed=p["id"] if p else None,context_twin=p["twin_id"] if p else None,mode="Local LLM intent + deterministic synthetic summary" if intent else "Grounded read-only synthetic summary; deterministic fallback"),headers={"Cache-Control":"no-store"})

@router.delete("/workspace")
def remove_workspace(request:Request):
    key=key_id(request.headers.get("authorization"))
    with registry.lock:
        if registry.store:registry.store.delete(key)
        registry.sessions.pop(key,None)
    return {"deleted":True}

@router.websocket("/stream")
async def stream(ws:WebSocket):
    # Browser sends the credential in the first message, never a URL.
    await ws.accept()
    try:
        credential=await asyncio.wait_for(ws.receive_text(),timeout=5)
        key=key_id("Bearer "+credential)
        while True:
            with registry.lock:
                payload=registry.get(key).snapshot()
            await ws.send_json(payload)
            await asyncio.sleep(1)
    except (HTTPException,asyncio.TimeoutError):
        await ws.close(code=1008)
    except (WebSocketDisconnect,RuntimeError,OSError):
        pass
