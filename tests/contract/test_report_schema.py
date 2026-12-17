"""report.json must satisfy the published contract."""

import json

import httpx
import jsonschema
import pytest

from conftest import NOW, ROOT, SAMPLES, load_sample, make_client, mx_resolver, rdap_body

from jobpost_sentinel.osint.checks import OsintContext
from jobpost_sentinel.pipeline import assess
from jobpost_sentinel.report.render import to_json

SCHEMA = json.loads(
    (ROOT / "specs/001-job-fraud-detection/contracts/report.schema.json").read_text()
)


@pytest.mark.parametrize("sample", sorted(p.name for p in SAMPLES.glob("*.json")))
def test_offline_reports_match_schema(sample, offline_ctx):
    """FR-007: every sample's offline report validates against the schema."""
    report = json.loads(to_json(assess(load_sample(sample), offline_ctx)))
    jsonschema.validate(report, SCHEMA)


def test_online_report_matches_schema():
    """FR-007: a report with OSINT sources (mocked) validates against the schema."""

    def handle(request):
        if request.url.host == "rdap.org":
            return httpx.Response(200, json=rdap_body("2026-12-01T00:00:00Z"))
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, text="home")

    client, _, _ = make_client(handle, delay=0)
    ctx = OsintContext(client=client, env={}, now=NOW, mx_resolver=mx_resolver())
    report = json.loads(to_json(assess(load_sample("scam_check_overpayment.json"), ctx)))
    jsonschema.validate(report, SCHEMA)
    assert any(r["source"] for r in report["osint"] if r["provider"] == "rdap")
