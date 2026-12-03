# VitalGuard Pro 7.2.1 — Intelligent Patient Care

GM University · Educational ICU monitoring and care-management prototype.

**Synthetic training only.** Do not enter real patient information or actual hospital credentials. VitalGuard Pro is not a clinically validated medical device and must not guide clinical decisions.

[Download Android and website previews](DOWNLOAD.md) · [Privacy and intended use](PRIVACY.md) · [Engineering handover](docs/CODEX_HANDOVER.md) · [Verified 7.2.1 checks](https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/47090833603)

## Current functionality

| Module | Implementation |
|---|---|
| Virtual ICU | 1–100 fictional beds, HR, SpO₂, BP, temperature, respiratory rate, infusion reservoir simulation |
| Explainable intelligence | VG-TREND-1 observation/trend heuristic, risk ranking, scenario controls, what-if sandbox |
| Patient profiles | Editable fictional names, adult ages, recorded conditions, history and restrictions |
| Care planner | Meal, medication-order and routine checks, custom demo times, edit/cancel/complete, retained history |
| Reminders | Due/overdue messages and optional in-app audible tones; separate vital alerts |
| Vita | Contextual text/voice replies, patient follow-up context; optional local Ollama integration on server |
| Connected ward | Shared server-driven synthetic workspace, WebSocket or HTTP polling |
| Staff portal | Administrator, clinician and viewer accounts; server-side authorization and audit log |
| Storage | Local IndexedDB, separate SQLite numeric archive, optional SQLite/PostgreSQL live checkpoints |
| Research | Reproducible synthetic-data ML benchmark; optional approved local PhysioNet input |

The heuristic risk index is not NEWS2, a disease probability or a trained clinical predictor. The research estimators are separate from the live alert engine.

## Choose an interface

- **/** — independent local simulator; sample login or direct sample entry. This is also the HTML bundled in Android. In Patients, open a bed and select **Care timetable & profile**, or open Care planner directly.
- **/live** — connected synthetic ICU. Generate a private workspace key; join using that same key on another device to share state. Anyone with the key can control the workspace.
- **/hospital** — authenticated training portal. Owner configures initial administrator; admin creates training staff accounts. Clinicians can manage fictional profiles/care records and acknowledge virtual alerts; viewers are read-only. Admin controls simulation and accounts.
- **/api/version** — release marker; expected version 7.2.1.
- **/api/health** — archive-service health check.

The offline and connected workspaces are independent. The Android menu opens the hosted website separately. Archive sync is explicit and transfers numeric synthetic history, not live ward control or staff records.

## Care planner and Vita

New/reset beds contain six fictional activities: breakfast, morning medication-order check, follow-up observation, lunch, dinner and evening tablet-order check. Existing custom schedules are preserved. Each bed supports up to 24 one-time activities per run, within seven demo days. The demo clock starts at Day 1 07:45; one simulation tick represents one fictional minute. Uncompleted checks become overdue after five demo minutes. Completed/cancelled entries are retained; schedules do not recur automatically. No real prescriptions, recommended doses, feeding instructions or reliable background alarms are supplied.

Enable reminder sound explicitly while the app is open. Ask Vita about a fictional patient's profile, readings or timetable. Follow-up questions refer to the last discussed patient. The connected browser voice loop listens, responds and resumes listening, with stop/clear controls; the bundled app uses its existing native/browser speech interface. Speech support depends on permission, provider and hardware. No physical microphone/speaker tests are claimed.

Optional local Ollama: set VG_VITA_MODEL for intent routing; set VG_VITA_GENERAL_MODEL for explicitly prefixed `general:` nonclinical questions. Run Ollama at 127.0.0.1:11434. No patient records or control tools are supplied to the model; general replies are not guaranteed accurate. Neither model is enabled by default. See PRIVACY.md.

## Local setup
## Project Objectives

- Centralize synthetic ICU patient monitoring.
- Improve visibility of patient vital signs.
- Simplify meal and medication-check reminders.
- Provide contextual voice assistance.
- Support real-time external test telemetry.

Python 3.11+; use a single worker.

```sh
python -m pip install -r server/requirements.txt
python -m uvicorn server.app:app --host 127.0.0.1 --port 8080 --workers 1
The repository contains a pre-existing project foundation and subsequent incremental improvements. Git commits record actual development history; release identifiers refer to tested source, not a claim that the entire project was created during a particular event. See [engineering handover](docs/CODEX_HANDOVER.md) for historical decisions.

GM University team: Syed Shahid Afridi, Syed GD Maahir, Adnan Raza M.

## 7.3.0 development preview — external live telemetry

A separate /telemetry page accepts numeric bench signals from an external sender and displays incoming values, receipt/sender timestamps, sequence numbers and recent history. Read and write keys are separate. Test sessions are bounded, in-memory and expire after 30 minutes of inactivity. Missing values are blank, and readings become stale after five seconds without fresh data; no synthetic fallback or clinical alerts are applied. The sender is unverified and is not a medical-device integration. Use test/bench signals only, not actual patient information.

For a demonstration, create a workspace on /telemetry and run `python tools/send_bench_telemetry.py --url http://127.0.0.1:8080` locally (HTTPS origin required for a remote host). Enter the private write key when prompted. The sender generates clearly identified synthetic signals. To view the same feed on another browser, enter the read key. An external test device can POST numeric JSON with channel (1–16), sequence (strictly increasing), measured_at_ms (Unix epoch milliseconds), and at least one of hr, spo, sys, dia, temp, rr to /api/v1/telemetry/sample using its write bearer key. No identity fields or real patient records. The receiver retains up to 60 samples per channel and rate-limits ingestion. DELETE /api/v1/telemetry/session with the write key removes the session.

Android 7.3.0-preview (versionCode 9, com.vitalguard.pro.v730preview) includes a browser shortcut to the external telemetry page; the bundled simulator remains offline. Hosted access requires deployment of this new server version. The previously published 7.2.1 APK is still an earlier release. No physical sensors, live hospital feeds or clinical validation have been verified.
