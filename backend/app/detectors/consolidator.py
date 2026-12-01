from typing import List
from backend.app.detectors.base import RawFinding


def _spans_overlap(f1: RawFinding, f2: RawFinding) -> bool:
    """Check if two findings in the same file/line overlap in character positions."""
    if f1.line_number != f2.line_number:
        return False
    # Check 1D interval overlap: max(start1, start2) < min(end1, end2)
    return max(f1.start_char, f2.start_char) < min(f1.end_char, f2.end_char)


def consolidate_findings(findings: List[RawFinding]) -> List[RawFinding]:
    """
    Consolidates regex and NER findings:
    1. Merges overlapping spans (e.g. regex + NER), upgrading detector_source to 'both' (FR-4.1).
    2. De-duplicates identical matches.
    3. Retains highest-specificity entity_type when overlapping.
    """
    if not findings:
        return []

    # Sort primarily by line number and start character
    sorted_findings = sorted(findings, key=lambda f: (f.line_number, f.start_char, -(f.end_char - f.start_char)))

    consolidated: List[RawFinding] = []

    for current in sorted_findings:
        merged = False
        for i, existing in enumerate(consolidated):
            if _spans_overlap(existing, current):
                # An overlap occurs! Merge them (FR-4.1)
                detector_source = "both" if existing.detector_source != current.detector_source else existing.detector_source
                
                # Favor structured pattern types (e.g. credit_card, email, api_key) over generic NER types
                structured_types = {"credit_card", "government_id", "api_key", "email", "phone", "high_entropy"}
                chosen_entity = existing.entity_type
                if current.entity_type in structured_types and existing.entity_type not in structured_types:
                    chosen_entity = current.entity_type
                
                # Merge metadata
                merged_meta = dict(existing.meta_data)
                merged_meta.update(current.meta_data)
                merged_meta["merged_sources"] = list(set([existing.detector_source, current.detector_source]))

                # Keep wider span
                new_start = min(existing.start_char, current.start_char)
                new_end = max(existing.end_char, current.end_char)
                longer_raw = existing.raw_value if len(existing.raw_value) >= len(current.raw_value) else current.raw_value
                chosen_masked = existing.masked_value if chosen_entity == existing.entity_type else current.masked_value

                consolidated[i] = RawFinding(
                    entity_type=chosen_entity,
                    detector_source=detector_source,
                    line_number=existing.line_number,
                    start_char=new_start,
                    end_char=new_end,
                    raw_value=longer_raw,
                    masked_value=chosen_masked,
                    rule_id=f"{existing.rule_id}+{current.rule_id}" if existing.rule_id != current.rule_id else existing.rule_id,
                    meta_data=merged_meta
                )
                merged = True
                break

        if not merged:
            # Check for exact duplicate in same line
            duplicate = any(
                c.line_number == current.line_number
                and c.entity_type == current.entity_type
                and c.raw_value == current.raw_value
                for c in consolidated
            )
            if not duplicate:
                consolidated.append(current)

    return consolidated
