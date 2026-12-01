from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models.models import Scan, Finding, FileRecord
from backend.app.schemas.schemas import FindingResponse, FindingRevealResponse, FileRecordResponse

router = APIRouter(tags=["Findings & Files"])


@router.get("/scans/{scan_id}/findings", response_model=List[FindingResponse])
def get_scan_findings(
    scan_id: str,
    risk_level: Optional[str] = Query(None, description="Filter by risk level (Critical, High, Medium, Low)"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type (email, phone, credit_card, etc.)"),
    file_path: Optional[str] = Query(None, description="Filter by file path substring"),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Retrieve filterable findings for a scan (FR-6.2). Masked by default (FR-6.3)."""
    # Sanitize query parameters when called directly as Python function
    risk_level = risk_level if isinstance(risk_level, str) else None
    entity_type = entity_type if isinstance(entity_type, str) else None
    file_path = file_path if isinstance(file_path, str) else None
    actual_limit = limit if isinstance(limit, int) else getattr(limit, "default", 200)
    actual_offset = offset if isinstance(offset, int) else getattr(offset, "default", 0)

    query = db.query(Finding).filter(Finding.scan_id == scan_id)

    if risk_level:
        query = query.filter(Finding.risk_level.ilike(risk_level))
    if entity_type:
        query = query.filter(Finding.entity_type.ilike(entity_type))
    if file_path:
        query = query.join(FileRecord).filter(FileRecord.file_path.ilike(f"%{file_path}%"))

    findings = query.order_by(Finding.risk_score.desc(), Finding.line_number.asc()).offset(actual_offset).limit(actual_limit).all()

    # Populate file_path on responses
    result = []
    for f in findings:
        res = FindingResponse.model_validate(f)
        raw_path = ""
        if f.meta_data and "file_path" in f.meta_data:
            raw_path = f.meta_data["file_path"]
        elif f.file:
            raw_path = f.file.file_path

        # Clean temporary clone path prefix (e.g., C:\...\pdes_clones\repo_name\path -> path)
        norm_path = raw_path.replace("\\", "/")
        if "pdes_clones/" in norm_path:
            parts = norm_path.split("pdes_clones/")[1].split("/", 1)
            raw_path = parts[1] if len(parts) > 1 else parts[0]

        res.file_path = raw_path
        result.append(res)

    return result


@router.get("/scans/{scan_id}/summary")
def get_scan_summary(scan_id: str, db: Session = Depends(get_db)):
    """Summary counts by risk level for a scan (FR-6.1)."""
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return scan.summary or {
        "total_findings": 0,
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0
    }


@router.get("/scans/{scan_id}/files", response_model=List[FileRecordResponse])
def get_scan_files(scan_id: str, db: Session = Depends(get_db)):
    """List all scanned, skipped, or errored files for a scan (FR-1.7, FR-7.3)."""
    return db.query(FileRecord).filter(FileRecord.scan_id == scan_id).all()


@router.post("/findings/{finding_id}/reveal", response_model=FindingRevealResponse)
def reveal_finding_value(finding_id: str, db: Session = Depends(get_db)):
    """
    Explicitly reveal the unmasked sensitive value for an authorized user (FR-6.3, NFR-2.2).
    Requires explicit action; values are never unmasked in bulk finding lists.
    """
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    if not finding.raw_value:
        raise HTTPException(status_code=400, detail="Raw value is not available or was not stored")

    return FindingRevealResponse(
        id=finding.id,
        entity_type=finding.entity_type,
        raw_value=finding.raw_value,
        masked_value=finding.masked_value
    )
