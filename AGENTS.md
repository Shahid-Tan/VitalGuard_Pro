# AGENTS.md — VitalGuard Pro

Current engineering baseline: **8.3.0 Forest & Ivory educational preview**. Read [README.md](README.md), [PRIVACY.md](PRIVACY.md), [DOWNLOAD.md](DOWNLOAD.md) and the current-status section of [docs/CODEX_HANDOVER.md](docs/CODEX_HANDOVER.md). Historical notes in the handover are not current implementation claims.

## Project rules

- Preserve the VitalGuard Pro GM University identity, approved Forest & Ivory theme, ICU signal visualizations, purple cube icon, accessible navigation and user-selectable gentle voice.
- All patient/staff training information and readings must be fictional. No clinical efficacy claims, real patient records, recommended treatment/doses or actual hospital device integration.
- The bundled HTML and native Android bridge run an independent offline simulation. /live uses a bearer workspace capability; /hospital uses server-side staff permissions. Do not conflate the sample login with server authentication or assume offline and connected state automatically synchronize.
- Preserve role checks for care editing, stale-twin validation, retained completed/cancelled history, reminder behavior, bounded state and session revocation. Do not expose passwords, signing keys, environment secrets or private workspace keys.
- Maintain the one-worker/replica constraint for live state. Keep SQLite archive, hospital accounts and optional live checkpoints conceptually separate. Keep WebSocket support in standard Uvicorn and HTTP polling compatibility with Wasmer main.py.
- Use small, reviewable changes. Preserve existing Git history and actual provenance. Do not change timestamps, unrelated repositories, hosting credentials, billing or distribution settings to make development appear newer.
- Build with Java 17, Gradle 8.11.1, SDK 36/build tools 35.0.0 unless a tested upgrade is required. The latest preview is versionCode 11, versionName 8.3.0-preview, com.vitalguard.pro.v830preview. Verify APK signature and checksum. Do not publish debug builds as production.
- Run Python regression tests, Node trend-engine tests and connected/offline browser checks. Test actual microphone/speaker, install, background/resume and permissions separately on physical devices. Simulated speech tests do not prove physical speech quality.
- Latest verified theme baseline: `5584bedf54cf0a4076be0abcb07637eae0f8fe7c`; [Aurora](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47263560183) · [Cross-platform](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47263560193) · [APK](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47263560185) · [Release verification](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47263774975). Recheck current commit and run status before making new claims.
- Public deployment must be confirmed by /api/version, /api/health, /live and /hospital behavior, not only by a hosting build status. Never change host settings or publish an app without authorization.

## Working order

1. Inspect current source and tests, including the exact affected module.
2. Implement the requested change with safe synthetic defaults and appropriate regression coverage.
3. Run/inspect CI and record actual artifact identifiers and results.
4. Distinguish merged source, packaged builds, hosted deployment and physical-device acceptance. Report any limitations and assumptions.
