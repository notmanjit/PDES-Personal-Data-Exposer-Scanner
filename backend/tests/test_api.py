import pytest
from pathlib import Path
from backend.app.main import health_check
from backend.app.db import init_db, SessionLocal
from backend.app.services.scan_manager import get_scan_manager
from backend.app.models.models import Scan, Finding, FileRecord
from backend.app.api.scans import create_scan, get_scan_status
from backend.app.api.findings import get_scan_findings, reveal_finding_value
from backend.app.api.exports import export_scan_csv, export_scan_pdf
from backend.app.schemas.schemas import ScanCreateRequest


@pytest.fixture(autouse=True)
def setup_database():
    init_db()


def test_health_check():
    response = health_check()
    assert response["status"] == "ok"
    assert response["service"] == "pdes-backend"


def test_scan_lifecycle_and_endpoints(tmp_path):
    # 1. Create a sample sensitive file
    test_file = tmp_path / "creds.env"
    test_file.write_text("API_KEY=AKIAIOSFODNN7EXAMPLE\nADMIN_EMAIL=root@company.com\n")

    db = SessionLocal()
    try:
        # 2. Trigger scan creation via API router
        req = ScanCreateRequest(target_type="folder", target_reference=str(tmp_path))
        scan_rec = create_scan(req, db=db)
        scan_id = scan_rec.id
        assert scan_id is not None

        # 3. Process scan synchronously with ScanManager
        manager = get_scan_manager()
        manager._run_scan_job(scan_id)

        db.expire_all()
        # 4. Check status endpoint (FR-7.1, NFR-1.3)
        status_res = get_scan_status(scan_id, db=db)
        assert status_res.status == "completed"
        assert status_res.scanned_files >= 1

        # 5. Check findings endpoint (FR-6.2)
        findings = get_scan_findings(scan_id, db=db)
        assert len(findings) >= 2
        for f in findings:
            # Masked by default (FR-6.3, NFR-2.2)
            assert "*" in f.masked_value

        # 6. Check reveal endpoint (FR-6.3)
        first_id = findings[0].id
        reveal_data = reveal_finding_value(first_id, db=db)
        assert reveal_data.raw_value is not None
        assert len(reveal_data.raw_value) > 0

        # 7. Check CSV export (FR-6.4)
        csv_response = export_scan_csv(scan_id, db=db)
        assert csv_response.media_type == "text/csv"
        assert b"Finding ID" in csv_response.body

        # 8. Check PDF export (FR-6.4)
        pdf_response = export_scan_pdf(scan_id, db=db)
        assert pdf_response.media_type == "application/pdf"
        assert pdf_response.body.startswith(b"%PDF")
    finally:
        db.close()
