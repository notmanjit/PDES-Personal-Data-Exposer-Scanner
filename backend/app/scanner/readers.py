import os
from pathlib import Path
from typing import Tuple, List


class FileReadError(Exception):
    pass


class BinaryFileError(Exception):
    pass


class FileTooLargeError(Exception):
    pass


def is_binary_content(sample_bytes: bytes) -> bool:
    """Check if byte sample contains null bytes or predominantly non-text characters (FR-1.7)."""
    if not sample_bytes:
        return False
    if b"\x00" in sample_bytes:
        return True
    # Count non-printable characters
    text_chars = bytearray({7, 8, 9, 10, 12, 13, 27} | set(range(0x20, 0x100)) - {0x7f})
    non_text = sample_bytes.translate(None, text_chars)
    return len(non_text) / len(sample_bytes) > 0.30


def read_text_file(path: Path, max_bytes: int = 26214400) -> str:
    """Read a standard text / code / config file (.txt, .py, .js, .json, .env, .csv)."""
    size = path.stat().st_size
    if size > max_bytes:
        raise FileTooLargeError(f"File size {size} bytes exceeds configured maximum limit of {max_bytes} bytes")

    with open(path, "rb") as f:
        sample = f.read(2048)
        if is_binary_content(sample):
            raise BinaryFileError(f"Skipped unparsable binary file: {path.name}")
        f.seek(0)
        raw_data = f.read()

    # Try utf-8, fallback to latin-1
    try:
        return raw_data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return raw_data.decode("latin-1")
        except Exception as e:
            raise FileReadError(f"Failed decoding file {path.name}: {e}")


def read_docx_file(path: Path) -> str:
    """Read text paragraphs from .docx document (FR-1.5)."""
    try:
        import docx
        doc = docx.Document(path)
        lines = []
        for p in doc.paragraphs:
            if p.text:
                lines.append(p.text)
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    lines.append(row_text)
        return "\n".join(lines)
    except Exception as e:
        raise FileReadError(f"Error reading docx {path.name}: {e}")


def read_pdf_file(path: Path) -> str:
    """Read text pages from .pdf document (FR-1.5)."""
    try:
        import pypdf
        reader = pypdf.PdfReader(path)
        lines = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                lines.append(f"--- Page {i+1} ---")
                lines.extend(text.splitlines())
        return "\n".join(lines)
    except Exception as e:
        raise FileReadError(f"Error reading PDF {path.name}: {e}")


def read_xlsx_file(path: Path) -> str:
    """Read worksheets and rows from .xlsx spreadsheet (FR-1.5)."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
        lines = []
        for sheetname in wb.sheetnames:
            sheet = wb[sheetname]
            lines.append(f"--- Sheet: {sheetname} ---")
            for row in sheet.iter_rows(values_only=True):
                non_empty = [str(val).strip() for val in row if val is not None and str(val).strip()]
                if non_empty:
                    lines.append(", ".join(non_empty))
        return "\n".join(lines)
    except Exception as e:
        raise FileReadError(f"Error reading XLSX {path.name}: {e}")


def read_file_content(path: Path, max_bytes: int = 26214400) -> str:
    """Dispatcher to read file content by extension (FR-1.5)."""
    ext = path.suffix.lower()
    if ext == ".docx":
        return read_docx_file(path)
    elif ext == ".pdf":
        return read_pdf_file(path)
    elif ext == ".xlsx":
        return read_xlsx_file(path)
    else:
        return read_text_file(path, max_bytes=max_bytes)
