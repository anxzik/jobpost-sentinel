<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=120 -->

# Configuration

All configuration is by command-line flags (see [CLI Reference](CLI-Reference))
and environment variables. There is no config file, and secrets never go in files.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `JPS_CONTACT_EMAIL` | unset | Contact address sent in the User-Agent to SEC EDGAR, which requires one under its fair-access policy. Without it, the SEC check is `skipped`. |
| `OPENCORPORATES_API_TOKEN` | unset | Enables the OpenCorporates registry check. The token is added only to the outgoing request and is redacted from errors; it never appears in reports or logs. |
| `JPS_CACHE_DIR` | `$XDG_CACHE_HOME/jobpost-sentinel` or `~/.cache/jobpost-sentinel` | Where the OSINT cache (`osint-cache.sqlite3`) is stored. |
| `XDG_CACHE_HOME` | `~/.cache` | Standard base for the cache directory. |

## Useful flags

| Flag | Default | Notes |
|---|---|---|
| `--offline` | off | No network at all; text and contact analysis only. |
| `--delay` | 5 | Seconds between requests to the same crawled host. A higher robots.txt `Crawl-delay` wins. |
| `--cache-ttl` | 604800 (7 days) | How long OSINT answers are reused. |
| `--threshold` | 60 | Minimum score for writing `submission.txt`. |
| `--format` | all | `md`, `json`, `html`, a comma-separated mix, or `all`. |
| `-v` / `-vv` | warnings only | Info / debug logging to stderr. `httpx` is held at WARNING so URLs that carry tokens are never logged. |

## Running in CI or on a schedule

```bash
export JPS_CONTACT_EMAIL="trust-safety@your-org.example"
jobpost-sentinel analyze -i inbox/postings.jsonl --out "reports/$(date +%F)" --format json,md
```

Store `OPENCORPORATES_API_TOKEN` as a masked, protected CI/CD variable, never in
the repository.
