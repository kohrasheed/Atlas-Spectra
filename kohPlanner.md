# KOH Planner

## Planning Horizon
- Date created: 2026-02-15
- Scope: Atlas-Spectra roadmap (agent rollout planning, scan consolidation, architecture reporting)

---

## Required TODO List (Immediate Action Items)

These are the critical items needed to make the application production-ready:

### Core Functionality (Already Completed ✅)
- [x] CLI entry point with argparse
- [x] Inventory CSV reader with required column validation
- [x] Scan JSON reader (masscan-like format)
- [x] Agent rollout planner (criticality-based waves)
- [x] Consolidated report generator (JSON)
- [x] Mermaid architecture diagram generator
- [x] Markdown summary report

### Must-Have Before Production ✅ (Completed)
- [x] **Add `requirements.txt`** — Dependency manifest for reproducible installs
- [x] **Add IP format validation** — Uses `ipaddress` module for IPv4/IPv6 validation
- [x] **Add duplicate system_id check** — Detects and reports duplicate system IDs
- [x] **Add empty required field validation** — Validates all required fields are non-empty
- [x] **Add scan JSON schema validation** — Validates IP format, port numbers, and structure
- [x] **Add unit tests for core modules** — 43 tests for `planner.py`, `consolidator.py`, `diagram.py`, `io_utils.py`
- [x] **Add CLI integration tests** — 6 tests for success/failure paths
- [x] **Add error handling with clear messages** — ValidationError with user-friendly messages

### Should-Have (Quality of Life) 🟡
- [ ] Add `pyproject.toml` for modern packaging
- [ ] Add structured logging with log levels
- [ ] Add `--verbose` / `--quiet` CLI flags
- [ ] Add `--validate-only` dry-run mode
- [ ] Add progress indicators for large inventories

---

## Future TODO List (Prioritized)

### Phase 1 — Foundation Hardening (Next 1–2 weeks)
- [x] Add input validation for inventory fields (IP format, duplicate system IDs, empty required values).
- [x] Add strict schema validation for scan JSON records and reject malformed files with clear errors.
- [x] Add unit tests for `planner.py`, `consolidator.py`, and `diagram.py`.
- [x] Add CLI tests for successful and failure paths.
- [x] Add `requirements.txt` or `pyproject.toml` for explicit dependency and packaging management.
- [ ] Add structured logging with log levels (`INFO`, `WARNING`, `ERROR`) and optional log file output.

### Phase 2 — Reporting Quality (Next 2–4 weeks)
- [ ] Add risk scoring per system based on exposed ports and criticality.
- [ ] Add service classification (management ports, database ports, web ports, unknown).
- [ ] Include summary charts data output (JSON) for dashboard integrations.
- [ ] Add change-detection between two report runs (new/closed ports, reachability changes).
- [ ] Add report metadata section (scan window, source files, data freshness).
- [ ] Add environment-level and owner-level rollups in summary markdown.

### Phase 3 — Operationalization (Next 1–2 months)
- [ ] Add configuration file support (`config.yaml`) for default paths and behavior.
- [ ] Add export option for CSV report output.
- [ ] Add optional API mode (read-only endpoints to fetch latest outputs).
- [ ] Add artifact versioning and timestamped output directories.
- [ ] Add CI pipeline (lint, tests, build checks) via GitHub Actions.
- [ ] Add pre-commit hooks for formatting and static checks.

### Phase 4 — Scale & Governance (Next quarter)
- [ ] Add multi-tenant/project support with separate inventories and outputs.
- [ ] Add RBAC/auth integration for report access if API mode is enabled.
- [ ] Add audit trail for all runs (who ran, when, input sets, output hash).
- [ ] Add policy checks for unauthorized scan input sources.
- [ ] Add data retention and redaction controls for sensitive metadata.
- [ ] Add signed release process and SBOM generation.

## Activity Plan (Recurring)

### Daily Activities
- [ ] Review previous run logs for parse failures and data quality issues.
- [ ] Validate that newly added inventory systems meet schema requirements.
- [ ] Triage open issues and prioritize blocker fixes.

### Weekly Activities
- [ ] Run full test suite and close flaky test cases.
- [ ] Review report diffs and investigate major service exposure changes.
- [ ] Groom backlog and move ready items into current sprint.
- [ ] Review dependency/security alerts and patch high-severity findings.

### Monthly Activities
- [ ] Review roadmap progress against phases and re-prioritize.
- [ ] Perform documentation review (`README.md`, examples, runbook).
- [ ] Validate architecture diagram quality with platform/security stakeholders.
- [ ] Run resilience checks on larger inventories and optimize performance.

## Suggested Milestones
- M1: Validation + test baseline complete.
- M2: Risk scoring + diff reporting shipped.
- M3: CI/CD + config-driven operations shipped.
- M4: Governance, audit, and enterprise controls complete.

## Definition of Done (Per Feature)
- [ ] Tests added or updated.
- [ ] Error handling and user-facing messages verified.
- [ ] Output format documented.
- [ ] README/examples updated where needed.
- [ ] Backward compatibility considered.
