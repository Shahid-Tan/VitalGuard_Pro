"""Synthetic hospital training portal. No real patient data or clinical use."""
import os, re, secrets, hashlib, hmac, sqlite3, time, threading
from contextlib import contextmanager
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt
from typing import Literal
if __package__:
    from . import live, ward_management
else:
    import live, ward_management

router=APIRouter(prefix="/api/v1/hospital")
COOKIE="vg_hospital_session"
ROLES={"admin","clinician","viewer"}
TTL=8*3600
ROUNDS=600000
LIMIT=threading.Lock()
attempts=[]
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()
def password_hash(p,salt):
    return hashlib.pbkdf2_hmac("sha256",p.encode(),bytes.fromhex(salt),ROUNDS).hex()
def throttle():
    now=time.monotonic()
    with LIMIT:
        attempts[:]=[t for t in attempts if now-t<60]
        if len(attempts)>=30:raise HTTPException(429,"Too many authentication attempts; retry later.")
        attempts.append(now)
@contextmanager
def db():
    path=Path(os.environ.get("VG_HOSPITAL_DB",str(Path(__file__).parent/"data"/"hospital.sqlite3")))
    path.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(path,timeout=10)
    c.row_factory=sqlite3.Row
    try:
        c.execute("PRAGMA foreign_keys=ON")
        c.executescript("""
        CREATE TABLE IF NOT EXISTS staff(username TEXT PRIMARY KEY, salt TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES staff(username), expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS config(name TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, stamp REAL NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL);
        """)
        with c:yield c
    finally:c.close()
def out(data,status=200):
    return JSONResponse(data,status_code=status,headers={"Cache-Control":"no-store","Referrer-Policy":"no-referrer"})
def check_mutation(request):
    if request.headers.get("x-vg-client")!="hospital":
        raise HTTPException(403,"Missing portal request header")
def audit(c,actor,event):
    c.execute("INSERT INTO audit(stamp,actor,action) VALUES (?,?,?)",(time.time(),actor,event))
    c.execute("DELETE FROM audit WHERE id NOT IN (SELECT id FROM audit ORDER BY id DESC LIMIT 2000)")
def identity(request,roles=ROLES):
    token=request.cookies.get(COOKIE,"")
    if not re.fullmatch(r"[a-f0-9]{64}",token):raise HTTPException(401,"Sign in required")
    with db() as c:
        u=c.execute("SELECT u.username,u.role FROM sessions s JOIN staff u ON u.username=s.username WHERE s.token=? AND s.expires>? AND u.enabled=1",(digest(token),time.time())).fetchone()
        if not u:raise HTTPException(401,"Session expired or revoked")
        if u["role"] not in roles:raise HTTPException(403,"Permission denied")
        return dict(u)
class Credentials(BaseModel):
    model_config=ConfigDict(extra="forbid")
    username:str=Field(min_length=3,max_length=64,pattern=r"^[a-zA-Z0-9_.-]+$")
    password:str=Field(min_length=12,max_length=128)
class Setup(Credentials):
    setup_token:str=Field(min_length=1,max_length=256)
class Staff(Credentials):
    role:Literal["admin","clinician","viewer"]
def add_staff(c,u,role):
    salt=secrets.token_hex(16)
    hashed=password_hash(u.password,salt)
    c.execute("INSERT INTO staff(username,salt,password,role) VALUES(?,?,?,?)",(u.username.lower(),salt,hashed,role))
def issue(c,user,role):
    token=secrets.token_hex(32)
    c.execute("DELETE FROM sessions WHERE expires<=?",(time.time(),))
    c.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(token),user,time.time()+TTL))
    audit(c,user,"sign in")
    r=out({"username":user,"role":role,"scope":"synthetic training only"})
    r.set_cookie(COOKIE,token,max_age=TTL,httponly=True,secure=os.environ.get("VG_HOSPITAL_LOCAL_HTTP")!="1",samesite="strict",path="/api/v1/hospital")
    return r
@router.get("/setup-status")
def setup_status():
    with db() as c:
        return out({"configured":bool(c.execute("SELECT 1 FROM staff LIMIT 1").fetchone()),"setup_enabled":bool(os.environ.get("VG_HOSPITAL_SETUP_TOKEN"))})
@router.post("/setup")
def setup(request:Request,u:Setup):
    check_mutation(request);throttle()
    expected=os.environ.get("VG_HOSPITAL_SETUP_TOKEN","")
    if len(expected)<32 or not hmac.compare_digest(expected.encode(),u.setup_token.encode()):
        raise HTTPException(403,"Setup unavailable or invalid token")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM staff LIMIT 1").fetchone():raise HTTPException(409,"Already configured")
        add_staff(c,u,"admin")
        c.execute("INSERT INTO config VALUES('workspace',?)",(secrets.token_hex(32),))
        audit(c,u.username.lower(),"initial administrator created")
        return issue(c,u.username.lower(),"admin")
@router.post("/login")
def login(request:Request,u:Credentials):
    check_mutation(request);throttle()
    with db() as c:
        row=c.execute("SELECT * FROM staff WHERE username=?",(u.username.lower(),)).fetchone()
        actual=password_hash(u.password,row["salt"] if row else "0"*32)
        if not row or not hmac.compare_digest(actual,row["password"]) or not row["enabled"]:
            raise HTTPException(401,"Invalid credentials")
        return issue(c,row["username"],row["role"])
@router.post("/logout")
def logout(request:Request):
    check_mutation(request)
    token=request.cookies.get(COOKIE,"")
    with db() as c:c.execute("DELETE FROM sessions WHERE token=?",(digest(token),))
    r=out({"signed_out":True});r.delete_cookie(COOKIE,path="/api/v1/hospital",secure=os.environ.get("VG_HOSPITAL_LOCAL_HTTP")!="1",httponly=True,samesite="strict");return r
@router.get("/me")
def me(request:Request):return out(identity(request))
@router.get("/staff")
def staff(request:Request):
    identity(request,{"admin"})
    with db() as c:return out([dict(r) for r in c.execute("SELECT username,role,enabled FROM staff ORDER BY username")])
@router.post("/staff")
def create_staff(request:Request,u:Staff):
    check_mutation(request);actor=identity(request,{"admin"})
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT COUNT(*) FROM staff").fetchone()[0]>=100:raise HTTPException(409,"Staff limit reached")
        try:add_staff(c,u,u.role)
        except sqlite3.IntegrityError:raise HTTPException(409,"Username already exists")
        audit(c,actor["username"],"created staff "+u.username.lower()+" ("+u.role+")")
    return out({"created":True})
@router.post("/staff/{username}/disable")
def disable_staff(request:Request,username:str):
    check_mutation(request);actor=identity(request,{"admin"})
    if username.lower()==actor["username"]:raise HTTPException(422,"Cannot disable your own account")
    with db() as c:
        c.execute("UPDATE staff SET enabled=0 WHERE username=?",(username.lower(),))
        c.execute("DELETE FROM sessions WHERE username=?",(username.lower(),))
        audit(c,actor["username"],"disabled staff "+username.lower()[:64])
    return out({"disabled":True})
@router.get("/audit")
def audit_log(request:Request):
    identity(request,{"admin"})
    with db() as c:return out([dict(r) for r in c.execute("SELECT stamp,actor,action FROM audit ORDER BY id DESC LIMIT 100")])
def internal_request(request):
    with db() as c:
        row=c.execute("SELECT value FROM config WHERE name='workspace'").fetchone()
    if not row:raise HTTPException(503,"Portal not initialized")
    # Never send this random workspace capability to a browser.
    return Request({**request.scope,"headers":[(b"authorization",("Bearer "+row["value"]).encode())]})
@router.post("/join")
def join(request:Request):
    check_mutation(request);identity(request)
    return live.join(internal_request(request))
@router.get("/state")
def state(request:Request):
    identity(request)
    return live.state(internal_request(request))
@router.post("/action")
def action(request:Request,a:live.Action):
    check_mutation(request);actor=identity(request,{"admin","clinician"})
    if actor["role"]=="clinician" and a.action not in ("ack","care_complete","care_profile","care_save","care_cancel"):
        raise HTTPException(403,"Clinicians may manage fictional care records and acknowledge virtual alerts; simulation controls require admin")
    res=live.action(internal_request(request),a)
    with db() as c:audit(c,actor["username"],"simulation "+a.action)
    return res
@router.get("/replay/{bed_id}")
def replay(request:Request,bed_id:int):
    identity(request);return live.replay(bed_id,internal_request(request))
@router.get("/handover")
def handover(request:Request):
    identity(request);return live.handover_endpoint(internal_request(request))
@router.post("/vita")
def vita(request:Request,q:live.VitaQuestion):
    check_mutation(request);identity(request);return live.vita(internal_request(request),q)

class WardTransfer(BaseModel):
    model_config=ConfigDict(extra="forbid")
    bed:StrictInt=Field(ge=1,le=100)
    twin_id:str=Field(min_length=16,max_length=16,pattern=r"^[a-f0-9]{16}$")
    run_id:str=Field(min_length=32,max_length=32,pattern=r"^[a-f0-9]{32}$")
    from_ward:str=Field(max_length=40)
    to_ward:str=Field(max_length=40)

def ward_workspace(request):
    return live.registry.get(live.key_id(internal_request(request).headers.get("authorization")))

@router.get("/wards")
def wards(request:Request):
    identity(request)
    with live.registry.lock:
        w=ward_workspace(request)
        return out(dict(run_id=w.run_id,tick=w.tick,wards=ward_management.summarize(w),
                        allowed_wards=list(ward_management.WARDS),scope="synthetic training only"))

@router.post("/wards/transfer")
def transfer_ward(request:Request,a:WardTransfer):
    check_mutation(request)
    actor=identity(request,{"admin"})
    if a.to_ward not in ward_management.WARDS:raise HTTPException(422,"Unknown training ward")
    with live.registry.lock:
        w=ward_workspace(request)
        p=next((p for p in w.beds if p["id"]==a.bed),None)
        if not p or w.run_id!=a.run_id or p["twin_id"]!=a.twin_id or p["ward"]!=a.from_ward:
            raise HTTPException(409,"Virtual bed changed; refresh")
        if p["ward"]!=a.to_ward:
            old=p["ward"]
            p["ward"]=a.to_ward
            w.log("Ward transfer",f"Bed {a.bed}: {old} to {a.to_ward}")
            w.revision+=1
            live.registry.save(live.key_id(internal_request(request).headers.get("authorization")),w,True)
            with db() as c:audit(c,actor["username"],f"training ward transfer bed {a.bed}")
        return live.response(w)

@router.get("/ward-report")
def ward_report(request:Request,ward:str|None=None):
    user=identity(request)
    with live.registry.lock:
        w=ward_workspace(request)
        if ward is not None and ward not in {p["ward"] for p in w.beds}:
            raise HTTPException(404,"No active virtual beds in ward")
        return out(ward_management.report(w,user["role"],ward))
