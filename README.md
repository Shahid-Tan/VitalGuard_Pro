<div align="center">

# VitalGuard Pro · 8.4.0 stability preview (source)

### Intelligent ICU Simulation & Live Bench Telemetry

**GM University · Android · Web · Python · Explainable intelligence**

[![Android preview](https://img.shields.io/badge/Android-8.3.0%20Preview-193A2C)](DOWNLOAD.md)
[![Build checks](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/workflows/aurora-intelligence.yml/badge.svg)](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/workflows/aurora-intelligence.yml)
[![Platform](https://img.shields.io/badge/Platform-Web%20%7C%20Android-2B8A83)](#website-interface)
[![Scope](https://img.shields.io/badge/Scope-Educational%20prototype-886C25)](PRIVACY.md)

[**Downloads and release status**](DOWNLOAD.md) · [**Open website**](https://vitalguard.wasmer.app/) · [**User guide**](docs/USER_GUIDE.md) · [**Downloads**](DOWNLOAD.md)

</div>

> **Educational simulation only.** VitalGuard Pro is not a clinically validated medical device. Do not enter real patient information or actual hospital credentials, or use it for diagnosis, treatment, medication decisions or clinical alarms.
>
> **Project provenance:** This repository continues the pre-existing [VitalGuard-Pro project](https://github.com/Shahid-Tan/VitalGuard-Pro). [SOURCE_HISTORY.md](SOURCE_HISTORY.md) records all 161 original commits with their original dates and links. Repository import and release dates are not the original development timeline.

## V8.4 Stability & Recovery

Current source adds bounded HTTP retries, recovery when a connected simulator starts a new run, reduced waveform rendering work, bounded archive sync, threaded SQLite archive operations, Android lifecycle/renderer recovery, and a non-destructive SQLite backup/restore CLI. See [V8.4 engineering notes](docs/V8.4_STABILITY.md). The prerelease `v8.4.0-stability-preview` is configured to publish only after its release gates pass. Check [Actions](https://github.com/Shahid-Tan/VitalGuard_Pro/actions) and [Releases](https://github.com/Shahid-Tan/VitalGuard_Pro/releases) for actual results. Physical-device testing, benchmark measurements and Wasmer rollout remain separate.

[Last published V8.3 final showcase](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.3.0-final-showcase-preview) is retained for rollback. The screenshots below represent V8.3; the V8.4 layout and approved palette are preserved.

## Project overview

VitalGuard Pro brings a fictional ICU command center, patient care planning, contextual voice assistance and live test-signal monitoring into one educational project. The offline Android simulator works independently of the hosted connected interfaces; shared server workspaces support cross-device demonstrations. The external telemetry lab accepts numeric observations from an independent test sender, without silently replacing missing readings with generated values.

### Project objectives

- Centralize synthetic ICU patient monitoring.
- Improve visibility of patient vital signs.
- Simplify meal and medication-check reminders.
- Provide contextual voice assistance.
- Support real-time external test telemetry.

## Website interface

### Forest & Ivory theme (8.3.0)

The original ICU simulator, login, hospital training portal, connected ICU, external telemetry and ECG bench lab retain their existing layouts, controls and animations. The updated visual identity uses forest green (`#193A2C`), lime (`#D9F36B`) and warm ivory (`#F5F5ED`). New simulator sessions default to light mode; saved theme preferences are retained. The Android preview uses the same bundled HTML interface. Backend, database, role permissions and educational-use boundaries are unchanged.

**Verified theme build:** [PR #7](https://github.com/Shahid-Tan/VitalGuard_Pro/pull/7) · [Aurora checks](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47263106366) · [Cross-platform checks](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47263106265). Seven jobs passed; the PostgreSQL-enabled suite passed 34 tests and cross-platform passed 33 with one skip. Android APK signature verification, browser ward transfers, viewer restrictions, report download filename, and extracted website ZIP startup passed.

| Theme preview artifact | Public release downloads |
| --- | --- |
| Android APK | [Showcase Android APK](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/download/v8.3.0-showcase-preview/VitalGuard-Pro-8.3.0-Preview.apk) |
| Website deployment ZIP | [Showcase website ZIP](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/download/v8.3.0-showcase-preview/VitalGuard-8.3.0-Hospital-Web.zip) |

The [Showcase preview](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.3.0-showcase-preview) is published with the Forest & Ivory theme, Judge Demo Mode, APK, website ZIP and checksums. Verified source: `51147bd10a73eb224ef73297075cf04e55cf750f`. All 10 jobs across four workflows passed, including 34 PostgreSQL-enabled backend tests, desktop/mobile Judge Demo scenario and recovery, report export, APK signature verification and extracted ZIP startup across nine routes. [Aurora](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797275) · [Cross-platform](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797303) · [APK](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797238) · [Release verification](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264991935). Earlier releases are preserved. Hosted Wasmer deployment and physical-device acceptance remain unverified. The gallery is refreshed from source; final quality lab and record tracker captures are being added.


<!-- SCREENSHOT_GALLERY_START -->
Actual local 8.3.0 Forest & Ivory Showcase browser captures using isolated fictional workspaces and synthetic signals. These are source-build screenshots, not evidence of hosted deployment.

| Login | ICU command center |
| --- | --- |
| ![Forest & Ivory login](docs/screenshots/showcase/login.png) | ![ICU command center](docs/screenshots/showcase/command-center.png) |
| **Patient care planner** | **Connected ICU** |
| ![Patient care planner](docs/screenshots/showcase/care-planner.png) | ![Connected ICU](docs/screenshots/showcase/connected-icu.png) |
| **Hospital training portal** | **External test telemetry** |
| ![Hospital training portal](docs/screenshots/showcase/hospital.png) | ![External test telemetry](docs/screenshots/showcase/external-telemetry.png) |
| **ECG bench lab** | **Judge Demo Mode** |
| ![Synthetic ECG bench lab](docs/screenshots/showcase/bench-gateway.png) | ![Judge Demo Mode](docs/screenshots/showcase/judge-demo.png) |
| **Signal Integrity Lab** | **Patient record tracker** |
| ![Signal Integrity Lab](docs/screenshots/showcase/quality-lab.png) | ![Patient record tracker](docs/screenshots/showcase/patient-record-tracker.png) |
<!-- SCREENSHOT_GALLERY_END -->

| Interface | Functionality | Hosted link |
| --- | --- | --- |
| **ICU Command Center** | Bed overview, synthetic vitals, trends, alerts, intelligence lab | [Home /](https://vitalguard.wasmer.app/) |
| **Patient profiles & care planner** | Fictional names, ages, histories, meals, tablet-order checks, routine schedules | [Open app /](https://vitalguard.wasmer.app/) |
| **Connected ICU** | Shared synthetic state over WebSocket or one-second HTTP polling | [/live](https://vitalguard.wasmer.app/live) |
| **Hospital training portal** | Role-based staff access, audit trail, care activities | [/hospital](https://vitalguard.wasmer.app/hospital) |
| **Patient record & handover tracker** | Structured review and handover events, staff attribution, follow-up reminders and timestamped synthetic vital snapshots with 😊 / 😠 simulator-status cues | [Portal source](server/hospital.html) · [Design notes](docs/PATIENT_RECORD_TRACKER.md) · available on the hosted site after redeployment |
| **Ward analysis &amp; handover report** | Status distribution, descriptive observation trends, alert/task worklists, workflow history and printable I-PASS-inspired training summary | Generated from the authenticated hospital portal · [Analysis methodology](docs/WARD_REPORT_ANALYSIS.md) |
| **External signal lab** | Numeric test readings, sample timestamps, sequence, history and stale indicators | [/telemetry](https://vitalguard.wasmer.app/telemetry) |
| **Judge Demo Mode** | Guided live scenario, explainable score contributors, care snapshot and downloadable synthetic handover brief | [/judge-demo](https://vitalguard.wasmer.app/judge-demo) |
| **Signal Integrity &amp; Data Quality Lab** | Completeness, freshness, cadence, duplicates, flatlines and input-sanity scenarios with downloadable reports | [/quality-lab](https://vitalguard.wasmer.app/quality-lab) · [Research notes](docs/SIGNAL_QUALITY_LAB.md) |
| **Vita assistant** | Contextual text and voice replies about fictional patients and care tasks | In the app and connected interfaces |

**Hosted acceptance:** [Public API version](https://vitalguard.wasmer.app/api/version) returned 8.3.0 but did not advertise `judge_demo_mode` in [hosted check 47265565693](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47265565693). Wasmer is serving an earlier package. Deploy the final verified build ZIP and rerun [hosted verification](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/workflows/verify-hosted-showcase.yml). GitHub release publication does not deploy Wasmer.

## Feature matrix

| Capability | Implementation |
| --- | --- |
| Virtual ICU | 1–100 fictional beds; HR, SpO₂, BP, temperature, respiratory rate, virtual infusion reservoir |
| Explainable intelligence | VG-TREND-1 educational observation/trend heuristic, risk ranking, scenarios and what-if analysis |
| Patient management | Fictional profile, adult age, recorded history, restrictions and notes |
| Care planner | Six default activities, up to 24 custom one-time tasks per bed, due/overdue states, edit/cancel/complete |
| Vita assistant | Contextual patient questions and follow-ups, speech recognition and synthesis; optional local Ollama |
| Connected monitoring | Shared synthetic state, WebSocket stream with HTTP polling fallback |
| External telemetry | Independent numeric sender; up to 16 channels, 60 samples/channel, one-second dashboard polling; stale after five seconds |
| Training staff portal | Administrator, clinician and viewer roles, server-side authorization and audit records |
| Ward analysis report | Versioned JSON analysis plus printable HTML; synthetic trends, completeness notes, alert/care task summaries and I-PASS handover prompts |
| Patient record tracking (training) | Structured round reviews, shift handovers, care-task checks and follow-up events, staff attribution and read-only timestamped synthetic vital snapshots; no free-text patient notes or real identifiers |
| Storage | IndexedDB offline; SQLite numeric archive; optional SQLite/PostgreSQL live checkpoints |
| Research | Reproducible synthetic ML benchmark, optional approved local PhysioNet input |

The observation heuristic is not NEWS2, a clinical prediction model or a disease probability. Research estimators are separate from the live alert engine. External sender identity and actual sensor calibration are not verified.

## System architecture

```mermaid
flowchart LR
    A["Android WebView / browser"] --> B["Offline ICU simulator"]
    B --> C["IndexedDB"]
    D["Connected browser"] --> E["FastAPI"]
    F["Training staff portal"] --> E
    E --> G["Shared synthetic ward"]
    G --> H["Optional SQLite / PostgreSQL checkpoints"]
    E --> I["Separate numeric archive"]
    J["Independent bench sender"] --> K["External telemetry receiver"]
    K --> L["Bounded volatile test history"]
    L --> M["Read-only telemetry dashboard"]
    G --> N["Care planner + Vita"]
    O["Synthetic research benchmark"]
```

The telemetry path is deliberately isolated from virtual patient beds and the clinical-style simulation heuristic. No real hospital devices or patient records are connected. No automatic control of physical medical equipment is implemented.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Interface | HTML5, CSS, JavaScript, responsive dashboards, Canvas, Web Speech APIs |
| Android | Java 17, Android WebView, Gradle 8.11.1, Android SDK 36 |
| Backend | Python, FastAPI, Uvicorn, WebSocket / HTTP |
| Storage | IndexedDB, SQLite, optional PostgreSQL |
| Research | NumPy, pandas, scikit-learn synthetic benchmark |
| Delivery | GitHub Actions, Docker Compose, Python deployment ZIP |

## Get started

### Android

1. [Download the showcase preview APK](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/download/v8.3.0-showcase-preview/VitalGuard-Pro-8.3.0-Preview.apk) directly. Historical releases remain in [Downloads](DOWNLOAD.md).
2. Verify the [published SHA-256 checksums](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/download/v8.3.0-showcase-preview/SHA256SUMS.txt). Historical releases have their own checksums.
3. Install using Android's normal installer. Keep Play Protect enabled.
4. Open the sample workspace. The menu includes a browser shortcut to external test telemetry.

Android 8.0+ (API 26), target SDK 36, versionCode 11, package `com.vitalguard.pro.v830preview`. Debug-signed preview with a separate package ID. Physical phone installation, actual microphone/speaker interaction and production signing are not verified.

### Local website

Python 3.11+; use one server worker.

```bash
git clone https://github.com/Shahid-Tan/VitalGuard_Pro.git
cd VitalGuard_Pro
python -m pip install -r server/requirements.txt
python -m uvicorn server.app:app --host 127.0.0.1 --port 8080 --workers 1
```

Open http://127.0.0.1:8080 for the simulator, /judge-demo for the guided presenter walkthrough, /quality-lab for signal integrity checks, /live for connected training, /hospital for the staff portal, and /telemetry for the external signal lab.

### Deployment

For the new theme, use the [verified showcase website ZIP](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/download/v8.3.0-showcase-preview/VitalGuard-8.3.0-Hospital-Web.zip). Historical website ZIPs remain in [Downloads](DOWNLOAD.md). If downloading via Actions, extract the outer artifact once; upload the inner ZIP (main.py and requirements.txt at its root). In a Python deployment environment use `pip install -r requirements.txt` and `python main.py`. Confirm `/api/version` returns 8.3.0. Hospital administrator activation requires an owner-configured private setup token and persistent storage; see [engineering handover](docs/CODEX_HANDOVER.md) and [privacy](PRIVACY.md).

## Live test-signal demonstration

1. Open /telemetry and create a private workspace.
2. On a separate terminal run:

```bash
python tools/send_bench_telemetry.py --url http://127.0.0.1:8080
```

3. Enter the write key privately when prompted. The supplied sender emits clearly synthetic test measurements, not readings from a medical device.
4. Use the read key on another browser to monitor the same incoming channels. Missing measurements appear blank; stale data is marked rather than fabricated.

Remote sender URLs must use HTTPS. The API accepts bounded numeric fields, with channel 1–16, strictly increasing sequence, Unix epoch milliseconds and at least one of hr, spo, sys, dia, temp, rr. Send to POST /api/v1/telemetry/sample with a private write bearer key. GET /api/v1/telemetry/state requires a separate read key. No patient identity fields are accepted. Sessions expire after 30 minutes of inactivity or can be deleted by the writer. Data is volatile; restart loses it.

## Care planner & Vita

New or reset beds include breakfast, morning medication-order check, follow-up observation, lunch, dinner and evening tablet-order check. The demo clock begins at Day 1 07:45; one simulation tick represents one fictional minute. Uncompleted tasks become overdue after five demo minutes. Activities are one-time, not recurring; completed and cancelled entries remain visible. Enable reminder sound explicitly while the app is open. No real prescriptions, dosing, feeding instructions or reliable background clinical alarms are provided.

Ask Vita about a fictional patient's readings, profile or next scheduled activity. Follow-up questions use the last discussed patient. Browser and native speech depend on permissions, hardware and provider. Optional local Ollama uses VG_VITA_MODEL for intent routing and VG_VITA_GENERAL_MODEL for explicitly prefixed general nonclinical chat (not enabled by default). No patient records or control tools are sent to the general model.

## Repository map

```text
app/                  Android project and bundled simulator
server/               FastAPI, shared ICU, hospital, telemetry, tests
tools/                Independent synthetic telemetry sender
research/             Synthetic-data ML benchmark
docs/                 User guide and engineering handover
.github/workflows/    CI, Android build and release workflows
SOURCE_HISTORY.md     Original project commit record
DOWNLOAD.md           APK and website packages
PRIVACY.md            Data handling and intended-use boundaries
```

## Final release synchronization

Signal Integrity Lab passed [CI](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47268328473). The subsequent synthetic patient-record tracker is integrated in source. The separate `v8.3.0-final-showcase-preview` prerelease is configured to include both additions after all final checks pass. Earlier showcase downloads do not contain these later features. [Final acceptance checklist](docs/FINAL_ACCEPTANCE.md).

## Verification & release status

- [Showcase release](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.3.0-showcase-preview): verified APK, website ZIP and SHA-256 checksums.
- [Aurora](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797275) · [Cross-platform](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797303) · [APK](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797238) · [Release verification](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264991935): 10 jobs passed on release source `51147bd10a73eb224ef73297075cf04e55cf750f`.
- [Hosted check](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47265565693): failed because live API lacks Judge Demo Mode. Redeployment required; physical phone and real sensor integration remain unverified.

## Team & project history

GM University team: Syed Shahid Afridi, Syed GD Maahir and Adnan Raza M.

[Original development history](SOURCE_HISTORY.md) · [Original source repository](https://github.com/Shahid-Tan/VitalGuard-Pro) · [Privacy & intended use](PRIVACY.md) · [Engineering handover](docs/CODEX_HANDOVER.md)

The repository contains a pre-existing project foundation and subsequent incremental improvements. Git commits record actual development history; release identifiers refer to tested source, not a claim that the entire project was created during a particular event.

## 8.1.0 bench gateway and later improvements

The merged source adds an isolated synthetic device registry, numeric/ECG ingestion, temporary 60-frame ECG recording and browser playback at /bench-gateway. See [gateway guide](docs/BENCH_GATEWAY_V8.md). Gateway is disabled by default. Android opens this hosted browser route; it is not a native clinical ECG engine. The corrected release pipeline verifies the extracted ZIP before publication. Older 7.3.0 screenshots and release links remain historical.

## 8.3.0 preview and showcase
Includes the merged V8.1.1 stability, V8.2 experimental trend lab and V8.3 training ward management changes. See [stability](docs/V8.1.1_STABILITY.md), [trend lab](docs/V8.2_TREND_LAB.md), [hospital management](docs/V8.3_HOSPITAL_MANAGEMENT.md). The themed and showcase releases are published. Judge Demo Mode adds an isolated fictional ward, guided scenario/recovery and a credential-free JSON brief. The showcase prerelease has passed integrated browser and package checks and is published. Existing releases remain available. [Public deployment verification workflow](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/workflows/verify-hosted-showcase.yml) checks the configured Wasmer site without modifying it.
