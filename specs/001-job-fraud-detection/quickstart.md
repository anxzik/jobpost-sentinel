# Quickstart: validate feature 001 end to end

```bash
make install
make check                       # lint, tests (incl. SC-001), security, docs checks
```

## US1 – score a single posting

```bash
.venv/bin/jobpost-sentinel analyze --offline -i examples/postings/scam_upfront_fee.json --out /tmp/q1
grep "Fraud-likelihood score" /tmp/q1/*/report.md     # expect ≥ 70
```

## US1 – legitimate posting

```bash
.venv/bin/jobpost-sentinel analyze --offline -i examples/postings/legit_software_engineer.json --out /tmp/q2
grep "Fraud-likelihood score" /tmp/q2/*/report.md     # expect ≤ 30
```

## US2 – OSINT (needs network)

```bash
export JPS_CONTACT_EMAIL="you@your-org.example"
.venv/bin/jobpost-sentinel analyze -i examples/postings/legit_software_engineer.json --out /tmp/q3 -v
# .example domains do not exist, so RDAP/MX report "unavailable" or "no MX records". This
# exercises the failure paths; use a real posting to see positive OSINT results.
```

## US3 – polite crawling

Covered offline by `tests/integration/test_crawl_and_cli.py` (mocked site
with a disallowing robots.txt). Against a live site, `crawl` refuses
disallowed search URLs with `robots.txt disallows …`.

## US4 – submission packet

```bash
ls /tmp/q1/*/submission.txt                 # present (score ≥ 60)
ls /tmp/q2/*/submission.txt 2>/dev/null || echo "none, as expected"
```

## Contract

```bash
.venv/bin/pytest tests/contract -q          # report.json validates against contracts/report.schema.json
```
