<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=120 -->

# Architecture

## Data flow

```mermaid
flowchart LR
    subgraph Input
        F[Local files<br/>.json .jsonl .html]
        U[Posting URLs]
        S[Search URL]
    end
    S -->|expand_search| U
    U -->|PoliteClient<br/>robots.txt · delay · block stop| X[extract.parse_html]
    F --> X2[extract.parse_record / parse_html]
    X --> P[(JobPosting)]
    X2 --> P
    P --> T[analyzers.text<br/>regex indicator rules]
    P --> O[osint.checks<br/>contacts · RDAP · MX · website · SEC · OpenCorporates]
    P --> D[pipeline.duplicate_findings<br/>batch only]
    O <-->|cached| C[(SQLite cache)]
    T --> FND[(Findings)]
    O --> FND
    D --> FND
    FND --> SC[scoring<br/>caps · prior · logistic · clamp]
    SC --> A[(Assessment)]
    A --> R[report.render<br/>md · json · html · submission · index]
```

## Modules

| Module | Responsibility | Depends on |
|---|---|---|
| `models.py` | Dataclasses: `JobPosting`, `Finding`, `Source`, `OsintResult`, `Contribution`, `Assessment` | stdlib |
| `indicators.py` | **Single registry** of indicators, weights, category caps, prior, bands, `MODEL_VERSION` | stdlib |
| `extract.py` | HTML/JSON → `JobPosting`; JSON-LD first; contact extraction; truncation | stdlib |
| `net.py` | `PoliteClient`: robots.txt, per-host throttling, block detection | httpx |
| `cache.py` | SQLite key/value cache with TTL | stdlib |
| `sources/indeed.py` | Canonical job URLs, search-page expansion, sequential crawl | net, extract |
| `sources/files.py` | Load `.json`, `.jsonl`, `.html` | extract |
| `analyzers/text.py` | Apply text rules and style heuristics → findings with quoted evidence | indicators |
| `osint/domains.py` | Offline helpers: registrable domain, free-mail list, look-alike brands | stdlib |
| `osint/checks.py` | Each OSINT check → `(results, findings)`; `run_all` contains failures | net, cache, dnspython |
| `scoring.py` | Contributions, score, band, confidence, explanation | indicators |
| `pipeline.py` | `assess`, `assess_batch`, duplicate-template detection | all of the above |
| `report/render.py` | All output formats from one `report_dict` | models |
| `cli.py` | argparse CLI; `build_parser()` also generates the CLI docs | everything |

## Design decisions

| Decision | Alternatives considered | Why |
|---|---|---|
| Rule registry + log-odds scoring | ML classifier; LLM judgement | Explainable, deterministic, testable, no training data needed for v1 (principle IV). A calibrated model is a later epic. |
| Category caps | Plain sum | Stops clusters of near-duplicate weak signals from dominating. |
| Separate confidence | Lower the score on failed lookups | Missing evidence is not evidence of fraud. |
| stdlib `html.parser` | BeautifulSoup, lxml | One fewer dependency; JSON-LD covers most job boards (principle VII). |
| Injected HTTP client and DNS resolver | Monkeypatching globals | All tests run offline and deterministically (principle V). |
| No auto-submission | Automate Indeed's form | No public API; human review required (principle III). |
| Clamp to 1–99 | 0–100 | Signals that an automated estimate is never certain. |

## Extension points

- **New indicator:** add to `indicators.py` (+ patterns for text rules), bump `MODEL_VERSION`, run `make docs`.
- **New OSINT check:** see [OSINT Sources](OSINT-Sources#adding-a-new-source).
- **New input source:** add a module under `sources/` that returns `JobPosting` objects.
- **New output format:** add a renderer in `report/render.py` built from `report_dict()`.
