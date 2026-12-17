# Common developer commands. `make check` runs what CI runs.
PY ?= .venv/bin/python
BIN := $(dir $(PY))

.PHONY: install lint test security docs docs-check check clean

install:
	python3 -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -e '.[dev]'

lint:
	$(BIN)black --check src tests tools
	$(BIN)flake8 src tests tools
	$(BIN)pylint src/jobpost_sentinel

test:
	$(BIN)pytest --cov

security:
	$(BIN)bandit -q -c pyproject.toml -r src tools
	$(BIN)pip-audit --skip-editable

docs:
	$(PY) tools/gen_docs.py

docs-check:
	$(PY) tools/gen_docs.py --check
	$(PY) tools/check_traceability.py
	$(PY) tools/check_links.py
	$(PY) tools/docs_freshness.py --warn-days 21

check: lint test security docs-check

clean:
	rm -rf build dist *.egg-info .coverage coverage.xml htmlcov reports
