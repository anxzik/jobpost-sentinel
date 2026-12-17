# Implementation Plan: Job Fraud Detection and Evidence Reporting

**Branch**: `001-job-fraud-detection` | **Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md)

## Summary

A Python CLI and library that ingests job postings (files or polite crawling),
applies a registry of text fraud indicators, runs OSINT cross-checks through
injected network clients, combines the findings in a deterministic, capped
log-odds model into a 1–99 score with a separate confidence level, and renders
sourced reports (Markdown, JSON, HTML) plus a manual submission packet.
Decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.10+ (CI matrix 3.10–3.13)

**Primary Dependencies**: httpx (HTTP), dnspython (MX lookups); dev: pytest, pytest-cov, jsonschema, black, flake8, pylint, bandit, pip-audit

**Storage**: Local SQLite file for the OSINT cache; reports as files

**Testing**: pytest with `httpx.MockTransport`, an injected DNS resolver and a fake clock; no real network

**Target Platform**: Linux, macOS and Windows command line; GitLab CI runners

**Project Type**: CLI and library (single project)

**Performance Goals**: < 1 s per posting offline; < 30 s online (dominated by polite delays)

**Constraints**: robots.txt compliance; ≥ 5 s per-host crawl delay; ≥ 1 s per-host API delay; no secrets on disk

**Scale/Scope**: Batches of up to hundreds of postings per run; single-threaded by design

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | How the design complies | Status |
|---|---|---|
| I. Evidence before accusation | `Finding.sources` required; scoring ignores unsourced findings; disclaimer in every format | ✅ |
| II. Lawful, polite collection | `PoliteClient` enforces robots.txt, delays, truthful UA and block stop, with no override flags | ✅ |
| III. Human in the loop | Only `submission.txt` is produced; no submission code exists | ✅ |
| IV. Explainable, deterministic | Single registry, `MODEL_VERSION`, explanation and contribution table, cached OSINT | ✅ |
| V. Test-first, offline | Injected clients; traceability check in CI | ✅ |
| VI. Docs are code | Generated pages, freshness, docs-impact, link checks in CI | ✅ |
| VII. Simplicity | Two runtime dependencies; stdlib HTML parser and SQLite | ✅ |

Post-design re-check: no violations, so the Complexity Tracking table is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-fraud-detection/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/report.schema.json
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/jobpost_sentinel/
├── models.py            # entities (data-model.md)
├── indicators.py        # indicator registry, caps, prior, bands, MODEL_VERSION
├── extract.py           # HTML/JSON → JobPosting
├── net.py               # PoliteClient
├── cache.py             # SQLite cache
├── scoring.py           # score, band, confidence, explanation
├── pipeline.py          # assess, assess_batch, duplicate detection
├── cli.py               # argparse CLI
├── analyzers/text.py
├── osint/domains.py     # offline domain heuristics
├── osint/checks.py      # OSINT checks
├── sources/indeed.py    # polite crawler helpers
├── sources/files.py     # file loaders
└── report/render.py     # md/json/html/submission/index

tests/
├── unit/  contract/  integration/  tools/  fixtures/

tools/                   # docs generation, freshness, impact, traceability, links, wiki sync, mirror setup
docs/wiki/               # wiki source (published by CI)
examples/postings/       # labelled fictional samples
```

**Structure Decision**: single project (Spec Kit option 1), with the library
under `src/` for import isolation and a thin CLI.

## Complexity Tracking

No constitution violations to justify.
