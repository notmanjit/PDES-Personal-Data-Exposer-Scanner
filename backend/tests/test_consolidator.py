import pytest
from backend.app.detectors.base import RawFinding
from backend.app.detectors.consolidator import consolidate_findings


def test_consolidate_overlapping_findings():
    # Regex found an email, and NER also found it at same span
    f_regex = RawFinding(
        entity_type="email",
        detector_source="regex",
        line_number=2,
        start_char=10,
        end_char=30,
        raw_value="test@example.com",
        masked_value="t***@example.com",
        rule_id="email_address"
    )
    f_ner = RawFinding(
        entity_type="person",
        detector_source="ner",
        line_number=2,
        start_char=10,
        end_char=30,
        raw_value="test@example.com",
        masked_value="t***m",
        rule_id="ner_person"
    )

    consolidated = consolidate_findings([f_regex, f_ner])
    assert len(consolidated) == 1
    # Upgraded to both detectors (FR-4.1)
    assert consolidated[0].detector_source == "both"
    # Specific type preferred
    assert consolidated[0].entity_type == "email"


def test_de_duplicate_exact_findings():
    f1 = RawFinding(
        entity_type="phone",
        detector_source="regex",
        line_number=5,
        start_char=10,
        end_char=24,
        raw_value="+1-202-555-0143",
        masked_value="***-***-0143",
        rule_id="phone_number"
    )
    f2 = RawFinding(
        entity_type="phone",
        detector_source="regex",
        line_number=5,
        start_char=10,
        end_char=24,
        raw_value="+1-202-555-0143",
        masked_value="***-***-0143",
        rule_id="phone_number"
    )

    consolidated = consolidate_findings([f1, f2])
    assert len(consolidated) == 1
