"""Bounded synthetic ward summaries and descriptive report analysis.
No clinical decision-making, diagnosis, or treatment recommendations.
"""
from collections import Counter
from datetime import datetime, timezone
import math

if __package__:
    from . import care
else:
    import care

WARDS=("ICU East","ICU West",*(f"ICU {i}" for i in range(3,18)),"Training observation")
METRICS=("hr","spo","sys","dia","temp","rr")
STATUS_ORDER={"critical":0,"watch":1,"stable":2}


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


def _number(value):
    return type(value) in (int,float) and math.isfinite(value)


def _trend_analysis(history):
    history=list(history or [])
    metric_results={}
    all_ticks=[row.get("t") for row in history if isinstance(row,dict) and type(row.get("t")) is int]
    for key in METRICS:
        points=[(row.get("t"),row.get(key)) for row in history
                if isinstance(row,dict) and _number(row.get(key))]
        values=[float(value) for _,value in points]
        if len(values)>=2:
            delta=round(values[-1]-values[0],1)
            direction="increasing" if delta>0 else "decreasing" if delta<0 else "unchanged"
        else:
            delta=None
            direction="insufficient_data"
        metric_results[key]={
            "sample_count":len(values),
            "first_value":round(values[0],1) if values else None,
            "latest_value":round(values[-1],1) if values else None,
            "minimum":round(min(values),1) if values else None,
            "maximum":round(max(values),1) if values else None,
            "change_first_to_latest":delta,
            "direction":direction,
            "first_tick":points[0][0] if points else None,
            "latest_tick":points[-1][0] if points else None,
            "interpretation":"Descriptive direction only; not a clinical good/bad judgement."
        }
    return {
        "sample_count":len(history),
        "window_capacity":10,
        "first_tick":min(all_ticks) if all_ticks else None,
        "latest_tick":max(all_ticks) if all_ticks else None,
        "metrics":metric_results,
        "note":"Only the simulator's retained recent samples are compared. Direction does not establish cause, severity, or clinical meaning."
    }


def _care_summary(task_rows):
    counts={name:0 for name in ("upcoming","due","overdue","completed","cancelled")}
    for task in task_rows:
        if task.get("state") in counts:
            counts[task["state"]]+=1
    return counts


def report(w,role,ward=None):
    beds=[p for p in w.beds if ward is None or p["ward"]==ward]
    ids={p["id"] for p in beds}
    generated=datetime.now(timezone.utc).isoformat()
    active_alerts=[a for a in w.alerts if not a["resolved"] and a["bed"] in ids]
    unacknowledged=sum(not a["ack"] for a in active_alerts)
    acknowledged=len(active_alerts)-unacknowledged

    status_counts={s:sum(p["status"]==s for p in beds) for s in ("stable","watch","critical")}
    total=len(beds)
    percentages={s:round(status_counts[s]*100/total,1) if total else 0.0 for s in status_counts}

    bed_rows=[]
    total_task_counts={name:0 for name in ("upcoming","due","overdue","completed","cancelled")}
    for p in beds:
        task_rows=care.tasks(p,w.tick)
        task_counts=_care_summary(task_rows)
        for state,count in task_counts.items():
            total_task_counts[state]+=count
        due_tasks=[{"task_id":t["id"],"kind":t["kind"],"state":t["state"],
                    "due_time":t["due_time"],"due_tick":t["due"]}
                   for t in task_rows if t["state"] in ("due","overdue")]
        active_for_bed=[{"alert_id":a["id"],"kind":a["kind"],"group":a["group"],
                         "acknowledged":bool(a["ack"]),"created_tick":a["tick"],
                         "age_ticks":max(0,w.tick-a["tick"])}
                        for a in active_alerts if a["bed"]==p["id"]]
        trend=_trend_analysis(p.get("history",[]))
        metric_samples={key:trend["metrics"][key]["sample_count"] for key in METRICS}
        missing_metrics=[key for key in METRICS if metric_samples[key]==0]
        attention=[]
        if p["status"]!="stable":
            attention.append("non_stable_simulator_status")
        if any(not a["acknowledged"] for a in active_for_bed):
            attention.append("unacknowledged_simulator_alert")
        if task_counts["overdue"]:
            attention.append("overdue_simulator_care_check")
        if task_counts["due"]:
            attention.append("due_simulator_care_check")
        if trend["sample_count"]<2:
            attention.append("limited_recent_trend_data")
        readings={key:p.get(key) for key in METRICS}
        bed_rows.append({
            "bed":p["id"],"ward":p["ward"],"demo_status":p["status"],
            "demo_risk":p["risk"],"due_checks":task_counts["due"]+task_counts["overdue"],
            "current_readings":readings,
            "recent_trend":trend,
            "data_quality":{
                "retained_history_samples":trend["sample_count"],
                "history_window_capacity":10,
                "samples_per_metric":metric_samples,
                "metrics_with_no_history":missing_metrics,
                "trend_comparison_available":trend["sample_count"]>=2
            },
            "care_check_counts":task_counts,
            "open_care_checks":due_tasks,
            "active_alerts":active_for_bed,
            "attention_factors":attention,
            "handover":{
                "framework":"I-PASS-inspired structured training summary",
                "i_pass":{
                "illness_severity":{
                    "simulator_status":p["status"],"simulator_risk":p["risk"],
                    "qualification":"Training label only; not a clinical severity score."
                },
                "patient_summary":{
                    "bed":p["id"],"ward":p["ward"],"scenario":p["scenario"],
                    "current_readings":readings,"recent_trend":trend
                },
                "action_list":{
                    "open_care_checks":due_tasks,"active_alerts":active_for_bed,
                    "ownership":"This prototype does not assign a real staff owner."
                },
                "situation_awareness_and_contingency_planning":{
                    "observed_attention_factors":attention,
                    "contingency_plan":"Not captured by this synthetic report.",
                    "note":"Use the institution's approved clinical process for real-world contingency planning."
                },
                "synthesis_by_receiver":{
                    "recorded":False,"status":"not_captured",
                    "note":"Receiver read-back and confirmation must occur through the approved staff handover process; this prototype does not record it."
                }
                }
            }
        })

    priority_beds=sorted(
        [b for b in bed_rows if b["demo_status"]!="stable"],
        key=lambda b:(STATUS_ORDER.get(b["demo_status"],9),-b["demo_risk"],b["bed"])
    )
    ordered_beds=sorted(bed_rows,key=lambda b:(STATUS_ORDER.get(b["demo_status"],9),-b["demo_risk"],b["bed"]))
    non_stable=status_counts["watch"]+status_counts["critical"]
    overdue=total_task_counts["overdue"]
    due=total_task_counts["due"]
    limited_trends=sum(b["recent_trend"]["sample_count"]<2 for b in bed_rows)

    findings=[
        {"code":"non_stable_demo_status","count":non_stable,
         "message":f"{non_stable} of {total} selected virtual beds have a non-stable simulator label."},
        {"code":"unacknowledged_alerts","count":unacknowledged,
         "message":f"{unacknowledged} active simulator alerts have not been acknowledged."},
        {"code":"overdue_care_checks","count":overdue,
         "message":f"{overdue} fictional care checks are overdue in the demo timetable."},
        {"code":"due_care_checks","count":due,
         "message":f"{due} fictional care checks are due in the demo timetable."},
        {"code":"limited_trend_data","count":limited_trends,
         "message":f"{limited_trends} selected beds have fewer than two retained samples; a direction comparison is unavailable."}
    ]
    active_alert_rows=[{"alert_id":a["id"],"bed":a["bed"],"kind":a["kind"],"group":a["group"],
                        "acknowledged":bool(a["ack"]),"created_tick":a["tick"],
                        "age_ticks":max(0,w.tick-a["tick"])} for a in active_alerts]
    return {
        "report_schema":"vitalguard.ward-report.v2","report_version":"2.0",
        "generated_at":generated,
        "scope":"fictional training only; not a clinical record, assessment, or handover",
        "run_id":w.run_id,"tick":w.tick,"role":role,"ward":ward or "All wards",
        "demo_clock":care.demo_time(w.tick),
        "counts":status_counts,"unacknowledged_alerts":unacknowledged,
        "summary":{
            "total_beds":total,"status_counts":status_counts,"status_percentages":percentages,
            "non_stable_demo_beds":non_stable,"active_alerts":len(active_alerts),
            "acknowledged_alerts":acknowledged,"unacknowledged_alerts":unacknowledged,
            "care_check_counts":total_task_counts,"beds_with_limited_trend_data":limited_trends
        },
        "analysis":{
            "method":"Descriptive simulator snapshot, retained-sample comparisons, alert counts and workflow counts.",
            "findings":findings,
            "priority_order":"Non-stable simulator labels first, then descending simulator risk; this is a display order, not clinical triage.",
            "trend_interpretation":"Increasing/decreasing/unchanged describes only numeric direction between the first and latest retained synthetic sample. It is not a diagnosis or deterioration judgement."
        },
        "priority_review":[{"bed":b["bed"],"ward":b["ward"],"demo_status":b["demo_status"],
                            "demo_risk":b["demo_risk"],"attention_factors":b["attention_factors"]}
                           for b in priority_beds],
        "active_alerts":active_alert_rows,"care_check_summary":total_task_counts,
        "beds":ordered_beds,
        "limitations":[
            "All observations and patient identifiers are fictional simulator data.",
            "VG-TREND-1 status and risk values are not validated clinical scores or predictions.",
            "This report has no real diagnoses, medication list, laboratory results, treatment plan, allergy data, or escalation protocol.",
            "Trend direction alone does not establish clinical meaning or cause.",
            "Staff ownership, receiver read-back, and contingency plans are not captured unless explicitly added by an approved external workflow.",
            "Do not use this report to diagnose, triage, prescribe, treat, or make real patient-care decisions."
        ],
        "interpretation_guide":{
            "review_sequence":[
                "Check report scope, run ID, and timestamp.",
                "Review simulator status distribution and active/unacknowledged alerts.",
                "Inspect each bed's current observations and retained-sample trend descriptions.",
                "Review due/overdue fictional care checks and saved staff workflow events.",
                "Use I-PASS headings to structure a training handover and identify missing information.",
                "In real care, follow local validated documentation, escalation, and read-back procedures."
            ],
            "trend_terms":"Increasing, decreasing, or unchanged are numerical descriptions only.",
            "i_pass":"Illness severity; Patient summary; Action list; Situation awareness and contingency planning; Synthesis by receiver."
        }
    }
