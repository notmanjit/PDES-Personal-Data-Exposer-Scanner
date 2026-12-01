import pytest
from pathlib import Path
from backend.app.scanner.discovery import FileDiscoverer, sanitize_path
from backend.app.scanner.readers import read_file_content, is_binary_content


def test_sanitize_path():
    # Safe path
    p = sanitize_path("backend/app")
    assert p.is_dir() or p.name == "app"


def test_binary_detection():
    # Text with null bytes is recognized as binary
    sample_bin = b"PK\x03\x04\x00\x00\x00\x00somebinarydata"
    assert is_binary_content(sample_bin) is True

    sample_text = b"Hello, this is a plain text file without null bytes."
    assert is_binary_content(sample_text) is False


def test_file_discovery(tmp_path):
    # Create test tree with ignored node_modules
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("print('test')")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "bad.js").write_text("secrets")

    discoverer = FileDiscoverer()
    files = discoverer.discover_files(tmp_path)
    file_names = [f.name for f in files]

    assert "app.py" in file_names
    assert "bad.js" not in file_names  # Excluded directory (FR-1.4)


def test_exclude_specific_file_and_glob(tmp_path):
    (tmp_path / "main.py").write_text("print('main')")
    (tmp_path / "data.js").write_text("const secret = '123';")
    (tmp_path / "test.spec.js").write_text("test()")

    discoverer = FileDiscoverer()
    # Exclude specific file data.js and glob *.spec.js
    files = discoverer.discover_files(tmp_path, custom_excludes=["data.js", "*.spec.js"])
    file_names = [f.name for f in files]

    assert "main.py" in file_names
    assert "data.js" not in file_names
    assert "test.spec.js" not in file_names
