"""Isolated synthetic bench gateway. No clinical or patient data."""
import asyncio
import os
import secrets
import time
from collections import deque
from threading import RLock
from typing import Literal
from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt, FiniteFloat

router = APIRouter(prefix="/api/v1/bench-gateway")
lock = RLock()
devices = {}
MAX_DEVICES = 16
MAX_FRAMES = 60

def authorize(authorization: str | None, write=False):
    key = os.environ.get("VG_BENCH_WRITE_KEY" if write else "VG_BENCH_READ_KEY", "")
    other = os.environ.get("VG_BENCH_READ_KEY" if write else "VG_BENCH_WRITE_KEY", "")
    if len(key) < 32 or len(other) < 32 or key == other:
        raise HTTPException(503, "Bench gateway disabled")
    if not secrets.compare_digest((authorization or "").encode(), ("Bearer " + key).encode()):
        raise HTTPException(401, "Unauthorized")

class Device(BaseModel):
    model_config = ConfigDict(extra="forbid")
    device_id: str = Field(pattern=r"^bench-[0-9]{1,3}$")
    adapter: Literal["synthetic_ecg", "synthetic_numeric"]

class Frame(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sequence: StrictInt = Field(ge=0, le=2**53-1)
    measured_at_ms: StrictInt = Field(ge=0, le=2**53-1)
    sample_rate_hz: Literal[250] = 250
    samples_mv: list[FiniteFloat] = Field(min_length=250, max_length=250)

class Numeric(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sequence: StrictInt = Field(ge=0, le=2**53-1)
    measured_at_ms: StrictInt = Field(ge=0, le=2**53-1)
    hr: FiniteFloat = Field(ge=0, le=300)
    spo: FiniteFloat = Field(ge=0, le=100)

def get_device(device_id):
    if device_id not in devices:
        raise HTTPException(404, "Unknown bench device")
    return devices[device_id]

def state(d):
    age = None if d["received"] is None else max(time.monotonic()-d["received"], (int(time.time()*1000)-d["measured"])/1000)
    return {"device_id":d["device_id"], "adapter":d["adapter"],
            "status":"disconnected" if not d["enabled"] else
            ("waiting" if age is None else ("stale" if age > 5 else "receiving")),
            "last_sequence":d["sequence"], "recorded_frames":len(d["frames"]),
            "scope":"synthetic bench only"}

@router.post("/devices", status_code=201)
def register(body: Device, authorization: str | None = Header(None)):
    authorize(authorization, True)
    with lock:
        if body.device_id in devices:
            raise HTTPException(409, "Already registered")
        if len(devices) >= MAX_DEVICES:
            raise HTTPException(409, "Registry full")
        d = dict(device_id=body.device_id, adapter=body.adapter, enabled=True,
                 received=None, sequence=None, measured=None, frames=deque(maxlen=MAX_FRAMES), numeric=None)
        devices[body.device_id]=d
        return state(d)

@router.get("/devices")
def list_devices(authorization: str | None = Header(None)):
    authorize(authorization)
    with lock:
        return [state(d) for d in devices.values()]

@router.post("/devices/{device_id}/connection/{action}")
def connection(device_id: str, action: Literal["connect","disconnect"], authorization: str | None = Header(None)):
    authorize(authorization, True)
    with lock:
        d=get_device(device_id)
        d["enabled"]=action=="connect"
        d["received"]=None
        return state(d)

@router.delete("/devices/{device_id}")
def remove(device_id: str, authorization: str | None = Header(None)):
    authorize(authorization, True)
    with lock:
        get_device(device_id)
        del devices[device_id]
    return {"deleted":True}

def accept(d, body, adapter):
    if not d["enabled"] or d["adapter"] != adapter:
        raise HTTPException(409, "Disconnected or wrong adapter")
    if abs(int(time.time()*1000)-body.measured_at_ms)>30000:
        raise HTTPException(422,"Timestamp outside bench window")
    if d["sequence"] is not None and (body.sequence<=d["sequence"] or body.measured_at_ms<=d["measured"]):
        raise HTTPException(409,"Non-increasing sequence or timestamp")
    d["sequence"]=body.sequence
    d["measured"]=body.measured_at_ms
    d["received"]=time.monotonic()

@router.post("/devices/{device_id}/ecg")
def ingest(device_id: str, body: Frame, authorization: str | None = Header(None)):
    authorize(authorization, True)
    if any(abs(v)>20 for v in body.samples_mv):
        raise HTTPException(422,"Sample outside bench amplitude range")
    with lock:
        d=get_device(device_id)
        accept(d,body,"synthetic_ecg")
        d["frames"].append(body.model_dump())
        return state(d)

@router.post("/devices/{device_id}/numeric")
def numeric(device_id: str, body: Numeric, authorization: str | None = Header(None)):
    authorize(authorization, True)
    with lock:
        d=get_device(device_id)
        accept(d,body,"synthetic_numeric")
        d["numeric"]=body.model_dump()
        return state(d)

@router.get("/devices/{device_id}/numeric")
def read_numeric(device_id: str, authorization: str | None = Header(None)):
    authorize(authorization)
    with lock:
        d=get_device(device_id)
        if d["adapter"]!="synthetic_numeric":
            raise HTTPException(409,"Not a numeric adapter")
        return {"device":state(d),"sample":d["numeric"] if state(d)["status"]=="receiving" else None}

@router.get("/devices/{device_id}/latest")
def latest(device_id: str, authorization: str | None = Header(None)):
    """Return one current ECG frame, never historical data as live."""
    authorize(authorization)
    with lock:
        d=get_device(device_id)
        if d["adapter"]!="synthetic_ecg":
            raise HTTPException(409,"Not an ECG adapter")
        status=state(d)
        return {"device":status,"frame":d["frames"][-1] if status["status"]=="receiving" and d["frames"] else None}

@router.get("/devices/{device_id}/recording")
def recording(device_id: str, after: int = Query(-1, ge=-1), authorization: str | None = Header(None)):
    authorize(authorization)
    with lock:
        d=get_device(device_id)
        if d["adapter"]!="synthetic_ecg":
            raise HTTPException(409,"Not an ECG adapter")
        return {"device":state(d),"frames":[f for f in d["frames"] if f["sequence"]>after]}

@router.get("/devices/{device_id}/stream")
async def stream(device_id: str, after: int = Query(-1, ge=-1), authorization: str | None = Header(None)):
    import json
    authorize(authorization)
    with lock:
        original=get_device(device_id)
        if original["adapter"]!="synthetic_ecg":
            raise HTTPException(409,"Not an ECG adapter")
    async def events():
        cursor=after
        # Short-lived stream; clients reconnect with last sequence.
        for _ in range(30):
            try:
                authorize(authorization)
            except HTTPException:
                return
            with lock:
                d=devices.get(device_id)
                if d is not original or not d["enabled"]:
                    return
                frames=[f for f in d["frames"] if f["sequence"]>cursor]
                status=state(d)
            yield json.dumps({"device":status,"frames":frames})+"\n"
            if frames:
                cursor=frames[-1]["sequence"]
            await asyncio.sleep(1)
    return StreamingResponse(events(),media_type="application/x-ndjson",headers={"Cache-Control":"no-store"})
