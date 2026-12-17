"""Text indicator rules."""

import pytest

from jobpost_sentinel import indicators
from jobpost_sentinel.analyzers.text import analyze
from jobpost_sentinel.models import JobPosting

CASES = [
    ("upfront_payment", "You must pay a $50 training fee before starting."),
    ("upfront_payment", "A refundable deposit secures your seat."),
    (
        "check_or_overpayment",
        "Mobile deposit the check and send the remaining amount to our vendor.",
    ),
    ("irreversible_payment_method", "Buy Apple gift cards for the client."),
    ("irreversible_payment_method", "We pay in USDT or Bitcoin."),
    ("reshipping", "Receive packages at your home address and reship them."),
    ("off_platform_messaging", "Add our manager on Telegram for the interview."),
    ("off_platform_messaging", "Text me at 555-0100."),
    ("sensitive_data_request", "Send your social security number with the application."),
    ("sensitive_data_request", "Provide a copy of your driver's license and bank account details."),
    ("unrealistic_pay", "Earn up to $5,000 weekly."),
    ("unrealistic_pay", "$250 per hour for typing."),
    ("no_interview_hiring", "No interview needed, hired immediately."),
    ("urgency_pressure", "Apply now, limited slots remain."),
    ("no_experience_high_reward", "No experience required. Work from home today."),
]


@pytest.mark.parametrize(("indicator_id", "text"), CASES)
def test_rule_fires_with_quote(indicator_id, text):
    """FR-003, FR-008: each rule fires on its phrase, quoting it, with a source."""
    posting = JobPosting(source_url="https://jobs.example/1", description=text + " " + "x" * 400)
    found = {f.indicator_id: f for f in analyze(posting)}
    assert indicator_id in found
    finding = found[indicator_id]
    assert finding.evidence.startswith('"')
    assert finding.sources and finding.sources[0].url == "https://jobs.example/1"
    assert finding.weight == indicators.get(indicator_id).weight


def test_clean_text_has_no_findings():
    """FR-003: an ordinary, detailed description triggers nothing."""
    text = (
        "We are hiring a backend engineer to build APIs in Python. You will work with a team "
        "of six, join design reviews, and support production systems. Interviews include a "
        "phone screen and a technical discussion. Salary $120,000 per year plus benefits. "
    ) * 2
    assert analyze(JobPosting(source_url="u", description=text)) == []


def test_style_rules():
    """FR-003: shouting and very short descriptions are weak signals."""
    shouting = JobPosting(source_url="u", description="EARN MONEY FAST!!!!! " * 10)
    ids = {f.indicator_id for f in analyze(shouting)}
    assert "shouting_style" in ids
    short = JobPosting(source_url="u", description="Great job. Apply.")
    assert "very_short_description" in {f.indicator_id for f in analyze(short)}


def test_one_finding_per_indicator():
    """FR-003: repeated phrases produce one finding per indicator."""
    posting = JobPosting(source_url="u", description="telegram " * 30 + "x" * 400)
    ids = [f.indicator_id for f in analyze(posting)]
    assert ids.count("off_platform_messaging") == 1


def test_local_input_source_label():
    """FR-008: postings without a URL still get a source."""
    finding = analyze(JobPosting(source_url="", description="no interview"))[0]
    assert finding.sources[0].url == "posting (local input)"
