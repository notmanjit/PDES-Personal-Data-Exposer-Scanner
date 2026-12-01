import pytest
from backend.app.detectors.ner_engine import NEREngine


def test_ner_person_detection():
    engine = NEREngine()
    text = "Assigned To: Alice Walker\nReviewer: Dr. Gregory House\nStatus: Pending"
    findings = engine.detect(text)
    persons = [f for f in findings if f.entity_type == "person"]
    assert len(persons) >= 1
    assert any("Alice Walker" in p.raw_value or "Gregory House" in p.raw_value for p in persons)


def test_ner_location_and_org():
    engine = NEREngine()
    text = "Organization: Springfield General Hospital LLC\nAddress: 742 Evergreen Terrace, Springfield"
    findings = engine.detect(text)
    orgs = [f for f in findings if f.entity_type == "organization"]
    locs = [f for f in findings if f.entity_type == "location"]
    assert len(orgs) >= 1
    assert len(locs) >= 1
