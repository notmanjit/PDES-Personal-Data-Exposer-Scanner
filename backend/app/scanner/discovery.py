import os
import fnmatch
from pathlib import Path
from typing import List, Set, Optional, Dict, Any
from backend.app.config_loader import get_config_manager, ConfigManager


def sanitize_path(raw_path: str, base_boundary: Optional[Path] = None) -> Path:
    """
    Sanitize input paths to prevent directory traversal attacks (NFR-2.3).
    Ensures path does not escape allowed boundary if specified.
    """
    cleaned = os.path.normpath(raw_path.strip())
    resolved = Path(cleaned).resolve()
    
    # Check for suspicious null bytes
    if "\0" in str(raw_path):
        raise ValueError("Invalid null byte in path")

    if base_boundary is not None:
        boundary_resolved = base_boundary.resolve()
        try:
            resolved.relative_to(boundary_resolved)
        except ValueError:
            raise PermissionError(f"Path traversal detected: {raw_path} is outside {base_boundary}")

    return resolved


class FileDiscoverer:
    """Discovers files recursively while respecting exclude rules and file types (FR-1.4)."""

    def __init__(self, config_manager: Optional[ConfigManager] = None):
        self.config_manager = config_manager or get_config_manager()
        cfg = self.config_manager.scanner_config.get("discovery", {})
        self.supported_exts: Set[str] = set(cfg.get("supported_extensions", []))
        self.exclude_dirs: Set[str] = set(cfg.get("default_exclude_dirs", []))
        self.binary_skip_exts: Set[str] = set(cfg.get("binary_skip_extensions", []))

    def discover_files(
        self,
        target_path: Path,
        custom_includes: Optional[List[str]] = None,
        custom_excludes: Optional[List[str]] = None
    ) -> List[Path]:
        """Recursively scan target folder or file, applying inclusion/exclusion filters."""
        if not target_path.exists():
            raise FileNotFoundError(f"Scan target path does not exist: {target_path}")

        if target_path.is_file():
            return [target_path]

        exclude_dirs = set(self.exclude_dirs)
        exclude_file_patterns = set()

        if custom_excludes:
            for exc in custom_excludes:
                cleaned = exc.strip()
                if cleaned:
                    exclude_dirs.add(cleaned)
                    exclude_file_patterns.add(cleaned.lower())

        include_exts = set(self.supported_exts)
        if custom_includes:
            include_exts = {inc.lower() if inc.startswith(".") else f".{inc.lower()}" for inc in custom_includes}

        discovered: List[Path] = []

        for root, dirs, files in os.walk(target_path):
            # Exclude directories in-place to prevent traversing them
            dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith(".")]

            for filename in files:
                file_p = Path(root) / filename
                ext = file_p.suffix.lower()
                fname_lower = filename.lower()

                # Check if file matches any exclude pattern, filename, or glob (e.g. data.js, *.test.js)
                if any(fname_lower == pat or fnmatch.fnmatch(fname_lower, pat) for pat in exclude_file_patterns):
                    continue

                # Skip known binaries or unwanted extensions
                if ext in self.binary_skip_exts:
                    continue

                # Include if extension matches supported or no filter specified
                if not include_exts or ext in include_exts:
                    discovered.append(file_p)

        return sorted(discovered)
