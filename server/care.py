"""Fictional care timetable: one simulation tick represents one demo minute.
No medication, dose or feeding recommendations. No real-world timing.
"""
NAMES=("Aarav Demo","Meera Demo","Rohan Demo","Arjun Demo","Diya Demo","Kabir Demo","Ananya Demo","Ishaan Demo","Sara Demo","Vikram Demo","Nisha Demo","Aditya Demo")
CONDITIONS=("Observation only","Fictional respiratory history","Fictional blood pressure history","Fictional pneumonia history")
START_MINUTES=7*60+45
GRACE=5

def demo_time(tick):
    minute=START_MINUTES+max(0,tick)
    return f"Day {minute//1440+1} · {minute%1440//60:02d}:{minute%60:02d}"

def initialize(p,tick=0):
    if "care" in p:return False
    i=p["id"]
    p.update(name=f"{NAMES[(i-1)%len(NAMES)]} {i:03d}",age=30+(i*7)%49,
             condition=CONDITIONS[(i-1)%len(CONDITIONS)],care=[])
    for j,(offset,kind,label) in enumerate(((15,"meal","Demo breakfast check"),(20,"medication","Demo medication order check"),(35,"routine","Demo follow-up observation"),(315,"meal","Demo lunch check"),(705,"meal","Demo dinner check"),(735,"medication","Demo evening tablet order check")),1):
        p["care"].append(dict(id=j,kind=kind,label=label,due=tick+offset,completed_tick=None))
    return True

def tasks(p,tick):
    return [{**item,"state":("cancelled" if item.get("cancelled") else "completed" if item["completed_tick"] is not None else
                              "overdue" if tick>=item["due"]+GRACE else
                              "due" if tick>=item["due"] else "upcoming"),
             "due_time":demo_time(item["due"])} for item in p["care"]]

def reminders(beds,tick):
    result=[]
    for p in beds:
        for item in tasks(p,tick):
            if item["state"] not in ("due","overdue"):continue
            result.append(dict(bed=p["id"],patient=p["name"],task=item["id"],twin_id=p["twin_id"],
                               kind=item["kind"],state=item["state"],due_time=item["due_time"],
                               message=f"{p['name']} · Bed {p['id']:02d} · {item['label']} · {item['state'].upper()} · scheduled {item['due_time']}. Review fictional care record; not an instruction to administer or feed."))
    return sorted(result,key=lambda r:(r["state"]!="overdue",r["bed"],r["task"]))
