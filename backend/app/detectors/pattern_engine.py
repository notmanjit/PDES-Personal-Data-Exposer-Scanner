import re
from typing import List, Dict, Any, Optional
from backend.app.config_loader import get_config_manager, ConfigManager
from backend.app.detectors.base import BaseDetector, RawFinding, mask_sensitive_value
from backend.app.detectors.validators import run_validator, is_high_entropy_secret


class PatternEngine(BaseDetector):
    """
    Pattern-based detector for structured sensitive data (emails, phones,
    credit cards, government IDs, API keys, credentials, high-entropy secrets).
    Rules are loaded externally from patterns.yaml (FR-2.1-2.6, NFR-3.2).
    """

    def __init__(self, config_manager: Optional[ConfigManager] = None):
        self.config_manager = config_manager or get_config_manager()
        self._compiled_patterns = []
        self._compile_patterns()

    def _compile_patterns(self):
        self._compiled_patterns = []
        for p in self.config_manager.patterns:
            try:
                rx = re.compile(p["regex"])
                self._compiled_patterns.append({
                    "id": p["id"],
                    "entity_type": p["entity_type"],
                    "name": p.get("name", p["id"]),
                    "compiled": rx,
                    "validator": p.get("validator"),
                    "capture_group": p.get("capture_group", 0),
                    "description": p.get("description", "")
                })
            except re.error as e:
                print(f"[PatternEngine] Error compiling pattern {p.get('id')}: {e}")

    def detect(self, text: str, file_path: str = None) -> List[RawFinding]:
        """Scans input text line-by-line and extracts all pattern-based findings."""
        findings: List[RawFinding] = []
        if not text:
            return findings

        lines = text.splitlines()
        char_offset = 0

        for line_idx, line in enumerate(lines, start=1):
            line_len = len(line)

            # Check configured patterns
            for pat in self._compiled_patterns:
                for match in pat["compiled"].finditer(line):
                    # Extract target group
                    grp = pat["capture_group"]
                    matched_value = match.group(grp) if grp <= len(match.groups()) else match.group(0)

                    # Run validator if specified (Luhn, Verhoeff, SSN, PAN, Phone)
                    if pat["validator"]:
                        if not run_validator(pat["validator"], matched_value):
                            continue

                    start_char = char_offset + match.start(grp)
                    end_char = char_offset + match.end(grp)
                    masked = mask_sensitive_value(matched_value, pat["entity_type"])

                    findings.append(RawFinding(
                        entity_type=pat["entity_type"],
                        detector_source="regex",
                        line_number=line_idx,
                        start_char=start_char,
                        end_char=end_char,
                        raw_value=matched_value,
                        masked_value=masked,
                        rule_id=pat["id"],
                        meta_data={
                            "rule_name": pat["name"],
                            "description": pat["description"],
                            "file_path": file_path
                        }
                    ))

            # Additional check for high-entropy tokens / secrets (FR-2.5)
            # Skip lines containing CDN integrity attributes or standard hash indicators
            line_lower = line.lower()
            is_sri_line = "integrity=" in line_lower or "integrity:" in line_lower or "crossorigin" in line_lower
            if not is_sri_line:
                # Find candidate tokens with no whitespace
                tokens = re.findall(r'[A-Za-z0-9_\-+=/]{20,}', line)
                for tok in tokens:
                    # Avoid re-detecting tokens already covered by specific regex (like AWS, GitHub)
                    already_matched = any(
                        f.line_number == line_idx and (tok in f.raw_value or f.raw_value in tok)
                        for f in findings
                    )
                    if not already_matched and is_high_entropy_secret(tok):
                        tok_start = line.find(tok)
                        findings.append(RawFinding(
                            entity_type="high_entropy",
                            detector_source="regex",
                            line_number=line_idx,
                            start_char=char_offset + tok_start,
                            end_char=char_offset + tok_start + len(tok),
                            raw_value=tok,
                            masked_value=mask_sensitive_value(tok, "high_entropy"),
                            rule_id="high_entropy_secret",
                            meta_data={
                                "rule_name": "High Entropy Credential",
                                "description": "High-entropy unclassified secret/token candidate",
                                "file_path": file_path
                            }
                        ))

            # Include newline character in running offset
            char_offset += line_len + 1

        return findings
