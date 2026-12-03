"""Isolated, bounded external bench telemetry. No patient data or clinical alerts."""
import hashlib
import re
import secrets
import threading
import time
from collections import deque
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictFloat, ValidationError

router=APIRouter(prefix="/api/v1/telemetry")
LOCK=threading.RLock()
SESSIONS={}
TOKENS={}
MAX_SESSIONS=16
MAX_CHANNELS=16
MAX_HISTORY=60
TTL=1800
STALE_MS=5000
MAX_BODY=2048

def clock_ms():
    return int(time.time()*1000)

def digest(s):
    return hashlib.sha256(s.encode("ascii")).hexdigest()

def prune():
    now=time.monotonic()
    for sid,s in list(SESSIONS.items()):
        if now-s["touched"]>TTL:
            for key in (s["reader"],s["writer"]):
                TOKENS.pop(key,None)
            del SESSIONS[sid]

def auth(request,role):
    m=re.fullmatch(r"Bearer ([a-f0-9]{64})",request.headers.get("authorization",""))
    if not m:
        raise HTTPException(401,"Private telemetry key required")
    prune()
    found=TOKENS.get(digest(m.group(1)))
    if not found or found[1]!=role:
        raise HTTPException(403,"Invalid or wrong-role telemetry key")
    s=SESSIONS[found[0]]
    return s

def out(data,status=200):
    return JSONResponse(data,status_code=status,headers={"Cache-Control":"no-store"})

@router.post("/session")
def create_session():
    with LOCK:
        prune()
        if len(SESSIONS)>=MAX_SESSIONS:
            raise HTTPException(429,"Bench telemetry capacity reached")
        sid=secrets.token_hex(16)
        reader,writer=secrets.token_hex(32),secrets.token_hex(32)
        s={"reader":digest(reader),"writer":digest(writer),"channels":{},"touched":time.monotonic()}
        SESSIONS[sid]=s
        TOKENS[s["reader"]]=(sid,"reader")
        TOKENS[s["writer"]]=(sid,"writer")
        return out({"read_key":reader,"write_key":writer,"scope":"external bench telemetry only","expires_after_idle_seconds":TTL},201)

class Sample(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    channel:StrictInt=Field(ge=1,le=MAX_CHANNELS)
    sequence:StrictInt=Field(ge=1,le=2**53-1)
    measured_at_ms:StrictInt=Field(ge=1,le=2**53-1)
    hr:StrictInt|None=Field(default=None,ge=0,le=300)
    spo:StrictInt|None=Field(default=None,ge=0,le=100)
    sys:StrictInt|None=Field(default=None,ge=0,le=350)
    dia:StrictInt|None=Field(default=None,ge=0,le=300)
    temp:StrictFloat|StrictInt|None=Field(default=None,ge=0,le=60)
    rr:StrictInt|None=Field(default=None,ge=0,le=150)

@router.post("/sample")
async def sample(request:Request):
    # Authenticate before accepting a bounded request body.
    with LOCK:
        auth(request,"writer")
    body=bytearray()
    async for part in request.stream():
        if len(body)+len(part)>MAX_BODY:
            raise HTTPException(413,"Sample too large")
        body.extend(part)
    try:
        data=Sample.model_validate_json(body)
    except (ValidationError,ValueError):
        raise HTTPException(422,"Invalid numeric bench sample")
    values=data.model_dump()
    if all(values[k] is None for k in ("hr","spo","sys","dia","temp","rr")):
        raise HTTPException(422,"At least one numeric observation required")
    now=clock_ms()
    if not now-60000<=data.measured_at_ms<=now+2000:
        raise HTTPException(422,"Sender timestamp outside allowed clock window")
    with LOCK:
        s=auth(request,"writer")
        ch=s["channels"].get(data.channel)
        mono=time.monotonic()
        if ch:
            prev=ch["samples"][-1]
            if data.sequence<=prev["sequence"] or data.measured_at_ms<prev["measured_at_ms"]:
                raise HTTPException(409,"Duplicate or out-of-order sample")
            if mono-ch["received_mono"]<0.20:
                raise HTTPException(429,"Maximum five samples/second/channel")
        else:
            ch={"samples":deque(maxlen=MAX_HISTORY)}
            s["channels"][data.channel]=ch
        entry={**values,"received_at_ms":now}
        ch["samples"].append(entry)
        ch["received_mono"]=mono
        s["touched"]=mono
        return out({"accepted":True,"channel":data.channel,"sequence":data.sequence,"received_at_ms":now},201)

@router.get("/state")
def state(request:Request):
    with LOCK:
        s=auth(request,"reader")
        now=clock_ms()
        mono=time.monotonic()
        s["touched"]=mono
        channels=[]
        for channel,ch in sorted(s["channels"].items()):
            latest=ch["samples"][-1]
            age=max(0,int((mono-ch["received_mono"])*1000))
            measurement_age=max(0,now-latest["measured_at_ms"])
            channels.append({"channel":channel,"latest":latest,"age_ms":age,"measurement_age_ms":measurement_age,"stale":max(age,measurement_age)>=STALE_MS,"history":list(ch["samples"])})
        return out({"source":"external_sender_unverified","scope":"nonclinical bench telemetry","server_time_ms":now,"stale_after_ms":STALE_MS,"channels":channels})

@router.delete("/session")
def delete_session(request:Request):
    with LOCK:
        s=auth(request,"writer")
        sid=TOKENS[s["writer"]][0]
        for key in (s["reader"],s["writer"]):
            TOKENS.pop(key,None)
        del SESSIONS[sid]
        return out({"deleted":True})
