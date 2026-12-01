from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models.models import Scan, Finding
from backend.app.reports.csv_export import generate_csv_report
from backend.app.reports.pdf_export import generate_pdf_report
from backend.app.config_loader import get_config_manager

router = APIRouter(tags=["Exports & Administration"])


@router.get("/scans/{scan_id}/export/csv")
def export_scan_csv(scan_id: str, db: Session = Depends(get_db)):
    """Export scan findings as CSV file (FR-6.4)."""
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    findings = db.query(Finding).filter(Finding.scan_id == scan_id).order_by(Finding.risk_score.desc()).all()
    csv_content = generate_csv_report(findings, target_ref=scan.target_reference)

    filename = f"pdes_scan_{scan_id[:8]}_{scan.status}.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/scans/{scan_id}/export/pdf")
def export_scan_pdf(scan_id: str, db: Session = Depends(get_db)):
    """Export executive audit report as styled PDF with risk metrics and colors (FR-6.4)."""
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    findings = db.query(Finding).filter(Finding.scan_id == scan_id).order_by(Finding.risk_score.desc()).all()
    pdf_bytes = generate_pdf_report(scan, findings)

    filename = f"pdes_report_{scan_id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/admin/config")
def get_current_configuration():
    """Retrieve active detection patterns and risk scoring rules (Phase 12, FR-2.6, FR-5.5)."""
    cfg = get_config_manager()
    return {
        "patterns_count": len(cfg.patterns),
        "patterns": cfg.patterns,
        "risk_rules": cfg.risk_rules,
        "scanner_config": cfg.scanner_config
    }


@router.post("/admin/config/reload")
def reload_configuration():
    """Hot-reload external YAML configurations without server restart (FR-2.6, FR-5.5)."""
    cfg = get_config_manager()
    cfg.reload()
    return {"status": "reloaded", "patterns_loaded": len(cfg.patterns)}
