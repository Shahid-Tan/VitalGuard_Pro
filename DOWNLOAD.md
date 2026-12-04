# Download VitalGuard Pro

## 8.3.0 preview — release preparation

- [GitHub releases](https://github.com/Shahid-Tan/VitalGuard_Pro/releases): choose the 8.3.0 preview once the new publication workflow succeeds.
- [8.3.0 release workflow](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/workflows/release-v8.3.0.yml).
- [Website and Android CI](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/workflows/aurora-intelligence.yml).
- [Historical 8.1.0 main build](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47169879696): APK and website artifacts (before package hotfix).

Release files: VitalGuard-Pro-8.3.0-Preview.apk, VitalGuard-8.3.0-Hospital-Web.zip, package-info.txt, SHA256SUMS.txt. Do not assume they are published until the release appears with these assets.

Android preview: versionName 8.3.0-preview, versionCode 11, package com.vitalguard.pro.v830preview, minimum Android 8.0 (API 26), target SDK 36. Debug-signed, separate package ID, not production. Keep Play Protect enabled and verify SHA-256. Physical installation and speech tests remain unverified.

## Website deployment

Download the direct ZIP from the release. From Actions, extract the outer artifact ZIP once to obtain VitalGuard-8.3.0-Hospital-Web.zip. The inner ZIP must have main.py, requirements.txt, server/ and app/ at its root. Do not deploy an APK or the outer Actions wrapper.

Install: `pip install -r requirements.txt`. Start: `python main.py`. Python 3.12, one worker, host-provided PORT. Preserve existing storage and private environment variables. Keep gateway disabled on a public host unless protected bench access is configured.

Check [API version](https://vitalguard.wasmer.app/api/version) for 8.3.0 and /api/health, /, /live, /hospital, /telemetry and /bench-gateway. A GitHub release does not deploy Wasmer. See [gateway guide](docs/BENCH_GATEWAY_V8.md).

## Previous releases

- [8.1.0 preview](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.1.0-preview)

- [7.3.0 preview](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v7.3.0-preview)
- [7.2.1 preview](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v7.2.1-preview)
- [6.1.1 historical release](https://github.com/Shahid-Tan/VitalGuard-Pro/releases/tag/v6.1.1)

Educational synthetic training only; no real patient data, clinical decisions or clinical alarms.
