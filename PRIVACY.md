# VitalGuard Pro 7.2.1 — privacy and intended use

This is an educational synthetic ICU simulation, not a medical device. Do not enter real patient details, genuine hospital credentials, prescriptions or other sensitive information.

## Offline web and Android

The local simulator generates fictional names, ages, condition histories, care activities and vital readings. IndexedDB may store the current simulation, bounded alerts/events and up to 3,600 numeric archive records when available. Device or browser storage can be cleared or evicted. Clear site/app data to remove local records and preferences; this does not remove server records. The sample sign-in is a demonstration gate, not authentication.

## Optional numeric archive synchronization

Explicit Sync archive requests send bounded numeric synthetic records to the configured HTTPS server. SQLite retains up to 3,600 readings per workspace. A random 64-character bearer key grants access; its SHA-256 hash is stored server-side. The local archive key may be retained for convenience. Never share the key publicly. DELETE /api/archive removes the corresponding server archive; local records may be synced again. The native app does not automatically synchronize its offline simulation with the server.

## Connected ICU and hospital training portal

The separate /live interface shares fictional ward state between holders of a private workspace key. The /hospital interface uses named training accounts with server-side admin, clinician and viewer authorization. Passwords are salted and hashed using PBKDF2-SHA256 (600,000 rounds); session tokens are hashed in SQLite and expire after eight hours. Session cookies are HttpOnly and SameSite Strict, Secure by default on HTTPS. The account and audit database contains fictional staff usernames, roles, session metadata and a bounded activity log (up to 2,000 entries). The operator creates the initial admin using a private setup token. Do not reuse actual hospital passwords.

Live workspace state is temporary by default; optional SQLite/PostgreSQL checkpoints store fictional profiles, schedules, readings, reminders and bounded replay/events. The protected host storage must be configured explicitly. A live workspace deletion via DELETE /api/v1/live/workspace is separate from deleting the numeric archive or staff account database. Staff disabling revokes sessions; it is not a comprehensive personal-data erasure workflow. The operator must manage retention, access and backups, and avoid unrestricted public exposure. The prototype uses one application worker/replica and is not a production identity provider.

## Voice and chat

Microphone permission is requested for voice conversation. Android/browser speech recognition may use a network speech service operated by the device or browser provider. The app does not intentionally retain audio recordings. Speech playback uses the device/browser text-to-speech engine. Connected Vita requests include the question and virtual-bed context; its replies derive from authorized fictional records. Connected conversation history is held in the browser interface, with no separate server chat transcript database.

Optional local Ollama intent classification and general nonclinical chat require explicit host configuration. They receive the question text; the model is not supplied patient records or control tools. Do not include sensitive information in questions. General model output may be inaccurate. Vita is not a clinical advisor.

## External bench telemetry (7.3.0 preview)

A separate nonclinical telemetry workspace accepts only bounded numeric signals and sender timestamps, not patient names or identifiers. Separate random read/write credentials are hashed server-side and are not saved by the page. Data are held in single-process volatile memory, limited to 16 channels and 60 recent samples per channel; sessions expire after 30 minutes of inactivity or can be deleted using the write key. Use HTTPS and keep credentials private. This feature does not authenticate physical medical devices, associate data with patients or control the ICU simulator. No actual patient measurements are authorized.
