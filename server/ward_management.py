"""Bounded synthetic ward summaries, no clinical decision-making."""
from collections import Counter
if __package__:
    from . import care
else:
    import care

# Fixed training labels; existing generated wards remain valid.
WARDS=("ICU East","ICU West",*(f"ICU {i}" for i in range(3,18)),"Training observation")

def summarize(w):
    groups={}
    for p in w.beds:
        ward=p["ward"]
        g=groups.setdefault(ward,{"ward":ward,"beds":0,"stable":0,"watch":0,"critical":0,
                                "active_alerts":0,"due_checks":0,"bed_ids":[]})
        g["beds"]+=1
        g[p["status"]]+=1
        g["bed_ids"].append(p["id"])
        g["due_checks"]+=sum(t["state"] in ("due","overdue") for t in care.tasks(p,w.tick))
    for a in w.alerts:
        if a["resolved"]:continue
        p=next((b for b in w.beds if b["id"]==a["bed"]),None)
        if p:groups[p["ward"]]["active_alerts"]+=1
    return sorted(groups.values(),key=lambda g:g["ward"])

def report(w,role,ward=None):
    beds=[p for p in w.beds if ward is None or p["ward"]==ward]
    ids={p["id"] for p in beds}
    # No free-text patient fields, usernames, keys or credentials in export.
    return {"scope":"fictional training only; not clinical handover","run_id":w.run_id,
            "tick":w.tick,"role":role,"ward":ward or "All wards","demo_clock":care.demo_time(w.tick),
            "counts":dict(Counter(p["status"] for p in beds)),
            "beds":[{"bed":p["id"],"ward":p["ward"],"demo_status":p["status"],
                     "demo_risk":p["risk"],"due_checks":sum(t["state"] in ("due","overdue")
                      for t in care.tasks(p,w.tick))} for p in sorted(beds,key=lambda p:p["id"])],
            "unacknowledged_alerts":sum(not a["resolved"] and not a["ack"] and a["bed"] in ids for a in w.alerts)}
