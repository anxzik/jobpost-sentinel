---
description: "Task list for 001-job-fraud-detection"
---

# Tasks: Job Fraud Detection and Evidence Reporting

**Input**: Design documents from `/specs/001-job-fraud-detection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Required by constitution principle V; each test cites its FR IDs.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [x] T001 Scaffold with `specify init` (Spec Kit 1.5.2.dev0, Claude integration) and write `.specify/memory/constitution.md`
- [x] T002 Create `pyproject.toml` (httpx, dnspython; dev tools), `.flake8`, `.gitignore`, `Makefile`
- [x] T003 [P] Configure black/flake8/pylint/bandit settings in `pyproject.toml`

## Phase 2: Foundational

- [x] T004 Entities in `src/jobpost_sentinel/models.py` (data-model.md)
- [x] T005 Indicator registry, caps, prior, bands, `MODEL_VERSION` in `src/jobpost_sentinel/indicators.py`
- [x] T006 [P] `PoliteClient` in `src/jobpost_sentinel/net.py` with tests in `tests/unit/test_net.py`
- [x] T007 [P] SQLite cache in `src/jobpost_sentinel/cache.py`
- [x] T008 Offline test harness in `tests/conftest.py` (network guard, mock transport, fake clock)

## Phase 3: User Story 1 – Score a single posting (P1) 🎯 MVP

- [x] T009 [P] [US1] Tests: `tests/unit/test_extract.py`, `tests/unit/test_text_analyzer.py`, `tests/unit/test_scoring.py`
- [x] T010 [US1] Extraction in `src/jobpost_sentinel/extract.py` and `sources/files.py`
- [x] T011 [US1] Text rules in `src/jobpost_sentinel/analyzers/text.py`
- [x] T012 [US1] Scoring, confidence, explanation in `src/jobpost_sentinel/scoring.py`
- [x] T013 [US1] Markdown/JSON/HTML in `src/jobpost_sentinel/report/render.py`; contract test `tests/contract/test_report_schema.py`
- [x] T014 [US1] Labelled samples `examples/postings/` and `tests/integration/test_sample_set.py` (SC-001)

## Phase 4: User Story 2 – OSINT cross-checks (P1)

- [x] T015 [P] [US2] Tests `tests/unit/test_osint_checks.py`, `tests/unit/test_domains.py`
- [x] T016 [US2] Offline domain heuristics in `src/jobpost_sentinel/osint/domains.py`
- [x] T017 [US2] RDAP, MX, website, SEC EDGAR, OpenCorporates checks in `src/jobpost_sentinel/osint/checks.py`
- [x] T018 [US2] Batch duplicate-template detection in `src/jobpost_sentinel/pipeline.py`

## Phase 5: User Story 3 – Polite crawling (P2)

- [x] T019 [US3] Tests `tests/integration/test_crawl_and_cli.py` (robots refusal, delays, errors)
- [x] T020 [US3] `src/jobpost_sentinel/sources/indeed.py` and `crawl` CLI command

## Phase 6: User Story 4 – Submission packet (P2)

- [x] T021 [US4] Tests in `tests/unit/test_render.py` (threshold, length, review banner)
- [x] T022 [US4] `to_submission`, `write_reports`, `write_index` in `report/render.py`; CLI flags

## Phase 7: Polish & Cross-Cutting

- [x] T023 CLI in `src/jobpost_sentinel/cli.py` (analyze, crawl, indicators, cache)
- [x] T024 [P] Docs tooling: `tools/gen_docs.py`, `docs_freshness.py`, `docs_impact.py`, `check_traceability.py`, `check_links.py` with `tests/tools/test_doc_tools.py`
- [x] T025 [P] Wiki pages in `docs/wiki/` (hand-written with doc-meta, plus generated)
- [x] T026 [P] `.gitlab-ci.yml`, `.github/workflows/{ci,wiki}.yml`, `tools/sync_wiki.sh`, `tools/setup_mirror.sh`, `tools/set_repo_topics.sh`
- [x] T027 [P] README, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, CHANGELOG, LICENSE (Apache-2.0), templates, CODEOWNERS
- [ ] T028 (in progress: GitLab project created on git.architsec.com; GitHub mirror pending) Create the GitLab project, push, enable push mirror to GitHub, set topics, add `WIKI_PUSH_TOKEN`, create the weekly schedule (needs maintainer credentials)
- [x] T029 Replace the project URL placeholders with `git.architsec.com/Anxzik/jobpost-sentinel`

## Dependencies & Execution Order

Setup → Foundational → US1 → US2 (needs the scoring and render paths from US1)
→ US3 and US4 in parallel → Polish. T028–T029 need external accounts.
