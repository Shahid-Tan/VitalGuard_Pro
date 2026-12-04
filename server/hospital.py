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
        CREATE TABLE IF NOT EXISTS patient_records(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          run_id TEXT NOT NULL,
          twin_id TEXT NOT NULL,
          bed INTEGER NOT NULL,
          ward TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('stable','watch','critical')),
          hr REAL NOT NULL, spo REAL NOT NULL, sys REAL NOT NULL, dia REAL NOT NULL,
          temp REAL NOT NULL, rr REAL NOT NULL,
          event_type TEXT NOT NULL CHECK(event_type IN ('round_reviewed','handover_completed','follow_up_required','follow_up_completed','care_task_checked')),
          follow_up_minutes INTEGER,
          recorded_at REAL NOT NULL,
          actor TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS patient_records_lookup ON patient_records(run_id,twin_id,id DESC);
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


class PatientRecordEntry(BaseModel):
    """A structured event against a current synthetic virtual bed; intentionally no free-text patient notes."""
    model_config=ConfigDict(extra="forbid")
    bed:StrictInt=Field(ge=1,le=100)
    twin_id:str=Field(min_length=16,max_length=16,pattern=r"^[a-f0-9]{16}$")
    run_id:str=Field(min_length=32,max_length=32,pattern=r"^[a-f0-9]{32}$")
    event_type:Literal["round_reviewed","handover_completed","follow_up_required","follow_up_completed","care_task_checked"]
    follow_up_minutes:StrictInt|None=Field(default=None,ge=15,le=120)

def _record_row(row):
    item=dict(row)
    minutes=item.get("follow_up_minutes")
    item["follow_up_due"]=item["recorded_at"]+minutes*60 if minutes is not None else None
    if item["follow_up_due"] is None:
        item["follow_up_state"]=None
    else:
        item["follow_up_state"]="overdue" if item["follow_up_due"] < time.time() else "pending"
    return item

@router.get("/records")
def patient_records(request:Request):
    identity(request)
    with live.registry.lock:
        w=ward_workspace(request)
        now=time.time()
        patients=[]
        with db() as c:
            for p in w.beds:
                rows=c.execute(
                    "SELECT id,run_id,twin_id,bed,ward,status,hr,spo,sys,dia,temp,rr,event_type,follow_up_minutes,recorded_at,actor "
                    "FROM patient_records WHERE run_id=? AND twin_id=? ORDER BY id DESC LIMIT 30",
                    (w.run_id,p["twin_id"])
                ).fetchall()
                patients.append({
                    "bed":p["id"],"twin_id":p["twin_id"],
                    "patient_code":f"VG-BED-{p['id']:02d}-{p['twin_id'][:4].upper()}",
                    "ward":p["ward"],"status":p["status"],
                    "readings":{k:p[k] for k in ("hr","spo","sys","dia","temp","rr")},
                    "records":[_record_row(r) for r in rows]
                })
        return out({"run_id":w.run_id,"generated_at":now,"patients":patients,
                    "scope":"synthetic training only; not a clinical record system"})

@router.post("/records")
def add_patient_record(request:Request,entry:PatientRecordEntry):
    check_mutation(request)
    actor=identity(request,{"admin","clinician"})
    if entry.event_type=="follow_up_required":
        if entry.follow_up_minutes not in (15,30,60,120):
            raise HTTPException(422,"Choose a supported demo follow-up interval.")
    elif entry.follow_up_minutes is not None:
        raise HTTPException(422,"A follow-up interval is only valid for a follow-up request.")
    with live.registry.lock:
        w=ward_workspace(request)
        p=next((item for item in w.beds if item["id"]==entry.bed),None)
        if not p or w.run_id!=entry.run_id or p["twin_id"]!=entry.twin_id:
            raise HTTPException(409,"Synthetic patient changed; refresh the ward before recording.")
        stamp_now=time.time()
        with db() as c:
            cur=c.execute(
                "INSERT INTO patient_records(run_id,twin_id,bed,ward,status,hr,spo,sys,dia,temp,rr,event_type,follow_up_minutes,recorded_at,actor) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (w.run_id,p["twin_id"],p["id"],p["ward"],p["status"],p["hr"],p["spo"],p["sys"],p["dia"],p["temp"],p["rr"],
                 entry.event_type,entry.follow_up_minutes,stamp_now,actor["username"])
            )
            record_id=cur.lastrowid
            audit(c,actor["username"],f"synthetic patient workflow {entry.event_type} bed {p['id']}")
            c.execute("DELETE FROM patient_records WHERE id NOT IN (SELECT id FROM patient_records ORDER BY id DESC LIMIT 5000)")
        return out({"record_id":record_id,"run_id":w.run_id,"twin_id":p["twin_id"],
                    "patient_code":f"VG-BED-{p['id']:02d}-{p['twin_id'][:4].upper()}",
                    "event_type":entry.event_type,"recorded_at":stamp_now,
                    "actor":actor["username"],"scope":"synthetic training only"})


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
        report_data=ward_management.report(w,user["role"],ward)
        total_entries=0
        patients_with_entries=0
        open_followups=0
        overdue_followups=0
        with db() as c:
            for item in report_data["beds"]:
                p=next((bed for bed in w.beds if bed["id"]==item["bed"]),None)
                rows=[]
                if p:
                    rows=c.execute(
                        "SELECT id,event_type,recorded_at,follow_up_minutes FROM patient_records "
                        "WHERE run_id=? AND twin_id=? ORDER BY id DESC LIMIT 30",
                        (w.run_id,p["twin_id"])
                    ).fetchall()
                event_counts={name:0 for name in (
                    "round_reviewed","handover_completed","follow_up_required",
                    "follow_up_completed","care_task_checked")}
                for row in rows:
                    if row["event_type"] in event_counts:
                        event_counts[row["event_type"]]+=1
                latest_event=dict(rows[0]) if rows else None
                recent_events=[{"event_type":row["event_type"],"recorded_at":row["recorded_at"]}
                               for row in rows[:10]]
                latest_followup=next((row for row in rows if row["event_type"]=="follow_up_required"),None)
                open_followup=None
                if latest_followup and not any(
                    row["event_type"]=="follow_up_completed" and row["id"]>latest_followup["id"]
                    for row in rows
                ):
                    minutes=latest_followup["follow_up_minutes"]
                    due_at=latest_followup["recorded_at"]+minutes*60 if minutes is not None else None
                    state="overdue" if due_at is not None and due_at<time.time() else "pending"
                    open_followup={"recorded_at":latest_followup["recorded_at"],
                                   "due_at":due_at,"state":state}
                    open_followups+=1
                    overdue_followups+=int(state=="overdue")
                if rows:
                    patients_with_entries+=1
                total_entries+=len(rows)
                workflow={"entry_count":len(rows),"event_counts":event_counts,
                          "latest_event":({"event_type":latest_event["event_type"],
                                           "recorded_at":latest_event["recorded_at"]}
                                          if latest_event else None),
                          "recent_events":recent_events,"open_follow_up":open_followup}
                item["staff_workflow"]=workflow
                item["handover"]["i_pass"]["action_list"]["staff_workflow"]=workflow
        report_data["summary"]["staff_workflow"]={
            "total_entries":total_entries,"patients_with_entries":patients_with_entries,
            "open_follow_ups":open_followups,"overdue_follow_ups":overdue_followups}
        report_data["analysis"]["findings"].extend([
            {"code":"staff_follow_ups_open","count":open_followups,
             "message":f"{open_followups} staff follow-up requests remain open in the synthetic workflow ledger."},
            {"code":"staff_follow_ups_overdue","count":overdue_followups,
             "message":f"{overdue_followups} staff follow-up requests have passed their demo due time."}
        ])
        return out(report_data)
