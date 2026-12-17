<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# JobPost Sentinel

**Find fake job postings with text analysis and OSINT, and produce scored,
sourced evidence reports for job-board trust-and-safety teams.**

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Category: cybersecurity](https://img.shields.io/badge/category-cybersecurity-darkred.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Spec Kit](https://img.shields.io/badge/SDLC-GitHub%20Spec%20Kit-6f42c1.svg)

> **Source of truth:** <https://git.architsec.com/Anxzik/jobpost-sentinel> (GitLab).
> The GitHub repository is a read-only mirror. Please open issues and merge requests on GitLab.

## What it does

1. **Reads a posting**: a saved JSON/HTML file, a posting URL, or a search
   page. Crawling is robots.txt-aware and rate-limited, and stops at any login
   wall or CAPTCHA.
2. **Analyses the text** against a registry of documented scam indicators:
   upfront fees, fake-cheque schemes, crypto or gift-card payments, reshipping,
   Telegram/WhatsApp-only contact, requests for SSN or bank details,
   unrealistic pay, no-interview hiring, pressure tactics.
3. **Cross-checks the claims with OSINT**: domain age (RDAP), mail records
   (DNS MX), website reachability, free-mail use, email/website mismatch,
   look-alike brand domains, company registries (SEC EDGAR, OpenCorporates),
   and the same description reused under other company names.
4. **Scores it from 0 to 100** (0 = very highly unlikely to be fraudulent,
   100 = extremely highly likely), with a separate confidence level.
5. **Writes a report** (Markdown, JSON, HTML) with every finding, its evidence
   and its source, the investigation results, and a short explanation of how
   the score was reached. For high scores it also writes a **submission
   packet** that you paste into Indeed's *Report job* form **after reviewing
   it**. Nothing is ever submitted automatically.

## Quick start

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e .
jobpost-sentinel analyze --offline -i examples/postings/scam_check_overpayment.json
cat reports/*/report.md
```

```text
 99/100 Very likely   https://www.indeed.com/viewjob?jk=0000000000000002
```

With OSINT enabled:

```bash
export JPS_CONTACT_EMAIL="you@your-org.example"   # required by SEC EDGAR's fair-access policy
jobpost-sentinel analyze -i suspicious.json -v
```

## Documentation

The full documentation is the project wiki. Its source is
[`docs/wiki/`](docs/wiki/Home.md), and CI publishes it to the GitLab and GitHub wikis.

| | |
|---|---|
| [Usage](docs/wiki/Usage.md) | Workflows, inputs, outputs, exit codes |
| [Scoring Methodology](docs/wiki/Scoring-Methodology.md) | Formula, bands, confidence, limitations |
| [Scoring Indicators](docs/wiki/Scoring-Indicators.md) | Every indicator and weight *(generated from code)* |
| [OSINT Sources](docs/wiki/OSINT-Sources.md) | What is queried, with what limits |
| [Submitting Reports to Indeed](docs/wiki/Submitting-Reports-to-Indeed.md) | Review checklist and manual submission |
| [Crawling Policy and Legal](docs/wiki/Crawling-Policy-and-Legal.md) | robots.txt, ToS, privacy, defamation |
| [Development Workflow](docs/wiki/Development-Workflow.md) | Spec Kit SDLC, branches, traceability |
| [Documentation Maintenance](docs/wiki/Documentation-Maintenance.md) | The seven measures that keep docs current |

## Responsible use

- A score is an **indicator-based estimate, not an accusation**. Verify the
  cited sources before you report anything.
- Indeed's Terms of Service restrict automated access. The crawler obeys
  robots.txt and stops when blocked, but **you** are responsible for having
  permission to crawl. File input is the default workflow.
- Report security issues privately: see [SECURITY.md](SECURITY.md).

## Contributing

Spec-driven development with [GitHub Spec Kit](https://github.com/github/spec-kit):
read [CONTRIBUTING.md](CONTRIBUTING.md), then `make install && make check`.

## Licence

[Apache License 2.0](LICENSE).
