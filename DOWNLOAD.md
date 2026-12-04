# Download VitalGuard Pro

## 8.4.0 stability preview — source candidate

The `v8.4.0-stability-preview` release is configured to publish verified APK, website ZIP, checksums and metadata after the release workflow succeeds. Confirm the tag and assets in [Releases](https://github.com/Shahid-Tan/VitalGuard_Pro/releases) before downloading. [Stability notes and backup commands](docs/V8.4_STABILITY.md). Android uses package `com.vitalguard.pro.v840preview`, versionCode 12 and Android 8.0+; this separate debug-signed preview does not automatically import local V8.3 data. Physical testing and hosted deployment are not established.

[Published V8.3 final showcase](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.3.0-final-showcase-preview) remains the fallback.

## Final showcase release synchronization

The `v8.3.0-final-showcase-preview` prerelease is published. Confirm it appears under [Releases](https://github.com/Shahid-Tan/VitalGuard_Pro/releases) before downloading. The public downloads below remain the earlier showcase without the later quality lab and record tracker. [Final acceptance checklist](docs/FINAL_ACCEPTANCE.md).

## 8.3.0 Forest & Ivory Showcase preview — published

- [Public release](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.3.0-showcase-preview)
- [Android APK](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/download/v8.3.0-showcase-preview/VitalGuard-Pro-8.3.0-Preview.apk)
- [Website deployment ZIP](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/download/v8.3.0-showcase-preview/VitalGuard-8.3.0-Hospital-Web.zip)
- [SHA-256 checksums](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/download/v8.3.0-showcase-preview/SHA256SUMS.txt)

The published showcase includes Judge Demo Mode. Verified source: `51147bd10a73eb224ef73297075cf04e55cf750f`. [Aurora](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797275) · [Cross-platform](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797303) · [APK](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797238) · [Release verification](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264991935). Wasmer deployment and physical Android acceptance remain separate.

Android preview: versionName 8.3.0-preview, versionCode 11, package com.vitalguard.pro.v830preview, minimum Android 8.0 (API 26), target SDK 36. Debug-signed, separate package ID, not production. Keep Play Protect enabled and verify SHA-256. Physical installation and speech tests remain unverified.

## Website deployment

Download the direct ZIP from the release. From Actions, extract the outer artifact ZIP once to obtain VitalGuard-8.3.0-Hospital-Web.zip. The inner ZIP must have main.py, requirements.txt, server/ and app/ at its root. Do not deploy an APK or the outer Actions wrapper.

Install: `pip install -r requirements.txt`. Start: `python main.py`. Python 3.12, one worker, host-provided PORT. Preserve existing storage and private environment variables. Keep gateway disabled on a public host unless protected bench access is configured.

Check [API version](https://vitalguard.wasmer.app/api/version) for 8.3.0 and /api/health, /, /live, /hospital, /telemetry, /bench-gateway /judge-demo and /quality-lab. A GitHub release does not deploy Wasmer. The [hosted check](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47265565693) found API 8.3.0 without Judge Demo Mode. Upload the inner final verified ZIP to the existing application, preserve storage and environment variables, then rerun [hosted verification](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/workflows/verify-hosted-showcase.yml). See [gateway guide](docs/BENCH_GATEWAY_V8.md).

## Previous releases

- [Forest & Ivory preview before Judge Demo](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.3.0-forest-ivory-preview)
- [Original 8.3.0 preview](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.3.0-preview)

- [8.1.0 preview](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.1.0-preview)

- [7.3.0 preview](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v7.3.0-preview)
- [7.2.1 preview](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v7.2.1-preview)
- [6.1.1 historical release](https://github.com/Shahid-Tan/VitalGuard-Pro/releases/tag/v6.1.1)

Educational synthetic training only; no real patient data, clinical decisions or clinical alarms.
