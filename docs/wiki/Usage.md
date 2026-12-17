<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# Usage

Every flag is listed in the generated [CLI Reference](CLI-Reference). This page
shows the common workflows.

## 1. Analyse a saved posting (no network)

```bash
jobpost-sentinel analyze --offline -i examples/postings/scam_check_overpayment.json
```

`--offline` runs the text rules and the offline contact checks (free-mail,
mismatched domains, look-alike brands). Confidence is reported as *Low*
because no OSINT cross-checks ran.

Accepted inputs (`-i` can be repeated):

| File | Contents |
|---|---|
| `.json` | one posting object, a list of them, or raw schema.org `JobPosting` JSON-LD |
| `.jsonl` | one posting object per line |
| `.html` / `.htm` | a job page saved from a browser |

A posting object uses these fields (all optional except `source_url`):
`source_url, title, company, location, salary, description, date_posted,
company_website, emails, phones, links`.

## 2. Analyse with full OSINT

```bash
export JPS_CONTACT_EMAIL="you@your-org.example"   # enables SEC EDGAR (fair-access policy)
export OPENCORPORATES_API_TOKEN="…"               # optional
jobpost-sentinel analyze -i suspicious.json -v
```

## 3. Analyse a posting URL

```bash
jobpost-sentinel analyze -u "https://www.indeed.com/viewjob?jk=0123456789abcdef"
```

The URL is fetched only if the site's `robots.txt` allows it, after the
configured delay, and the crawler stops on any login wall or CAPTCHA. Read
[Crawling Policy and Legal](Crawling-Policy-and-Legal) before you do this.

## 4. Crawl a search results page

```bash
jobpost-sentinel crawl "https://www.indeed.com/jobs?q=data+entry&l=Remote" --max 10
```

Indeed's `robots.txt` may disallow search pages. If it does, the command
refuses with `robots.txt disallows …` and fetches nothing. This is intended
behaviour. Use file input for postings you obtained through permitted channels.

## 5. Batch runs and the summary index

When more than one posting is analysed, the tool also:

- compares descriptions and flags **the same text posted under different
  company names** (`duplicate_text_other_company`), and
- writes `index.md` and `index.csv` in the output folder, sorted by score.

## Output layout

```text
reports/
├── index.md / index.csv                  # batch runs only
└── <company>-<title>-<hash>/
    ├── report.md        # human-readable report
    ├── report.json      # machine-readable, matches the published schema
    ├── report.html      # self-contained, safe to open in a browser
    └── submission.txt   # only when score ≥ --threshold (default 60)
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | reports written |
| 1 | error (bad input, network-only action with `--offline`, …) |
| 2 | nothing to analyse (no inputs, or every URL was refused or blocked) |

## Next steps

- Read the report: [Report Format](Report-Format)
- Send it: [Submitting Reports to Indeed](Submitting-Reports-to-Indeed)
