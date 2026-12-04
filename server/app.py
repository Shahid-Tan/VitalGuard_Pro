"""VitalGuard Pro: installable educational web app and private synthetic archive."""
import hashlib
import json
import os
import re
import sqlite3
import struct
import zlib
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response, JSONResponse
from starlette.concurrency import run_in_threadpool
if __package__:
    from .live import router as live_router
    from .hospital import router as hospital_router
    from .telemetry import router as telemetry_router
    from .bench_gateway import router as bench_gateway_router
    from .quality_lab import router as quality_lab_router
else:
    from live import router as live_router
    from hospital import router as hospital_router
    from telemetry import router as telemetry_router
    from bench_gateway import router as bench_gateway_router
    from quality_lab import router as quality_lab_router

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "app" / "src" / "main" / "assets"
DB_PATH = Path(os.environ.get("VITALGUARD_DB", str(ROOT / "server" / "data" / "vitalguard.sqlite3")))
MAX_ROWS = 3600
MAX_BODY = 2_000_000
app = FastAPI(title="VitalGuard Pro — synthetic archive", docs_url=None, redoc_url=None, openapi_url=None)

app.include_router(live_router)
app.include_router(hospital_router)
app.include_router(telemetry_router)
app.include_router(bench_gateway_router)
app.include_router(quality_lab_router)

@app.middleware('http')
async def bench_no_cache(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith('/api/v1/bench-gateway/'):
        response.headers['Cache-Control'] = 'no-store'
    return response

@app.get('/bench-gateway')
def bench_gateway_page():
    return FileResponse(ROOT / 'server' / 'bench_gateway.html', headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY'})

@app.get('/judge-demo')
def judge_demo_page():
    return FileResponse(ROOT / 'server' / 'judge_demo.html', headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff'})

@app.get('/quality-lab')
def quality_lab_page():
    return FileResponse(ROOT / 'server' / 'quality_lab.html', headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff'})

@app.get("/api/version")
def version():
    return JSONResponse({"version":"8.4.0","scope":"synthetic training only","features":["patient_profiles","care_timetable","care_reminders","contextual_vita","external_bench_telemetry","bench_gateway","synthetic_ecg_waveform","experimental_trend_lab","training_ward_management","judge_demo_mode","signal_quality_lab","patient_record_tracker","stability_recovery","sqlite_backup_tool"]},headers={"Cache-Control":"no-store"})

@app.get("/telemetry")
def telemetry_page():
    return FileResponse(ROOT / "server" / "telemetry.html", headers={"Cache-Control":"no-store","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY"})

@app.get('/hospital')
def hospital_portal():
    return FileResponse(ROOT / 'server' / 'hospital.html', headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff'})

@app.get("/live")
def live_dashboard():
    return FileResponse(ROOT / "server" / "live.html", headers={"Cache-Control":"no-store", "Referrer-Policy":"no-referrer"})

SCHEMA = """
CREATE TABLE IF NOT EXISTS workspaces (
  id TEXT PRIMARY KEY, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS vitals (
  workspace TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
  run_id TEXT NOT NULL, tick INTEGER NOT NULL, bed INTEGER NOT NULL,
  recorded_at REAL NOT NULL, hr REAL NOT NULL, spo REAL NOT NULL,
  sys REAL NOT NULL, dia REAL NOT NULL, temp REAL NOT NULL,
  rr REAL NOT NULL, score REAL NOT NULL, risk REAL NOT NULL, status TEXT NOT NULL,
  PRIMARY KEY(workspace, run_id, tick, bed)
);
CREATE INDEX IF NOT EXISTS archive_time ON vitals(workspace, recorded_at DESC);
"""
FIELDS = ("run_id","tick","bed","recorded_at","hr","spo","sys","dia","temp","rr","score","risk","status")
BOUNDS = {"recorded_at": (0, 4102444800), "hr": (0,300), "spo": (0,100),
          "sys": (0,350), "dia": (0,300), "temp": (0,60), "rr": (0,150),
          "score": (0,30), "risk": (0,100)}

@contextmanager
def database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA)
        with conn:
            yield conn
    finally:
        conn.close()

def workspace_id(authorization):
    m = re.fullmatch(r"Bearer ([0-9a-f]{64})", authorization or "")
    if not m:
        raise HTTPException(401, "A private workspace key is required.")
    return hashlib.sha256(m.group(1).encode("ascii")).hexdigest()

def validate_row(row):
    if not isinstance(row, dict) or set(row) != set(FIELDS):
        raise HTTPException(422, "Invalid synthetic archive record.")
    if not isinstance(row["run_id"], str) or not re.fullmatch(r"[a-f0-9]{32}", row["run_id"]):
        raise HTTPException(422, "Invalid run ID.")
    if type(row["tick"]) is not int or not 0 <= row["tick"] <= 2_000_000_000:
        raise HTTPException(422, "Invalid tick.")
    if type(row["bed"]) is not int or not 1 <= row["bed"] <= 100:
        raise HTTPException(422, "Invalid bed.")
    if row["status"] not in ("stable", "watch", "critical"):
        raise HTTPException(422, "Invalid simulation status.")
    for field, (low, high) in BOUNDS.items():
        value = row[field]
        if type(value) not in (float,int) or not low <= value <= high:
            raise HTTPException(422, "Invalid synthetic reading.")
    return tuple(row[k] for k in FIELDS)

@app.get("/")
def home():
    return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})

@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(ROOT / "server" / "manifest.webmanifest", media_type="application/manifest+json", headers={"Cache-Control":"no-cache"})

@app.get("/sw.js")
def worker():
    return FileResponse(ROOT / "server" / "sw.js", media_type="application/javascript", headers={"Cache-Control":"no-cache", "Service-Worker-Allowed":"/"})

def chunk(tag, data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)

def icon_png(size):
    # Render the approved lavender cube on a dark violet tile without extra dependencies.
    paths = [(42,25.5,56.5,34),(56.5,34,56.5,50.5),(56.5,50.5,42,58.5),
             (42,58.5,27.5,50.5),(27.5,50.5,27.5,34),(27.5,34,42,25.5),
             (27.5,34,42,42.5),(42,42.5,56.5,34),(42,42.5,42,58.5)]
    rows=bytearray()
    for j in range(size):
        rows.append(0)
        y=(j+.5)*85/size
        for i in range(size):
            x=(i+.5)*85/size
            distance=100.0
            for ax,ay,bx,by in paths:
                dx,dy=bx-ax,by-ay
                t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
                distance=min(distance,((x-ax-t*dx)**2+(y-ay-t*dy)**2)**.5)
            coverage=max(0,min(1,(1.7-distance)*size/85+.5))
            bg=(36,25,54); fg=(196,175,255)
            rows.extend(round(a+(b-a)*coverage) for a,b in zip(bg,fg))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(rows,9))+chunk(b"IEND",b"")

from functools import lru_cache
cached_icon=lru_cache(maxsize=2)(icon_png)

@app.get("/icons/icon-{size}.png")
def icon(size: int):
    if size not in (192,512):
        raise HTTPException(404)
    return Response(cached_icon(size), media_type="image/png", headers={"Cache-Control":"public, max-age=86400"})

@app.get("/api/health")
def health():
    with database() as conn:
        conn.execute("SELECT 1")
    return JSONResponse({"status":"ok","storage":"sqlite","scope":"synthetic educational archive"}, headers={"Cache-Control":"no-store"})

@app.post("/api/archive/sync")
async def sync(request: Request):
    wid=workspace_id(request.headers.get("authorization"))
    body=bytearray()
    async for part in request.stream():
        body.extend(part)
        if len(body)>MAX_BODY:
            raise HTTPException(413, "Archive exceeds limit.")
    try:
        data=json.loads(body)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise HTTPException(400,"Invalid JSON.")
    if not isinstance(data,dict) or set(data)!={"rows"} or not isinstance(data["rows"],list) or len(data["rows"])>MAX_ROWS:
        raise HTTPException(422,"Expected a bounded synthetic archive.")
    rows=[validate_row(row) for row in data["rows"]]
    return await run_in_threadpool(store_archive, wid, rows)

def store_archive(wid, rows):
    # Per-workspace bearer capability; only its hash is stored. No real identity or patient names.
    with database() as conn:
        conn.execute("INSERT OR IGNORE INTO workspaces(id) VALUES (?)",(wid,))
        conn.executemany("INSERT OR IGNORE INTO vitals(workspace,"+",".join(FIELDS)+") VALUES ("+",".join("?" for _ in range(len(FIELDS)+1))+")",[(wid,*r) for r in rows])
        conn.execute("DELETE FROM vitals WHERE workspace=? AND rowid NOT IN (SELECT rowid FROM vitals WHERE workspace=? ORDER BY recorded_at DESC, rowid DESC LIMIT ?)",(wid,wid,MAX_ROWS))
        archive=[dict(r) for r in conn.execute("SELECT "+",".join(FIELDS)+" FROM vitals WHERE workspace=? ORDER BY recorded_at,tick,bed",(wid,))]
    return JSONResponse({"rows":archive,"stored":len(archive)},headers={"Cache-Control":"no-store"})

@app.delete("/api/archive")
def delete_archive(request: Request):
    wid=workspace_id(request.headers.get("authorization"))
    with database() as conn:
        conn.execute("DELETE FROM workspaces WHERE id=?",(wid,))
    return JSONResponse({"deleted":True},headers={"Cache-Control":"no-store"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), loop="asyncio", http="h11", ws="none", lifespan="off")
