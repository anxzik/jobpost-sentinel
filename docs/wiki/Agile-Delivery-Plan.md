<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=30 -->

# Agile Delivery Plan

The project runs **two-week Scrum sprints** with Kanban-style flow inside each
sprint. Each Spec Kit feature (`specs/NNN-*`) is an **epic**; its user stories
are GitLab issues, and `tasks.md` gives the sprint backlog. This page has a
30-day review interval because plans change.

## Ceremonies (lightweight, open-source friendly)

| Ceremony | When | Output |
|---|---|---|
| Backlog refinement | Weekly, async on issues | Issues with acceptance criteria and a spec reference |
| Sprint planning | Sprint start | Milestone with committed issues |
| Async stand-up | Daily, issue comments or chat | Blockers surfaced |
| Review / demo | Sprint end | Release notes, sample reports |
| Retrospective | Sprint end | One improvement issue labelled `process` |

## Definition of Ready

- The issue references a spec (`specs/NNN-*`) and its FR or user-story IDs.
- Acceptance criteria are in Given/When/Then form.
- Docs impact is identified (which wiki pages change).

## Definition of Done

- Code, tests (citing FR IDs) and docs are merged together, with the pipeline green.
- Generated docs are regenerated; changed hand-written pages are `--bump`ed.
- CHANGELOG has an *Unreleased* entry.
- For scoring changes: `MODEL_VERSION` bumped, and the sample set still meets SC-001.

## Roadmap

| Sprint | Epic / goal | Key stories | Status |
|---|---|---|---|
| 1 | **001 Job fraud detection – MVP** | US1 score a posting, US2 OSINT cross-checks | ✅ Done (v0.1.0) |
| 1 | 001 (cont.) | US3 polite crawling, US4 submission packet, docs automation, CI/CD, mirror | ✅ Done (v0.1.0) |
| 2 | **002 Calibration** | Collect a labelled public dataset (e.g. the EMSCAD fake job postings corpus) plus reviewed reports; fit weights by logistic regression; publish precision/recall; bump model to 2.0.0 | Planned |
| 3 | **003 Wider OSINT** | Companies House (UK) and other registries; certificate-transparency first-seen date; phone-number type (VoIP) via an offline numbering plan; reverse search of logo images | Planned |
| 4 | **004 Multilingual rules** | Rule packs per language; language detection; Spanish and French first | Planned |
| 5 | **005 Analyst workflow** | Review queue (accept/reject with reason) feeding the calibration set; signed, hash-stamped report bundles for evidence retention | Planned |
| 6 | **006 Integrations** | Ingest from authorised feeds (e.g. a job-board partner API or connector); export to STIX 2.1 for threat-intelligence platforms | Planned |

## Metrics we track

| Metric | Target |
|---|---|
| SC-001 sample-set accuracy | 100 % of samples on the right side of 60/40 |
| Precision at score ≥ 60 (after calibration) | ≥ 0.9 |
| Pipeline duration (MR) | < 5 min |
| Overdue doc pages | 0 |
| Mean time to merge a reviewed MR | < 3 days |
