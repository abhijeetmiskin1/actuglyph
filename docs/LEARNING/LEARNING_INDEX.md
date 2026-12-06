# Learning & Technical Reference Index

This index organizes the key architectural, Harbor integration, testing, and security documentation for the ActuGlyph Harbor Coding Task Factory:

1. **Audit & Governance**
   - [Project Audit](../audit/PROJECT_AUDIT.md) — Baseline inventory and gap closure.
   - [Defect Register](../audit/DEFECT_REGISTER.md) — Tracked defects, fixes, and host runtime blockers.
   - [Architecture Map](../audit/ARCHITECTURE_MAP.md) — Module layout across ActuGlyph + `task_factory/`.
   - [Security Review](../audit/SECURITY_REVIEW.md) — Secret hygiene, path/shell hardening, and container isolation.
2. **Harbor v0.25.0 & Task Design**
   - [Harbor Integration Guide](../HARBOR_INTEGRATION.md) — `harbor==0.25.0` schema, `environment_mode="shared"`, and CLI commands.
   - [Task Format Specification](../TASK_FORMAT.md) — `pallets/click` `8.5.1` provenance and 5-task catalog.
3. **Verification & Delivery**
   - [Demo & Execution Evidence](../DEMO_EVIDENCE.md) — Real `nop`/`oracle`/`negative`/reproducibility results and host Docker commands.
   - [Release Notes](../RELEASE_NOTES.md) — Summary of v3.3.0 Coding Task Factory additions.
   - [Main README](../../README.md) — Quickstart, CLI, API, and frontend walkthrough.
