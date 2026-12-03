# Download VitalGuard Pro

## Current tested preview: 7.2.1

- [Android preview APK and SHA-256 checksum (ZIP)](https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/47090833603/artifacts/15710413281)
- [Complete Python website deployment package (ZIP)](https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/47090833603/artifacts/15710912784)
- [Aurora build and regression checks](https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/47090833603)
- [Cross-platform browser checks](https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/47090833669)
- [Source changes and review](https://github.com/Shahid-Tan/VitalGuard-Pro/pull/7)

Sign in to an authorized GitHub account to download private Actions artifacts. Extract the Android artifact, then install the APK using the normal Android installer. Extract the outer website artifact to obtain the inner deployable ZIP. Actions artifacts expire according to repository retention settings; 7.2.1 has not been published as a permanent release asset here.

Android preview: versionName 7.2.1-preview, versionCode 8, package com.vitalguard.pro.v721preview, minimum Android 8.0 (API 26), target SDK 36. Debug-signed; a separate preview package avoids overwriting earlier versions. Physical installation and actual microphone/speaker testing are not verified. Keep Play Protect enabled. Check the supplied checksum before installing.

The APK runs the offline synthetic simulator. The connected hospital portal runs separately on a hosted Python server. On iPhone/iPad use the HTTPS web app, not the APK.

## Hosted website

- [Existing hosted website](https://vitalguard.wasmer.app/)
- [Expected release-version endpoint](https://vitalguard.wasmer.app/api/version)

The host must return version 7.2.1 and serve the new care interface before it can be called updated. A Ready deployment status alone is insufficient. Hospital administrator activation requires an owner-configured private setup token and persistent storage. See [README](README.md).

## Historical release

[6.1.1 prerelease](https://github.com/Shahid-Tan/VitalGuard-Pro/releases/tag/v6.1.1) is retained as an earlier build, not the current 7.2.1 preview.

Synthetic educational simulation only. No real patient records, clinical prescriptions or medical-device use.
