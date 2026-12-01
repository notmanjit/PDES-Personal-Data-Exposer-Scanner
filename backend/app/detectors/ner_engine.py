import re
from typing import List, Optional
from backend.app.config_loader import get_config_manager, ConfigManager
from backend.app.detectors.base import BaseDetector, RawFinding, mask_sensitive_value


class NEREngine(BaseDetector):
    """
    Named Entity Recognition (NER) detector for unstructured sensitive data
    (Person Names FR-3.1, Addresses/Locations FR-3.2, Organizations FR-3.3).
    Implements swappable interface (FR-3.4).
    Supports spaCy / Presidio analyzer with zero-failure local heuristic fallback.
    """

    def __init__(self, config_manager: Optional[ConfigManager] = None):
        self.config_manager = config_manager or get_config_manager()
        self.spacy_nlp = None
        self._init_spacy_if_available()

    def _init_spacy_if_available(self):
        try:
            import spacy
            model_name = self.config_manager.scanner_config.get("ner", {}).get("spacy_model", "en_core_web_sm")
            try:
                self.spacy_nlp = spacy.load(model_name)
            except Exception:
                # If model is not downloaded yet, fallback to rule-based NER
                self.spacy_nlp = None
        except ImportError:
            self.spacy_nlp = None

    def detect(self, text: str, file_path: str = None) -> List[RawFinding]:
        """Detect entities from text using spaCy if available, augmented by heuristic rules."""
        findings: List[RawFinding] = []
        if not text:
            return findings

        # Run spaCy if available
        if self.spacy_nlp is not None:
            findings.extend(self._detect_spacy(text, file_path))
        else:
            findings.extend(self._detect_rule_ner(text, file_path))

        return findings

    def _detect_spacy(self, text: str, file_path: str = None) -> List[RawFinding]:
        findings = []
        doc = self.spacy_nlp(text)
        lines = text.splitlines(keepends=True)

        for ent in doc.ents:
            ent_type = None
            if ent.label_ == "PERSON":
                ent_type = "person"
            elif ent.label_ in ("GPE", "LOC", "FAC"):
                ent_type = "location"
            elif ent.label_ == "ORG":
                ent_type = "organization"

            if ent_type:
                # Calculate line number
                line_no = text[:ent.start_char].count("\n") + 1
                findings.append(RawFinding(
                    entity_type=ent_type,
                    detector_source="ner",
                    line_number=line_no,
                    start_char=ent.start_char,
                    end_char=ent.end_char,
                    raw_value=ent.text,
                    masked_value=mask_sensitive_value(ent.text, ent_type),
                    rule_id=f"spacy_{ent.label_.lower()}",
                    meta_data={
                        "label": ent.label_,
                        "model": "spacy",
                        "file_path": file_path
                    }
                ))
        return findings

    def _detect_rule_ner(self, text: str, file_path: str = None) -> List[RawFinding]:
        """
        Deterministic, offline rule-based NER engine for Person names,
        physical addresses, and organizations (FR-3.1, FR-3.2, FR-3.3, NFR-2.1).
        """
        findings = []
        lines = text.splitlines()
        char_offset = 0

        # Contextual Person Name patterns (e.g. "Name: John Smith", "Employee: Jane Doe", "Contact: Robert Vance")
        person_patterns = [
            re.compile(r'(?i)\b(?:name|full[ _]name|employee|candidate|patient|user|author|contact|owner|assigned[ _]to)\s*[:=]\s*["'']?([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})["'']?'),
            re.compile(r'\b(?:Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b')
        ]

        # Physical address patterns (Street, Road, Ave, Boulevard, PIN / Zip codes)
        address_patterns = [
            re.compile(r'(?i)\b(?:address|location|residence|billing[ _]address|shipping[ _]address)\s*[:=]\s*["'']?([^"\'\r\n]{10,80})["'']?'),
            re.compile(r'\b\d{1,5}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\s+(?:Street|St\.?|Avenue|Ave\.?|Boulevard|Blvd\.?|Road|Rd\.?|Lane|Ln\.?|Drive|Dr\.?|Court|Ct\.?|Way)\b'),
            re.compile(r'\b(?:PIN|Zip|Postal)\s*(?:Code)?\s*[:=-]?\s*([0-9]{5,6}(?:-[0-9]{4})?)\b')
        ]

        # Organization patterns
        org_patterns = [
            re.compile(r'\b[A-Z][A-Za-z0-9&.\- ]{2,30}\s+(?:Inc\.?|Corp\.?|LLC|Ltd\.?|Corporation|Enterprises|Technologies|Solutions|Consulting|Group)\b'),
            re.compile(r'(?i)\b(?:organization|company|org|employer|vendor)\s*[:=]\s*["'']?([A-Za-z0-9&.\- ]{2,40})["'']?')
        ]

        for line_idx, line in enumerate(lines, start=1):
            line_len = len(line)

            # Person detection
            for rx in person_patterns:
                for match in rx.finditer(line):
                    val = match.group(1) if match.groups() else match.group(0)
                    start_pos = char_offset + match.start(1 if match.groups() else 0)
                    findings.append(RawFinding(
                        entity_type="person",
                        detector_source="ner",
                        line_number=line_idx,
                        start_char=start_pos,
                        end_char=start_pos + len(val),
                        raw_value=val,
                        masked_value=mask_sensitive_value(val, "person"),
                        rule_id="ner_person_rule",
                        meta_data={"file_path": file_path, "context": "rule_ner"}
                    ))

            # Address / Location detection
            for rx in address_patterns:
                for match in rx.finditer(line):
                    val = match.group(1) if match.groups() else match.group(0)
                    start_pos = char_offset + match.start(1 if match.groups() else 0)
                    findings.append(RawFinding(
                        entity_type="location",
                        detector_source="ner",
                        line_number=line_idx,
                        start_char=start_pos,
                        end_char=start_pos + len(val),
                        raw_value=val,
                        masked_value=mask_sensitive_value(val, "location"),
                        rule_id="ner_location_rule",
                        meta_data={"file_path": file_path, "context": "rule_ner"}
                    ))

            # Organization detection
            for rx in org_patterns:
                for match in rx.finditer(line):
                    val = match.group(1) if match.groups() else match.group(0)
                    start_pos = char_offset + match.start(1 if match.groups() else 0)
                    findings.append(RawFinding(
                        entity_type="organization",
                        detector_source="ner",
                        line_number=line_idx,
                        start_char=start_pos,
                        end_char=start_pos + len(val),
                        raw_value=val,
                        masked_value=mask_sensitive_value(val, "organization"),
                        rule_id="ner_org_rule",
                        meta_data={"file_path": file_path, "context": "rule_ner"}
                    ))

            char_offset += line_len + 1

        return findings
