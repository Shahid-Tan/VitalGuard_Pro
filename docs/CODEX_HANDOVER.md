# VitalGuard Pro — engineering handover

## Current status — 8.4.0 stability source candidate

V8.4 adds new-run reconnection, bounded HTTP retries, lower waveform rendering workload, archive timeout/threaded database writes, WebView lifecycle recovery and local non-overwriting SQLite recovery. [Engineering notes](V8.4_STABILITY.md). The new release must pass CI; V8.3 final showcase is retained. Emulator smoke is not physical-device acceptance. No measured speed, battery or clinical performance claim is made.

### V8.3 baseline (historical verification)

The current source includes the independent Android/offline simulator, FastAPI SQLite numeric archive, connected /live workspace, /hospital staff authentication, optional SQLite/PostgreSQL checkpoints, digital twins, replay, handover, editable fictional care profiles and schedules, due/overdue reminders, contextual Vita and optional Ollama routing/general chat. The approved ICU monitor artwork is present. The local sample login is still only a demo gate.

Latest verified showcase release source: `51147bd10a73eb224ef73297075cf04e55cf750f`; [Aurora](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797275) · [Cross-platform](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797303) · [APK](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264797238) · [Release verification](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47264991935). All ten jobs across four workflows passed. PostgreSQL-enabled suite: 34 passed; cross-platform and release verification each 33 passed, one skipped. Desktop/mobile Judge Demo scenario, explanation, recovery and report export passed. APK v2/v3 signature, metadata and release checksums passed. Extracted website startup, version 8.3.0 and nine routes verified. [Published showcase APK and web ZIP](https://github.com/Shahid-Tan/VitalGuard_Pro/releases/tag/v8.3.0-showcase-preview). Android versionCode 11, 8.3.0-preview, com.vitalguard.pro.v830preview. Wasmer deployment and physical phone acceptance remain unverified. See [DOWNLOAD.md](../DOWNLOAD.md).

The later VG-DQ-1 quality lab passed [desktop/mobile CI](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47268328473). The next source adds the synthetic patient record tracker. Final release packaging, screenshot publication, hosted deployment and physical-device acceptance must be verified independently. [Final acceptance checklist](FINAL_ACCEPTANCE.md).

### Open verification and engineering priorities

- Wasmer public API returned 8.3.0 without `judge_demo_mode` in [hosted check](https://github.com/Shahid-Tan/VitalGuard_Pro/actions/runs/47265565693). Deploy the verified showcase ZIP, preserve storage and private settings, then verify theme, /judge-demo, /live and /hospital. Do not mark hosted acceptance complete until checked.
- Verify physical Android installation, microphone, audio, interruption and offline reload on the intended device. CI speech tests use test doubles.
- Verify optional local Ollama inference on a configured server. The default assistant remains grounded, not a fully general model.
- Preserve clinical-use restrictions. Production identity hardening, backup/restore, external model validation, real device integration and clinical assessment are not completed.
- Preserve genuine repository history and distinguish earlier foundations from later feature changes. Do not infer event eligibility from file modification timestamps.

## Historical handover (retained for provenance)

The following original engineering notes describe earlier releases and outstanding tasks **at that time**. They are not the current state. Where they conflict, use the current section above, actual source and CI results.

Prepared from the project conversation on 3 December 2026. This is a consolidated engineering handover, not a verbatim export of the chat. It records decisions, requests, known results and outstanding work. Treat the repository and build logs as the source of truth for implementation.

## 1. Project identity and goal

- Product: **VitalGuard Pro** (previous names: VitalGuard AI, VitalGuard Pro 2.0, VitalGuard 3.0, Motion 4.0, Aurora 5.0 / Soft Voice Edition).
- Tagline: Monitor smarter. Respond sooner.
- GM University hackathon; team: SYED SHAHID AFRIDI (U26E01DS021), Syed GD Maahir (U26E01DS066), Adnan Raza M (U26E01DS122). Branch not explicitly provided.
- Private repository: https://github.com/Shahid-Tan/VitalGuard-Pro
- Previously deployed website: https://vitalguard.wasmer.app/ (deployment version and live functionality must be verified independently).
- Objective: centralized ICU monitoring, multi-parameter deterioration warnings, prioritization of patients, reduction of avoidable alarm clutter, historical analysis and conversational assistance.
- Educational simulation only. No real hospital sensor feeds or patient records were acquired. No clinically validated diagnosis, prediction, alarm reduction or patient safety outcome is established.

## 2. Conversation history and decisions

1. Original concept: 10–20 simulated ICU beds, continuous HR, SpO2, blood pressure, temperature and infusion levels. Python simulation, WebSockets/MQTT, dark dashboard and NEWS2-like multi-parameter warnings.
2. Hackathon presentation: an 11-slide PPT was prepared for GM University, with problem, solution, architecture, mock 12-bed dashboard, ML, roadmap, demo and future scope. The PPT is a separate chat attachment, not necessarily in the repository.
3. First website: self-contained HTML/CSS/JavaScript offline demonstration, 12 beds, animated ECG-like waveforms, trends, risk ranking, infusion refill, alerts, CSV export, scenario controls. Rule-based anomaly logic at this stage. Synthetic lead-time demonstration is not clinical evidence.
4. Pro 2.0: separated HTML/CSS/JS/Python source, FastAPI, WebSockets, Isolation Forest fitted on synthetic examples, NEWS2 scoring, contextual chatbot, optional Ollama, expandable navigation, patient filters, audit log, Docker.
5. Launch 3.0: PWA, SQLite persistence, user accounts, sessions, historical vitals, alerts, simulation runs and audits. Backend tests were reported successful in prior chat; browser and physical-device checks were incomplete. Shared simulated workspace, not multi-hospital isolation.
6. User deployed an earlier website to Wasmer. It was observed displaying a Connecting state at one point. Do not infer that Aurora 5.0 or the Android build has been deployed there.
7. Motion 4.0: researched Motion.dev (motion.io was not the intended animation framework), cleaner primary sections Overview, Patients, Alerts, Vita AI; secondary tools collapsed; custom landing page, animated cards, smooth navigation, reduced-motion support, draggable voice assistant.
8. Aurora 5.0: references supplied by user: https://motionsites.ai/?prompt=growth-marketing-saas and https://motionsites.ai/?prompt=heart-health-dashboard . Public design descriptions informed an original indigo/purple glass theme; premium source prompts were not accessible. User wants professional animated software, not a cluttered dashboard. Added hospital login fields email, hospital ID, password, and removed the distracting "Browser demo" label. Keep the educational/synthetic-data disclosure.
9. Voice: user specifically wants a ChatGPT-like conversational interaction, including greetings such as "How are you?", natural replies, follow-up questions, automatic listen/reply/listen, text fallback and a small draggable assistant icon. User disliked harsh voice and approved softer, slower, female-style voice preference, voice selection and Test voice control. Android speech recognition and TTS bridge is implemented but physical audio behavior not tested. Default assistant is contextual/scripted, NOT equivalent to ChatGPT Realtime or a general-purpose LLM. Optional Ollama belongs to separate Python package; genuine generative integration remains an improvement.
10. Theme adjustment request: replace decorative beating heart with topic-relevant animated ICU monitoring, ECG and patient signal visuals; preserve the approved Aurora styling. Earlier response promised this change but did not provide a confirmed revised file. Treat it as pending unless current code proves otherwise.
11. Teacher/viva explanation: created separate animated patient data workflow landing page, covering virtual patient profiles, Python simulated readings, streaming, preprocessing, NEWS2, anomaly detection, risk priority, alerts, dashboard, history and assistant. Distinguish actual implemented behavior from proposed pipeline. Explain real sensors and clinical validation as future work.
12. Android request: installable APK and eventually Play Store, official name VitalGuard Pro, purple cube logo from screenshot. Use dark purple rounded-square background, light lavender outlined cube; not generic heart logo. Original PNG/SVG delivered separately; Android repo includes a matching vector drawable.
13. GitHub: user connected account Shahid-Tan, created dedicated private repo, assistant uploaded Android source and workflow after initial connector limitations. Do not modify unrelated repositories.
14. First Android build failed during android-actions/setup-android@v3 because it attempted obsolete SDK package "tools". Workflow replaced that action with runner SDK discovery and installation. Second build succeeded; APK signature/package metadata and checksum steps succeeded; artifact was downloaded and APK shared in chat. Later workflow hardening and privacy documentation were committed; their subsequent builds had not been confirmed at handover.

## 3. Current repository and verified build

- Android app: Java Activity + Android WebView serving bundled local HTML through an intercepted HTTPS local origin; JavaScript bridge for Android speech/TTS and CSV save.
- `app/src/main/assets/index.html`: bundled approved Aurora soft voice/login UI, synthetic data, JS bridge.
- `app/src/main/java/com/vitalguard/pro/MainActivity.java`: WebView, permission handling, native speech, TTS, local demo and hosted website menu.
- `app/src/main/AndroidManifest.xml`: app name and permissions.
- `app/src/main/res/drawable/ic_launcher.xml`: purple cube vector.
- `build.gradle`, `settings.gradle`, `gradle.properties`, `app/build.gradle`: AGP 8.10.1, Java 17, Gradle 8.11.1 in CI, compile/target SDK 36, min SDK 26, build tools 35.0.0. Verify compatibility before upgrading.
- Package com.vitalguard.pro; version 5.0.2, versionCode 2 at initial build.
- `.github/workflows/build-apk.yml`: push to main/manual build, SDK availability check, Gradle assembleDebug, apksigner verification, package label check and SHA256 artifact.
- `PRIVACY.md`: demo privacy limitations.
- First failed run: https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/46953392750
- Verified successful run #2: https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/46953621146
- Successful commit: 1297343c592a80de0a72bf8e2bc5f1b67686d9dd
- Artifact: https://github.com/Shahid-Tan/VitalGuard-Pro/actions/runs/46953621146/artifacts/15646115407 (ZIP, authenticated access, expiration applies).
- APK name: VitalGuard-Pro.apk; artifact VitalGuard-Pro-APK; debug-signed, not a Play Store release.
- Prior head before documentation handoff: 3e383421c3d3b1f4911ed026996324104190fd6d.
- The offline app is not synchronized with the Python backend. Its hosted option opens the separate website in a browser. Do not present local sample login as genuine authentication.
- As checked at handover, server/app.py is not present. The original Python server archive remains outside the repository; do not pretend it has been uploaded or silently replace it with an unrelated version.

## 4. Original separate deliverables

Conversation attachments (filenames are references, not paths inside this GitHub checkout):
- VitalGuard_AI_GM_University_Hackathon.pptx
- VitalGuard_AI_Source_Code.zip
- VitalGuard_Pro_Complete_Source.zip
- VitalGuard_3_Launch_App.zip
- VitalGuard_4_Motion_Edition.zip
- VitalGuard_Aurora_5_Full_Source.zip
- VitalGuard_Aurora_Soft_Voice_Source.zip
- VitalGuard_Aurora_Complete_Deployment.zip (preferred full-stack package to recover)
- VitalGuard_Workflow_Landing.zip
- VitalGuard_Pro_Android_Source.zip
- VitalGuard_Pro_APK_Automatic_Build.zip
- VitalGuard_Pro_One_Click_GitHub.zip
- VitalGuard_Pro_Purple_Cube_Logo.png / .svg
- VitalGuard-Pro.apk and VitalGuard-Pro-APK.zip (successful run #2)

If a source archive is needed, request that exact archive from the user or import it using a supported attachment flow; preserve the approved design and verify files before merging.

## 5. Next development priorities (not completed)

P0: preserve known-good APK and record its commit. Review actual Android source and latest Actions logs; fix only reproducible problems. Build a new debug APK, verify signature and checksum, test login, navigation, 12 beds, emergency scenario, alert acknowledgement, infusion, trends, CSV, voice start/stop, mic denial, continuous speech, app background/resume, orientation, and multiple screen sizes. Use emulator where available; clearly distinguish physical device testing.
P0: recover original full-stack Python package into a clearly separated server directory. Inspect dependencies, SQLite schema/migrations, auth and data paths; verify server on HTTPS with WebSocket support and durable storage. Do not include secrets or real patient data.
P1: deliver secure online integration in the Android app with authenticated API/WebSocket access, explicit offline/online mode and connection status, tenant isolation where needed, data handling review, no default real credentials. Keep sample demo safe.
P1: upgrade conversational assistant to an optional genuine model-backed voice experience with server-side secrets, consent, explicit educational scope, graceful fallback and gentle natural voice. Do not promise exact voice or network availability.
P1: complete ICU-themed motion change, simplify UI, maintain accessibility and contrast, preserve purple cube brand and user-approved soft voice. No decorative motion that obscures urgent alerts.
P2: prepare signed release AAB, privacy policy, data safety and health declarations, test release and Play Console requirements. User retains signing keys; do not commit keys, publish or incur charges without authorization.
P2: prepare a clear animated data workflow and viva explanation consistent with actual source; distinguish simulation from real hospital integration and avoid unsupported claims.

## 6. Working method

Inspect before editing. Make incremental, reviewable commits, preferably on a feature branch for substantial changes. Do not reset main, overwrite unrelated files or expose credentials. Verify the current head and run identifiers rather than assuming the latest build succeeded. Keep a short changelog and evidence of each test. Report what was actually completed, what remains blocked, and any decisions made without explicit user guidance. The project owner's desired experience is practical, simple, animated and genuinely functional, with minimal manual setup.
