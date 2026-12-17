<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# JobPost Sentinel Wiki

JobPost Sentinel is an open-source **cybersecurity / trust-and-safety tool**
that looks for fraudulent job postings. It reads a posting, matches it against
documented scam indicators, checks its claims against public sources (OSINT),
and writes a report with:

- a **fraud-likelihood score from 0 to 100**, where 0 means *very highly
  unlikely* to be fraudulent and 100 means *extremely highly likely*,
- the **investigation results** (each OSINT check, what it found, and its source),
- a **short explanation** of why and how the score was reached, and
- a **submission packet** you can paste into Indeed's "Report job" form after
  you have reviewed it.

> **The tool never submits anything by itself, and a score is not an
> accusation.** A human reads every report before acting on it. See
> [Crawling Policy and Legal](Crawling-Policy-and-Legal).

## Start here

| If you want to… | Read |
|---|---|
| Install it | [Installation](Installation) |
| Analyse your first posting in 2 minutes | [Usage](Usage) |
| Know what every flag does | [CLI Reference](CLI-Reference) *(generated)* |
| Understand the score | [Scoring Methodology](Scoring-Methodology) and [Scoring Indicators](Scoring-Indicators) *(generated)* |
| Know which public sources are queried | [OSINT Sources](OSINT-Sources) |
| Read or parse a report | [Report Format](Report-Format) |
| Send a report to Indeed | [Submitting Reports to Indeed](Submitting-Reports-to-Indeed) |
| Configure API keys and caching | [Configuration](Configuration) |
| Know what is allowed when crawling | [Crawling Policy and Legal](Crawling-Policy-and-Legal) |
| See how the code fits together | [Architecture](Architecture) |
| Contribute a change | [Development Workflow](Development-Workflow) and [Testing](Testing) |
| Understand the pipelines and the GitHub mirror | [CI/CD and Mirroring](CI-CD-and-Mirroring) |
| Keep these docs accurate | [Documentation Maintenance](Documentation-Maintenance) |
| See the delivery plan | [Agile Delivery Plan](Agile-Delivery-Plan) |
| Fix a problem | [Troubleshooting and FAQ](Troubleshooting-and-FAQ) |

## Project facts

| | |
|---|---|
| Language | Python 3.10+ |
| Licence | Apache-2.0 |
| Primary repository | GitLab (source of truth) |
| Mirror | GitHub (read-only, pushed automatically) |
| Development process | [GitHub Spec Kit](https://github.com/github/spec-kit) spec-driven development |
| Category / topics | cybersecurity, osint, fraud-detection, job-scam, trust-and-safety |

## How this wiki stays current

This wiki is **not edited in the GitLab or GitHub wiki UI**. Its source is
`docs/wiki/` in the repository. Pages are reviewed in the same merge request as
the code and published to both wikis by CI. Reference pages are generated
from the code, and every hand-written page has an owner and a review date that
CI enforces. Details: [Documentation Maintenance](Documentation-Maintenance).
