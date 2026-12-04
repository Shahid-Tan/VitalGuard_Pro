# VG-DQ-1 — Signal Integrity & Data Quality Lab

## Purpose
VG-DQ-1 is a deterministic educational signal-quality demonstration for fictional numeric streams. It adds an operational quality-control view alongside the synthetic ICU simulator. It does not diagnose, predict, recommend treatment, validate a medical device, repair data, or change the VG-TREND-1 risk score.

## Why this feature was selected
The repository already contains a bounded synthetic ICU workspace, an experimental trend lab and a separate external telemetry lab. This module fills a distinct demonstration gap: it makes the quality of incoming observations visible before users interpret trends.

External research supports this design direction:

1. **FDA — Methods and Tools for Effective Postmarket Monitoring of AI-Enabled Medical Devices.** The FDA describes monitoring changes in model inputs, output performance and causes of performance variation; it identifies input distribution changes and out-of-distribution inputs as areas of study. This supports making input integrity and freshness visible as independent operational signals.  
   https://www.fda.gov/medical-devices/medical-device-regulatory-science-research-programs-conducted-osel/methods-and-tools-effective-postmarket-monitoring-artificial-intelligence-ai-enabled-medical-devices

2. **FDA / IMDRF — Good Machine Learning Practice guiding principles.** The FDA's summary of the January 2025 IMDRF document points to lifecycle-oriented quality practices for AI-enabled medical devices. VG-DQ-1 is an educational illustration, not a claim of GMLP compliance.  
   https://www.fda.gov/medical-devices/artificial-intelligence-enabled-medical-devices/good-machine-learning-practice-medical-device-development-guiding-principles

3. **NIST AI Risk Management Framework — Trustworthiness characteristics.** NIST identifies validity and reliability, safety, security and resilience, accountability and transparency, explainability, privacy and fairness as important trustworthiness characteristics. The new page emphasizes transparent flags and deterministic rules rather than an opaque prediction.  
   https://airc.nist.gov/airmf-resources/airmf/3-sec-characteristics/

4. **METRIC framework, npj Digital Medicine (2024).** This systematic review describes data-quality dimensions for trustworthy AI in medicine, including timeliness, representativeness and informativeness, and discusses informative missingness and duplicate data. VG-DQ-1 implements a narrow subset: timestamp freshness, completeness estimates, duplicates, cadence, flatline patterns and simple numeric bounds.  
   https://doi.org/10.1038/s41746-024-01196-4

5. **FDA — Real-world evidence data quality and integrity (2025 guidance).** The guidance discusses quality-control processes and assessment of completeness, accuracy and consistency over time, including missingness and out-of-range values. VG-DQ-1 uses these as design prompts for synthetic test cases, not as a regulatory implementation.  
   https://www.hhs.gov/guidance/sites/default/files/hhs-guidance-documents/FDA/real-world-evidence-medical-devices-guidance-2025.pdf

## Implemented checks

| Check | Method | Interpretation |
|---|---|---|
| Completeness | Estimates missing expected intervals from unique timestamps and configured cadence | A timestamp gap may indicate a missing sample; it does not impute the value |
| Freshness | Compares newest sample time with analysis time | Flags streams older than 2.5 expected intervals |
| Duplicate records | Counts repeated timestamps and sequence identifiers | Flags duplicated records; does not silently deduplicate the source |
| Ordering | Counts timestamps that move backwards in arrival order | Flags out-of-order arrival |
| Cadence | Flags intervals differing from the configured interval by more than 25% | Demonstrates timing irregularity |
| Input sanity | Counts values outside broad, documented demonstration bounds | These are engineering demo bounds, not clinical reference ranges |
| Possible flatline | Flags six consecutive available values that are exactly equal | A possible source issue for inspection, not proof of sensor failure |
| Future timestamps | Flags timestamps more than one expected interval ahead of the analysis clock | Highlights clock synchronization concerns |

## Scenario coverage
The UI generates seven fictional scenarios: nominal, missing sample, stale stream, duplicate record, flatline, out-of-range input and irregular cadence. The browser test exercises all seven. No patient input, telemetry credential, persistence or external device is used.

## Design and safety boundaries
- Deterministic analysis, maximum 120 samples per call.
- Expected cadence defaults to five seconds and can be configured between one and sixty seconds through the module API.
- The report presents component measurements and explicit flags, not a clinical risk probability.
- The good, review and poor labels refer only to this demo's data-integrity checks.
- No interpolation, automatic correction, signal filtering, diagnosis, treatment suggestion or clinical alarm is performed.
- The module is read-only and does not alter the patient simulation, history, alerts or VG-TREND-1 scoring.
- Generated samples are fictional and are not stored.

## Validation plan
Automated unit and API tests cover the nominal stream, missing interval, stale stream, duplicate timestamps/sequences, flatline, out-of-range value, irregular cadence, empty stream, malformed input, bounded input size, page route, API cache headers and version feature registration. A Playwright browser test covers scenario selection, rendered results, mobile viewport behavior and JSON export.

## Future work (not implemented)
A real-world deployment would require validated source-specific schemas, calibrated sensor/device specifications, documented clock synchronization, clinically governed thresholds where appropriate, security and privacy controls, prospective testing, usability evaluation and regulatory review as applicable. This prototype intentionally does not claim any of those.
