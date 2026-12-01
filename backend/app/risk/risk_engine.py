from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from backend.app.config_loader import get_config_manager, ConfigManager
from backend.app.detectors.base import RawFinding


@dataclass
class ScoredFinding:
    """Final scored finding with severity classification and explainable justification."""
    entity_type: str
    detector_source: str
    line_number: int
    masked_value: str
    raw_value: str
    risk_level: str  # 'Critical', 'High', 'Medium', 'Low'
    risk_score: float
    justification: str
    meta_data: Dict[str, Any] = field(default_factory=dict)


class RiskEngine:
    """
    Rules-based Risk Scoring Engine (FR-5.1, FR-5.2, FR-5.3, FR-5.4, FR-5.5).
    Converts raw findings into weighted, explainable severity levels:
    - Entity Base Weight
    - File Context Modifiers (.env, credentials vs test/markdown)
    - Proximity Scoring (co-located related PII within line window)
    """

    def __init__(self, config_manager: Optional[ConfigManager] = None):
        self.config_manager = config_manager or get_config_manager()

    def score_findings(self, raw_findings: List[RawFinding], file_path: str = "") -> List[ScoredFinding]:
        """Compute risk score, risk level, and plain-language justification for findings."""
        if not raw_findings:
            return []

        rules = self.config_manager.risk_rules
        base_weights = rules.get("entity_base_weights", {})
        thresholds = rules.get("thresholds", {"critical": 8.5, "high": 6.0, "medium": 3.5, "low": 0.0})
        file_modifiers = rules.get("file_context_modifiers", {})
        proximity_cfg = rules.get("proximity", {})

        # Compute file context modifier
        file_bonus, file_reason = self._compute_file_context(file_path, file_modifiers)

        # Compute proximity clusters across all findings in the file (FR-5.4)
        proximity_flags = self._compute_proximity_bonuses(raw_findings, proximity_cfg)

        scored: List[ScoredFinding] = []

        for i, f in enumerate(raw_findings):
            # 1. Base Weight (FR-5.2)
            base_score = float(base_weights.get(f.entity_type, 3.0))
            score = base_score
            reasons = [f"Base severity for {f.entity_type.replace('_', ' ')}: {base_score:.1f}"]

            # 2. File Context (FR-5.3)
            if file_bonus != 0.0:
                score += file_bonus
                reasons.append(file_reason)

            # 3. Proximity Bonus (FR-5.4)
            prox_info = proximity_flags.get(i)
            if prox_info:
                prox_bonus = proximity_cfg.get("bonus", 2.5)
                score += prox_bonus
                reasons.append(f"Proximity risk (+{prox_bonus:.1f}): Co-located near related PII ({', '.join(prox_info)}) within {proximity_cfg.get('window_lines', 5)} lines")

            # 4. Detector Source bonus
            if f.detector_source == "both":
                score += 0.5
                reasons.append("High confidence: Corroborated by both pattern regex and NER engines")

            # Clamp score between 0.0 and 10.0
            final_score = max(0.0, min(10.0, score))

            # 5. Map to Risk Level (FR-5.1)
            if final_score >= thresholds.get("critical", 8.5):
                level = "Critical"
            elif final_score >= thresholds.get("high", 6.0):
                level = "High"
            elif final_score >= thresholds.get("medium", 3.5):
                level = "Medium"
            else:
                level = "Low"

            justification = ". ".join(reasons) + "."

            # Merge metadata
            meta = dict(f.meta_data)
            meta["file_path"] = file_path
            meta["line_number"] = f.line_number
            meta["raw_score"] = round(final_score, 2)

            scored.append(ScoredFinding(
                entity_type=f.entity_type,
                detector_source=f.detector_source,
                line_number=f.line_number,
                masked_value=f.masked_value,
                raw_value=f.raw_value,
                risk_level=level,
                risk_score=round(final_score, 2),
                justification=justification,
                meta_data=meta
            ))

        return scored

    def _compute_file_context(self, file_path: str, file_modifiers: Dict[str, Any]) -> (float, str):
        if not file_path:
            return 0.0, ""
        path_lower = file_path.lower()

        # Check high risk file patterns (.env, secret, etc.)
        for pat in file_modifiers.get("high_risk_patterns", []):
            if pat.lower() in path_lower:
                bonus = float(file_modifiers.get("high_risk_bonus", 2.0))
                return bonus, f"High-risk file context (+{bonus:.1f}): Detected inside sensitive file ({pat})"

        # Check medium risk file patterns
        for pat in file_modifiers.get("medium_risk_patterns", []):
            if pat.lower() in path_lower:
                bonus = float(file_modifiers.get("medium_risk_bonus", 1.0))
                return bonus, f"Elevated file context (+{bonus:.1f}): Detected inside configuration/data file ({pat})"

        # Check low risk file patterns (test, doc, md)
        for pat in file_modifiers.get("low_risk_patterns", []):
            if pat.lower() in path_lower:
                red = float(file_modifiers.get("low_risk_reduction", 1.5))
                return -red, f"Low-risk file context (-{red:.1f}): Located in documentation, test, or sample file ({pat})"

        return 0.0, ""

    def _compute_proximity_bonuses(self, findings: List[RawFinding], prox_cfg: Dict[str, Any]) -> Dict[int, List[str]]:
        """Identify findings that are within window_lines of complementary PII types (FR-5.4)."""
        if not prox_cfg.get("enabled", True):
            return {}

        window = int(prox_cfg.get("window_lines", 5))
        result: Dict[int, List[str]] = {}

        for i, f1 in enumerate(findings):
            nearby_entities = set()
            for j, f2 in enumerate(findings):
                if i != j and abs(f1.line_number - f2.line_number) <= window:
                    if f1.entity_type != f2.entity_type:
                        nearby_entities.add(f2.entity_type)
            if nearby_entities:
                result[i] = sorted(list(nearby_entities))

        return result
