# VitalGuard Pro — Ward Analysis & Handover Report v2

## Purpose and scope
The ward report is a structured operational summary for the VitalGuard Pro synthetic training environment. Version 2 adds a ward overview, descriptive observations over retained simulator history, due/overdue worklists, alert acknowledgement state, staff workflow history, and a printable I-PASS-inspired handover layout.

The report is not a clinical record, clinical decision-support system, validated early-warning score, diagnosis, treatment plan or substitute for a hospital's approved handover procedure. All beds, identifiers, readings, alerts and workflow records are generated fictional data.

## How healthcare teams commonly structure handovers
This design uses handover frameworks for information organization, not their clinical content:

1. **I-PASS (AHRQ):** Illness Severity; Patient Summary; Action List; Situation Awareness and Contingency Planning; Synthesis by Receiver. AHRQ describes the action list as tasks with timelines/ownership, and receiver synthesis as summarizing, asking questions and restating key actions.
2. **SBAR (AHRQ):** Situation, Background, Assessment and Recommendation/Request. It encourages concise, structured communication and explicit repeat-back.
3. **WHO patient handover solution:** encourages a standardized approach, SBAR, sufficient time for questions, and repeat-back/read-back as part of handovers.

The project uses I-PASS headings in the printable report because they make outstanding actions and receiver confirmation visible as separate items. It does not fabricate missing clinical history, treatment plans or contingency instructions.

## How to analyse a report responsibly
A safe review sequence for a real, approved clinical report is determined by the relevant institution and trained professionals. As an educational outline, common information-review steps are:

1. **Confirm context and provenance:** report timestamp, unit/ward, patient identifier, source system, reporting window and whether the observations are current.
2. **Check completeness:** note missing observations, stale timestamps, inconsistent units or unavailable history before interpreting a trend.
3. **Review the current snapshot:** compare observations with the documented context and validated local policy; do not interpret one number in isolation.
4. **Review change over time:** compare like-for-like observations, record the time window and identify missing samples. A rising/falling number alone is not a diagnosis or evidence of cause.
5. **Separate findings from actions:** identify open tasks, pending tests, acknowledged/unacknowledged alerts, owner and due time. The receiving team should be able to tell what remains to be done.
6. **Make uncertainty visible:** state when background, investigation results, contingency plan or trend history is absent rather than filling gaps with assumptions.
7. **Close the loop:** the receiving staff member should ask questions and repeat back key tasks according to the facility's approved procedure. This prototype marks receiver synthesis as not captured.

## Version 2 report sections

### Executive overview
- Total virtual beds and status counts/percentages.
- Active, acknowledged and unacknowledged simulator alerts.
- Upcoming, due, overdue, completed and cancelled fictional care checks.
- Number of beds with fewer than two retained history samples.

### Per-bed observation analysis
- Current generated readings for HR, SpO₂, systolic/diastolic pressure, temperature and respiratory rate.
- Up to ten retained synthetic samples.
- For each metric: sample count, first/latest value, minimum/maximum, numeric change and direction (increasing, decreasing, unchanged, insufficient data).
- The trend section states explicitly that direction is descriptive only and does not assign clinical meaning.

### Worklists and workflow history
- Open simulated alerts and their acknowledgement state.
- Due/overdue fictional care checks, without reproducing free-text task labels.
- Structured staff workflow event types, timestamps, counts and any open demo follow-up request.
- Staff usernames are deliberately excluded from exports.

### I-PASS-inspired handover prompts
- **Illness severity:** simulator status/risk only, explicitly not clinical severity.
- **Patient summary:** virtual bed, ward, scenario, snapshot and recent trend.
- **Action list:** open demo care checks, active alerts and staff workflow history.
- **Situation awareness:** observed attention factors; no contingency plan is invented.
- **Synthesis by receiver:** explicitly shown as not captured, so the document does not imply that read-back occurred.

### Printable report
The hospital portal retains a full JSON export and adds a printable HTML export. The HTML can be opened in a browser and printed or saved as a PDF by the user. It includes executive totals, findings, a bed table, trend summaries, worklists, staff workflow and I-PASS prompts.

## Design and evidence references
- Agency for Healthcare Research and Quality (AHRQ), **Tool: I-PASS** (TeamSTEPPS). Explains the five I-PASS handoff components and receiver synthesis. https://www.ahrq.gov/teamstepps-program/curriculum/communication/tools/ipass.html
- AHRQ, **Tool: SBAR** (TeamSTEPPS). Explains Situation, Background, Assessment and Recommendation/Request and repeat-back. https://www.ahrq.gov/teamstepps-program/curriculum/communication/tools/sbar.html
- World Health Organization, **Communication During Patient Hand-Overs**, Patient Safety Solutions, Volume 1, Solution 3 (May 2007). Recommends standardized handovers, SBAR and read-back/repeat-back. https://cdn.who.int/media/docs/default-source/patient-safety/patient-safety-solutions/ps-solution3-communication-during-patient-handovers.pdf
- AHRQ Patient Safety Network, **Handoffs** (Primer). Summarizes I-PASS and SBAR and discusses structured handoff practices. https://psnet.ahrq.gov/primer/handoffs
- Making Healthcare Safer IV (2025), **Use of structured handoff protocols for within-hospital unit transitions: a systematic review**. Its abstract reports moderate-certainty evidence for I-PASS reducing medical errors/adverse events, and lower-certainty evidence for SBAR outcomes. https://pubmed.ncbi.nlm.nih.gov/40306923/

## Important limitations
- Simulator status/risk thresholds and generated data are not validated for real patients.
- No NEWS2, MEWS, qSOFA or other clinical score is implemented or implied.
- No clinical reference ranges, diagnosis, treatment, medication changes or escalation instructions are generated.
- The trend direction field is not labelled as improvement or deterioration.
- Real patient history, examination, allergies, medication reconciliation, laboratory/imaging results, treatment plans, code status and advance directives are not represented.
- Staff ownership, verbal handover and receiver read-back are not captured by the report.
- Production use would need institution-approved clinical governance, identity/access controls, privacy/security, validated integrations, retention rules, usability evaluation and applicable regulatory review.
