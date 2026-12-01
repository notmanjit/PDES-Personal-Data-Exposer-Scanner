import pytest
from backend.app.detectors.base import RawFinding
from backend.app.risk.risk_engine import RiskEngine


def test_entity_weights_and_classification():
    engine = RiskEngine()
    
    # API key finding should be Critical or High (FR-5.2)
    f_key = RawFinding(
        entity_type="api_key",
        detector_source="regex",
        line_number=1,
        start_char=0,
        end_char=20,
        raw_value="AKIAIOSFODNN7EXAMPLE",
        masked_value="AKIA****************"
    )
    scored = engine.score_findings([f_key], file_path="config.py")
    assert scored[0].risk_level in ("Critical", "High")
    assert scored[0].risk_score >= 8.0

    # Location should be Low
    f_loc = RawFinding(
        entity_type="location",
        detector_source="ner",
        line_number=1,
        start_char=0,
        end_char=10,
        raw_value="California",
        masked_value="C********a"
    )
    scored_loc = engine.score_findings([f_loc], file_path="notes.txt")
    assert scored_loc[0].risk_level == "Low"


def test_file_context_modifier():
    engine = RiskEngine()
    f_email = RawFinding(
        entity_type="email",
        detector_source="regex",
        line_number=1,
        start_char=0,
        end_char=15,
        raw_value="admin@local.host",
        masked_value="a***@local.host"
    )

    # In .env file, severity increases (FR-5.3)
    scored_env = engine.score_findings([f_email], file_path="/app/.env")
    # In test file, severity is reduced
    scored_test = engine.score_findings([f_email], file_path="/app/tests/test_mock.py")

    assert scored_env[0].risk_score > scored_test[0].risk_score


def test_proximity_scoring():
    engine = RiskEngine()
    # Name, Address, and Phone closely co-located on lines 1, 2, 3 (FR-5.4)
    f_name = RawFinding(entity_type="person", detector_source="ner", line_number=1, start_char=0, end_char=10, raw_value="John Doe", masked_value="J******e")
    f_addr = RawFinding(entity_type="location", detector_source="ner", line_number=2, start_char=0, end_char=20, raw_value="123 Main St", masked_value="1*********t")
    f_phone = RawFinding(entity_type="phone", detector_source="regex", line_number=3, start_char=0, end_char=12, raw_value="555-019-2834", masked_value="***-***-2834")

    scored = engine.score_findings([f_name, f_addr, f_phone], file_path="customers.csv")
    for s in scored:
        assert "Proximity risk" in s.justification
