import pytest
from backend.app.detectors.pattern_engine import PatternEngine


def test_email_detection():
    engine = PatternEngine()
    text = "Please reach out to support@example.com or admin.root@sub.domain.co.uk for issues."
    findings = engine.detect(text)
    emails = [f for f in findings if f.entity_type == "email"]
    assert len(emails) == 2
    assert emails[0].masked_value.endswith("@example.com")
    assert emails[0].detector_source == "regex"


def test_credit_card_detection():
    engine = PatternEngine()
    # Contains valid Visa credit card
    text = "Card transaction processed for 4532015112830366."
    findings = engine.detect(text)
    cc_findings = [f for f in findings if f.entity_type == "credit_card"]
    assert len(cc_findings) == 1
    assert cc_findings[0].masked_value == "****-****-****-0366"


def test_api_keys_detection():
    engine = PatternEngine()
    text = """
    AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"
    GITHUB_TOKEN = "ghp_1234567890abcdefghijklmnopqrstuvwx"
    """
    findings = engine.detect(text)
    keys = [f for f in findings if f.entity_type == "api_key"]
    assert len(keys) >= 2
    rule_ids = [k.rule_id for k in keys]
    assert "aws_access_key" in rule_ids
    assert "github_token" in rule_ids
