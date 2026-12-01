import os
import re
import json
from pathlib import Path
from typing import Dict, Any, List

try:
    import yaml
except ImportError:
    yaml = None


def _simple_yaml_parse(text: str) -> Dict[str, Any]:
    """Lightweight fallback YAML-to-dict parser if PyYAML is not yet installed."""
    try:
        return json.loads(text)
    except Exception:
        pass

    result: Dict[str, Any] = {}
    current_key = None
    current_list: List[Any] = []
    in_list = False

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if line.startswith("- ") and current_key:
            in_list = True
            val = line[2:].strip().strip("\"'")
            current_list.append(val)
            continue
        elif in_list and current_key:
            result[current_key] = current_list
            in_list = False
            current_list = []

        if ":" in line:
            parts = line.split(":", 1)
            key = parts[0].strip()
            val = parts[1].strip()
            if not val:
                current_key = key
                in_list = True
                current_list = []
            else:
                val = val.strip("\"'")
                if val.lower() == "true":
                    result[key] = True
                elif val.lower() == "false":
                    result[key] = False
                elif val.isdigit():
                    result[key] = int(val)
                else:
                    try:
                        result[key] = float(val)
                    except ValueError:
                        result[key] = val
    if in_list and current_key:
        result[current_key] = current_list
    return result


def load_yaml_file(file_path: Path) -> Dict[str, Any]:
    """Load and parse a YAML configuration file safely."""
    if not file_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    if yaml is not None:
        return yaml.safe_load(content) or {}
    return _simple_yaml_parse(content)


class ConfigManager:
    """Central configuration loader for PDES."""

    def __init__(self, base_dir: Path = None):
        if base_dir is None:
            # backend/app/config_loader.py -> backend/
            base_dir = Path(__file__).resolve().parent.parent
        self.base_dir = base_dir
        self.config_dir = base_dir / "config"

        self.patterns_path = self.config_dir / "patterns.yaml"
        self.risk_rules_path = self.config_dir / "risk_rules.yaml"
        self.scanner_path = self.config_dir / "scanner.yaml"

        self._patterns: List[Dict[str, Any]] = []
        self._risk_rules: Dict[str, Any] = {}
        self._scanner_config: Dict[str, Any] = {}
        self.reload()

    def reload(self):
        """Reload all configuration files from disk with validation."""
        self._load_patterns()
        self._load_risk_rules()
        self._load_scanner_config()

    def _load_patterns(self):
        raw = load_yaml_file(self.patterns_path)
        patterns_list = raw.get("patterns", [])
        validated = []
        for p in patterns_list:
            pattern_id = p.get("id")
            regex_str = p.get("regex")
            if not pattern_id or not regex_str:
                continue
            # Validate regex syntax (FR-2.6)
            try:
                re.compile(regex_str)
                validated.append(p)
            except re.error as e:
                print(f"[ConfigManager] Warning: Invalid regex pattern '{pattern_id}': {e}")
        self._patterns = validated

    def _load_risk_rules(self):
        self._risk_rules = load_yaml_file(self.risk_rules_path)

    def _load_scanner_config(self):
        self._scanner_config = load_yaml_file(self.scanner_path)

    @property
    def patterns(self) -> List[Dict[str, Any]]:
        return self._patterns

    @property
    def risk_rules(self) -> Dict[str, Any]:
        return self._risk_rules

    @property
    def scanner_config(self) -> Dict[str, Any]:
        return self._scanner_config


# Global singleton
_config_manager = None

def get_config_manager(base_dir: Path = None) -> ConfigManager:
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager(base_dir=base_dir)
    return _config_manager
