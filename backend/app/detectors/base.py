from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class RawFinding:
    """Standard representation of a sensitive finding before risk scoring."""
    entity_type: str
    detector_source: str  # 'regex', 'ner', 'both'
    line_number: int
    start_char: int
    end_char: int
    raw_value: str
    masked_value: str
    rule_id: Optional[str] = None
    meta_data: Dict[str, Any] = field(default_factory=dict)


def mask_sensitive_value(value: str, entity_type: str) -> str:
    """
    Mask a sensitive string according to its entity type.
    Ensures PII is not exposed by default (FR-4.2, FR-6.3, NFR-2.2).
    """
    if not value:
        return ""
    val_len = len(value)

    if entity_type == "email":
        if "@" in value:
            local, domain = value.split("@", 1)
            if len(local) <= 2:
                masked_local = "*" * len(local)
            else:
                masked_local = local[0] + ("*" * (len(local) - 2)) + local[-1]
            return f"{masked_local}@{domain}"
        return value[0] + ("*" * (val_len - 1))

    if entity_type == "credit_card":
        digits = [c for c in value if c.isdigit()]
        if len(digits) >= 4:
            last4 = "".join(digits[-4:])
            return f"****-****-****-{last4}"
        return "****-****-****-****"

    if entity_type == "government_id":
        digits = [c for c in value if c.isalnum()]
        if len(digits) >= 4:
            return f"{'*' * (len(digits) - 4)}{''.join(digits[-4:])}"
        return "*" * val_len

    if entity_type == "phone":
        digits = [c for c in value if c.isdigit()]
        if len(digits) >= 4:
            return f"***-***-{''.join(digits[-4:])}"
        return "***-***-****"

    if entity_type == "api_key" or entity_type == "high_entropy":
        if val_len <= 8:
            return "*" * val_len
        prefix = value[:4]
        return f"{prefix}{'*' * (val_len - 4)}"

    # Default mask for names, locations, organizations
    if val_len <= 3:
        return "*" * val_len
    return value[0] + ("*" * (val_len - 2)) + value[-1]


class BaseDetector(ABC):
    """Abstract Base Class for all detectors (FR-3.4)."""

    @abstractmethod
    def detect(self, text: str, file_path: str = None) -> List[RawFinding]:
        """Inspect text and return list of raw findings."""
        pass
