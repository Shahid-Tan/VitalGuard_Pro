# VitalGuard Pro 7.2.1 — Intelligent Patient Care

> **Imported project snapshot.** This repository continues the existing [VitalGuard-Pro project](https://github.com/Shahid-Tan/VitalGuard-Pro), including its pre-existing code. Original development history and timestamps are preserved in the source repository and documented in [SOURCE_HISTORY.md](SOURCE_HISTORY.md). The new repository's import date is not the original development date.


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

Python 3.11+; use a single worker.

```sh
python -m pip install -r server/requirements.txt
python -m uvicorn server.app:app --host 127.0.0.1 --port 8080 --workers 1
```

Open http://127.0.0.1:8080/. Use /live for shared state and /hospital for the staff portal. Never use real credentials.

### Staff account activation

Generate a private random setup token using `python -c "import secrets; print(secrets.token_hex(32))"`. Configure VG_HOSPITAL_SETUP_TOKEN in the host environment; never commit it. Set VG_HOSPITAL_LOCAL_HTTP=1 only for localhost HTTP testing. Open /hospital, enter the token and create the first fictional administrator with a unique password of 12–128 characters. Remove the setup token after initialization. Create separate clinician/viewer training accounts through Staff administration.

The portal uses salted PBKDF2-SHA256 password hashes, hashed expiring session tokens, eight-hour HttpOnly cookies and role enforcement. It is not an audited production identity provider. Use HTTPS, access restrictions and protected storage.

## Persistence and deployment

| Setting | Purpose |
|---|---|
| VITALGUARD_DB | SQLite numeric archive path |
| VG_HOSPITAL_DB | SQLite staff accounts and audit path |
| VG_LIVE_SQLITE | Optional durable live checkpoint path |
| VG_LIVE_DATABASE_URL | Optional PostgreSQL live checkpoint URI; takes priority |
| VG_HOSPITAL_SETUP_TOKEN | Private one-time administrator bootstrap token |
| VG_HOSPITAL_LOCAL_HTTP | Local HTTP testing only; unset on HTTPS |

Local IndexedDB retains current fictional state and up to 3,600 numeric archive rows. The separate server archive retains up to 3,600 records per workspace. Live state defaults to volatile memory; configure protected persistent paths for durable state. Checkpoints save on actions and every five revisions; abrupt termination can lose unsaved revisions. Live storage is bounded to 128 persistent workspaces and 16 cached workspaces. Replay retains up to 120 sampled frames. Use exactly one worker/replica. Simulation does not advance while the server is off.

For PostgreSQL install `server/requirements-postgres.txt`. The included compose.yaml uses PostgreSQL 16 and a localhost-bound application. Configure VG_POSTGRES_PASSWORD, VG_LIVE_DATABASE_URL and VG_HOSPITAL_SETUP_TOKEN privately before running `docker compose up --build`. The example enables local HTTP only; production HTTPS must not use VG_HOSPITAL_LOCAL_HTTP=1. Maintain protected persistent storage for the account database even when live checkpoints use PostgreSQL.

### Wasmer

Use the inner deployment ZIP from [DOWNLOAD.md](DOWNLOAD.md), with root main.py and requirements.txt. Install command: `pip install -r requirements.txt`. Start command: `python main.py`. The entrypoint listens on PORT (default 8000) and disables WebSockets for compatibility; the connected dashboard uses HTTP polling. Configure private environment variables and writable durable paths. Do not assume existing hosting settings are persistent.

Check /api/version, /api/health, /live and /hospital after deployment. A Ready build is not proof of the latest runtime or working login. The existing URL is https://vitalguard.wasmer.app/; the tested source and ZIP are available, but public 7.2.1 operation and host persistence are not independently confirmed here.

## Android and web distribution

Version 7.2.1-preview, versionCode 8, preview package com.vitalguard.pro.v721preview; Android 8.0+ (API 26), target API 36, Java 17, Gradle 8.11.1, SDK 36 and build tools 35.0.0. The preview has a distinct package ID and is debug-signed. Verify APK checksum and signature; keep Play Protect enabled. Physical installation is unverified. For durable upgrades use owner-controlled signing credentials; never commit keys.

iPhone/iPad use Safari's Add to Home Screen; this is a PWA, not an IPA. Hosted installability requires HTTPS. Local cached data can be evicted or cleared.

## Research and verification

```sh
python -m pip install -r server/requirements.txt httpx==0.28.1
python -m unittest discover -s server/tests -v
node server/tests/trend_engine.test.cjs
python -m pip install -r research/requirements.txt
python research/benchmark.py --out research-results.json --models-dir synthetic-models
```

The research benchmark compares logistic regression and histogram gradient boosting with patient-separated 60/20/20 splits. Thresholds are selected on validation data; the test set reports AUROC, AUPRC, Brier score, sensitivity and specificity. Synthetic results are not clinical performance. An optional approved local PhysioNet 2019 .psv dataset can be supplied with --data; its already shifted labels are not shifted again. No clinical training data are bundled. Do not deserialize untrusted joblib files.

The verified 7.2.1 preview source is commit a3b626ce30c5003ca89538cdf792d36ab4ca7ccf. [Aurora checks](https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/47090833603) and [cross-platform checks](https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/47090833669) passed seven CI jobs, including 19 Python tests, SQLite/PostgreSQL recovery, role checks, desktop/mobile browser tests, simulated two-turn speech, offline persistence, Android build/signature and packaging. These results do not establish real-device speech/installation or hosted clinical operation.

## Development provenance

The repository contains a pre-existing project foundation and subsequent incremental improvements. Git commits record actual development history; release identifiers refer to tested source, not a claim that the entire project was created during a particular event. See [engineering handover](docs/CODEX_HANDOVER.md) for historical decisions.

GM University team: Syed Shahid Afridi, Syed GD Maahir, Adnan Raza M.
