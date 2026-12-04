# Final educational showcase acceptance

Use fictional data only; this is not a medical device. Preserve earlier release tags.

## Release
- Confirm final prerelease `v8.3.0-final-showcase-preview` exists with APK, direct website ZIP, package-info and SHA256SUMS; verify checksums and CI.
- Android preview remains debug-signed, package com.vitalguard.pro.v830preview, versionCode 11, Android 8.0+. Keep Play Protect enabled. Resolve certificate mismatch before reinstalling.

## Wasmer (owner action)
1. Download the final verified website ZIP; extract the outer Actions wrapper once if using artifacts.
2. Existing app: Python preset, root at ZIP root, install `pip install -r requirements.txt`, start `python main.py`. Preserve storage, database and private settings; keep gateway disabled unless separately protected.
3. Upload and deploy; inspect build logs if it fails. Retain last good version.
4. Run hosted verification. Confirm version 8.3.0, judge_demo_mode, signal_quality_lab and patient_record_tracker, health, theme and routes. Use a fresh browser context; test isolated judge and authorized fictional hospital workspaces including viewer restrictions.

## Physical Android (owner action)
- [ ] Verify SHA-256 and install normally on target phone.
- [ ] Open Forest & Ivory login, sample workspace, patient detail and care planner.
- [ ] Check offline use, restart persistence, rotation, background/resume.
- [ ] Test Vita text, microphone denial/grant, speech playback and interruption.
- [ ] Check hosted connected pages, Judge Demo, Signal Quality Lab and hospital record tracker in browser.
- [ ] Record phone model, Android version, APK hash and actual outcomes.

Do not mark hosted or physical acceptance complete without observed results. Freeze new features until release and demo acceptance are complete.
