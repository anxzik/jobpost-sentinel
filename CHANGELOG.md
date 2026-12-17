# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/). Scoring changes also state the
scoring `MODEL_VERSION`.

## [Unreleased]

## [0.1.0] - 2026-12-17

Scoring model 1.0.0 · report schema 1.0

### Added

- Spec Kit project scaffold, constitution v1.0.0 and spec `001-job-fraud-detection` (FR-001–FR-015).
- Posting input from JSON, JSONL, saved HTML and posting URLs; schema.org JSON-LD extraction.
- Polite crawler: robots.txt (RFC 9309), per-host delay and Crawl-delay, block/CAPTCHA stop.
- 23 indicators (12 text, 8 identity/infrastructure, 3 legitimacy) with category caps.
- OSINT checks: RDAP domain age, DNS MX, website reachability, free-mail, email/website
  mismatch, look-alike brand domains, SEC EDGAR, OpenCorporates (optional key), duplicate
  description detection across a batch.
- Deterministic log-odds score (1–99), bands, confidence, plain-language explanation.
- Markdown, JSON (with JSON Schema contract), HTML reports; submission packet for manual
  reporting to Indeed; batch index (Markdown/CSV).
- Local SQLite OSINT cache with TTL and `cache purge`.
- GitLab CI (lint, 4-version test matrix, security, docs checks, wiki publish, GitHub mirror,
  release) and GitHub Actions for the mirror.
- Wiki in `docs/wiki/` with generated reference pages and documentation-freshness tooling.
