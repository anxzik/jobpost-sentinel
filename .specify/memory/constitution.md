<!--
Sync Impact Report
- Version change: (template) -> 1.0.0
- Added principles: I-VII (all new)
- Added sections: Legal & Data-Handling Constraints, Development Workflow & Quality Gates, Governance
- Templates requiring updates: none (plan-template "Constitution Check" reads gates from this file) ✅
- Follow-up TODOs: none
-->

# JobPost Sentinel Constitution

## Core Principles

### I. Evidence Before Accusation (NON-NEGOTIABLE)

Every score the tool produces MUST be traceable to specific, cited evidence.
A report never states that a person or company *is* a scammer; it states which
fraud indicators were observed, where each observation came from (URL or data
source plus retrieval time), and how much each one moved the score. A finding
without a source MUST NOT contribute to the score.

### II. Lawful and Polite Collection

Collection MUST respect `robots.txt`, honour rate limits, identify itself with a
truthful User-Agent, and never bypass logins, CAPTCHAs, paywalls or other access
controls. Only publicly available information may be used. When a site's
`robots.txt` disallows a path, the tool MUST refuse and tell the operator why,
rather than work around it.

### III. Human in the Loop

The tool produces reports for a human analyst to review. It MUST NOT submit
reports to Indeed (or anyone else) automatically. Submission is a deliberate,
manual act by a person who has read the report.

### IV. Explainable, Deterministic Scoring

The 0–100 score MUST be computed by a documented, deterministic model whose
weights live in one registry in the code. The same input and the same OSINT
answers MUST give the same score. Every report includes the top contributing
indicators and a plain-language explanation of how the score was reached.

### V. Test-First, Offline-Testable

New behaviour starts with a failing test. The full test suite MUST run without
network access (network calls are injected and mocked). Every functional
requirement in a spec MUST be referenced by at least one test (`FR-xxx` in the
test's docstring); CI enforces this.

### VI. Documentation Is Code

Docs live in the repository, are reviewed in the same merge request as the code,
and are checked by CI: generated reference pages must match the code, every
wiki page carries an owner and a review date that CI enforces, and code changes
without a matching docs or changelog change fail the pipeline unless explicitly
waived.

### VII. Simplicity and Minimal Dependencies

Prefer the Python standard library. Each third-party dependency must justify
itself in `research.md`. Optional OSINT providers that need API keys are
disabled unless a key is configured, and the tool still works without them.

## Legal & Data-Handling Constraints

- No personal data beyond what appears in the public posting is collected.
- Reports MUST include the disclaimer that scores are indicators, not findings
  of fact, and that the subject may be legitimate.
- API keys come only from environment variables; they are never written to
  reports, logs or the repository.
- Cached responses are stored locally and can be purged with one command.

## Development Workflow & Quality Gates

Work follows the Spec Kit flow: `constitution → specify → clarify → plan →
tasks → analyze → implement → converge`. Each feature lives in
`specs/NNN-short-name/` on a branch of the same name.

A merge request may merge only when all of these pass in CI:
black, flake8, pylint (score ≥ 9.0), pytest with coverage ≥ 85 %, bandit,
pip-audit, requirement traceability, generated-docs drift check, docs freshness
check and docs-impact check.

## Governance

This constitution supersedes other practice documents. Amendments are made by
merge request that updates this file, bumps the version (MAJOR for removed or
redefined principles, MINOR for new principles or sections, PATCH for wording)
and updates the Sync Impact Report. Reviewers MUST check new work against the
principles above.

**Version**: 1.0.0 | **Ratified**: 2026-12-17 | **Last Amended**: 2026-12-17
