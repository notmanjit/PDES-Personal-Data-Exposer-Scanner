import csv
import io
from typing import List
from backend.app.models.models import Finding


def generate_csv_report(findings: List[Finding], target_ref: str = "") -> str:
    """Generate RFC 4180 compliant CSV string of scan findings (FR-6.4)."""
    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

    # Header
    writer.writerow([
        "Finding ID",
        "Scan ID",
        "Target Reference",
        "File Path",
        "Line Number",
        "Entity Type",
        "Detector Source",
        "Risk Level",
        "Risk Score",
        "Masked Sensitive Value",
        "Justification"
    ])

    for f in findings:
        file_path = f.file.file_path if f.file else (f.meta_data.get("file_path", "") if f.meta_data else "")
        writer.writerow([
            f.id,
            f.scan_id,
            target_ref,
            file_path,
            f.line_number,
            f.entity_type,
            f.detector_source,
            f.risk_level,
            f.risk_score,
            f.masked_value,
            f.justification
        ])

    return output.getvalue()
