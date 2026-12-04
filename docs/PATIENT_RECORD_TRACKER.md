# Synthetic Patient Record & Handover Tracker

## Purpose
The Patient Record & Handover Tracker adds a structured staff-workflow ledger to the authenticated VitalGuard Pro hospital training portal. It is designed for software demonstrations and staff-workflow education, not for real patient care.

## What it demonstrates
- A ward board for active fictional virtual beds, with synthetic bed codes and current generated readings.
- Timestamped staff events: routine round reviewed, shift handover completed, follow-up required, follow-up completed and care-task check completed.
- A read-only snapshot of the generated simulator readings at the moment an event is saved.
- Staff-account attribution and a chronological per-bed timeline.
- A follow-up interval (15, 30, 60 or 120 demonstration minutes), including pending/overdue display.
- A visual cue: 😊 for the simulator's `stable` label and 😠 for its `watch` or `critical` labels. These icons describe the simulator status only. They do not represent a patient's mood, diagnose a condition or trigger a clinical alarm.

## Access and API
- `GET /api/v1/hospital/records`: authenticated staff can read the current run's per-bed workflow ledger.
- `POST /api/v1/hospital/records`: administrators and clinicians can add a structured workflow event.
- Viewers have read-only access. The existing portal session cookie, server-side role checks and audit log are reused.
- Records are attached to the current synthetic `run_id` and virtual-bed `twin_id`. A reset creates new synthetic patient identifiers, preventing an old record from being attached to a new simulated patient.
- The event schema rejects unexpected fields. It deliberately has no free-text patient note, name, date-of-birth, address or medical-record-number field.
- The hospital SQLite database stores a capped history of the latest 5,000 workflow events. The saved observations are synthetic simulator values only.

## Safety and privacy boundaries
- Use fictional training accounts only. Never enter real patient details or real hospital credentials.
- This is not an electronic health record, clinical documentation product, medical device or validated patient-monitoring system.
- Status labels and emojis are non-clinical workflow cues. The words `stable`, `watch` and `critical` are simulation labels, not conclusions about an actual person's health.
- No treatment, diagnosis, medication, triage or clinical escalation recommendation is generated.
- A production clinical system would require institution-approved identity and access management, privacy/security controls, validated source integrations, governed clinical workflows, retention and audit policies, usability testing, and applicable regulatory review.

## Validation
The hospital API unit tests cover role permissions, stale-patient protection, structured-only input validation, event snapshots and follow-up intervals. The Playwright hospital browser test checks emoji display, saving a handover entry, viewer read-only behavior and the responsive layout.
