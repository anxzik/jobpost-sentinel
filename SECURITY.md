<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=180 -->

# Security Policy

## Reporting a vulnerability

Please **do not** open a public issue. Use GitLab's **confidential issue**
feature on the project (tick *This issue is confidential*), or contact the
maintainers listed in `.gitlab/CODEOWNERS`.

Include the affected version, steps to reproduce, and the impact. We aim to
acknowledge within 5 working days and to agree on a disclosure date with you.

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x (latest) | ✅ |
| older | ❌ |

## Scope

In scope: the `jobpost-sentinel` package, its CLI and CI configuration. For
example: HTML/Markdown injection in reports, leaking API keys, bypassing
robots.txt or rate-limit enforcement, SSRF through crafted postings, unsafe
file paths in output.

Out of scope: vulnerabilities in third-party job boards or OSINT services
(report those to their owners).

## Hardening already in place

- HTML reports escape all posting content and load no scripts or external assets.
- API keys come from environment variables only, are redacted from errors,
  and `httpx` request logging is suppressed.
- CI runs bandit, pip-audit, GitLab SAST and Secret Detection on every MR, and
  dependency audits weekly.
