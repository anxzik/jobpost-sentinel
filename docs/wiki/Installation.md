<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=180 -->

# Installation

## Requirements

- Python **3.10 or newer** (CI tests 3.10 to 3.13)
- Network access to the OSINT sources you want to use (see [OSINT Sources](OSINT-Sources)).
  Without network access, use `--offline`.
- Runtime dependencies: `httpx` (HTTP) and `dnspython` (MX lookups). Nothing else.

## From source (recommended while the project is pre-1.0)

```bash
git clone https://git.architsec.com/Anxzik/jobpost-sentinel.git
cd jobpost-sentinel
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
jobpost-sentinel --version
```

For development, install the extra tools (pytest, black, flake8, pylint, bandit, pip-audit):

```bash
pip install -e '.[dev]'
make check
```

## Verify the installation

```bash
jobpost-sentinel analyze --offline -i examples/postings/scam_upfront_fee.json --out /tmp/jps
```

You should see a line such as `99/100 Very likely https://www.indeed.com/viewjob?jk=…`
and find `report.md`, `report.json`, `report.html` and `submission.txt` under `/tmp/jps/`.

## Uninstall

```bash
jobpost-sentinel cache purge   # remove cached OSINT answers
pip uninstall jobpost-sentinel
```

See also: [Configuration](Configuration), [Usage](Usage).
