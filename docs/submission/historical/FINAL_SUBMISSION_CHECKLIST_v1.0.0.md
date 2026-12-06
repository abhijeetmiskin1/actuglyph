# ActuGlyph v1.0.0 — Final Submission Checklist

## 1. Frozen Release Identity
- **Version:** `ActuGlyph v1.0.0`
- **Source Commit (`v1.0.0` tag):** `81d7987`
- **Release Archive:** `actuglyph-v1.0.0.zip` (`SHA-256: 622e0c726e2874a979029a34ac15ff6e229d0fa9355c5a6fc50df54deb58d45b`)
- **Preserved Prior Archives:** `actuglyph-v0.3.0.zip`, `actuglyph-v1.0.0-rc.1.zip`, `actuglyph-v1.0.0-rc.2.zip`, `actuglyph-v1.0.0-rc.3.zip`
- **Automated Tests:** `34 / 34` passing (`0` failures)

## 2. Competition Eligibility & Deadline Reconciliation (CRITICAL)
- **Public FAQ vs. Official Organizer Email Conflict:**
  - The older public FAQ on `hack2skill.com/event/innodata` stated teams require 3–4 members and solo participation is not accepted.
  - **Official Hack2skill participant emails** sent on **30 Nov 2026** (*"Before You Submit: Check These Important Details"*) and **1 Dec 2026** (*"How to Submit Your Solution for Innodata AI Hackathon"*) explicitly publish an **"Updated Team Eligibility Criteria"** notice: *"Teams of 1–4 members are eligible for valid submissions, including solo participants. Solo submissions are now valid and will be considered for evaluation."*
  - **Owner Verification Action:** Confirm your registered team status inside your logged-in Hack2skill Participant Dashboard before clicking final submit.
- **Confirmed Program Dates (from Hack2skill official emails):**
  - Build Phase submission deadline: **6 December 2026, 11:59 PM IST** (confirmed verbatim in Dec 2 and Nov 30 Hack2skill reminder emails)
  - Evaluation: **7–14 December 2026**
  - Mentor Connects: **15 December 2026**
  - Grand Finale: **20 December 2026 (New Delhi)**
- **Remaining Private Portal Requirements (`S03: PARTIAL`):** Exact mandatory form fields, upload limits, and any organizer-mandated evaluation model list sit behind participant login at `hack2skill.com/event/innodata/dashboard/submissions`.

## 3. Credential Security Audit
- **Git history (`git rev-list HEAD`):** `0` credential matches.
- **Release archive (`actuglyph-v1.0.0.zip`):** `0` credential matches.
- **Evaluation logs (`runs/pilot/evaluation_gemini.jsonl`):** `0` credential matches (sanitized and `GeminiVisionAdapter` upgraded to `x-goog-api-key` header + error redaction).
- **Incident Note:** A Gemini API key appeared in plaintext in the pasted terminal transcript during setup. **Pause further use of that key and revoke/rotate it immediately in Google AI Studio.**

## 4. Submission-Ready Deliverables
- [x] `actuglyph-v1.0.0.zip` (frozen source release)
- [x] `submission_pack/` (compact Jury Evidence Pack with samples, certificates, live Gemini results, human audit, CounterForge/FaultTrace case study, performance, and SHA-256 checksums)
- [x] `RESEARCH_REPORT.md` (18-section evidence-backed technical report)
- [x] `PRESENTATION_OUTLINE.md` (8-slide presentation outline using real ActuGlyph images)
- [x] `DEMO_SCRIPT.md` (60s, 2m, 4m, and offline fallback demo scripts)
- [x] `JURY_QA.md` (14 judge Q&As grounded in actual implementation)
- [x] `ACCEPTANCE_MATRIX.md` (`A01–A18` PASS; `S01, S02, S04, S05` PASS; `S03` PARTIAL)

## 5. Minimum Unavoidable Owner Actions
1. **Revoke & rotate** the exposed Gemini API key in Google AI Studio (`aistudio.google.com/apikey`).
2. **Log in** to `hack2skill.com/event/innodata/dashboard/submissions`, confirm your solo/team registration status, check any portal-specific form fields, and upload your chosen release archive (`actuglyph-v1.0.0.zip` frozen fallback OR `actuglyph-v1.5.0-rc.6.zip` Physical Intelligence Discovery Studio) + `submission_pack/` + report/deck before **6 December 2026, 11:59 PM IST**.

## 6. Frozen `v1.0.0` Fallback vs. `v1.5.0-rc.6` Candidate Comparison

| Dimension | Frozen `v1.0.0` (`81d7987`) | Candidate `v1.5.0-rc.6` (Development Branch) |
| :--- | :--- | :--- |
| **Role** | Frozen official fallback baseline (untouched) | Full Physical Intelligence Discovery Studio candidate |
| **Automated Tests** | `34 / 34` passing | `77 / 77` passing (incl. 10-OS-process flock race, SceneDNA 2.0, Capsule 2.0 forged-hash tamper, Autopilot) |
| **Host Browser Acceptance** | Historical basic UI check | **PASS (`14/14` screenshots, `0` console errors)** on macOS host Chromium (`1440×900` + `390×844` mobile) |
| **3D & Spatial Planning** | 2D / layered assemblies | TwinLab 3D, PathForge 3D + independent Dijkstra oracle, Robust Twin (`Fraction` enclosures), ViewForge 24-task multiview |
| **Autonomous Discovery** | Manual pilot scripts | Atomic Campaigns (`fcntl.flock`), Strict Experiment Compiler, Hypothesis Lab, Boundary 2.0, Discovery Autopilot, UCB1 Frontier Bandit, Structural Difficulty, Research Capsule 2.0 |
| **Wheel & Archive Integrity** | `actuglyph-v1.0.0.zip` (`622e0c72...`) | Non-editable `actuglyph-1.5.0rc6-py3-none-any.whl` verified in clean `/tmp` venv; 0 secrets, 0 `.mission/` |
| **External Blockers** | Historical Gemini pilot (`N=24`) | Fresh rotated VLM credential (`S05`/`S06`/`D08`), real human review (`S09`), host Docker build (`N14` Docker leg) |
