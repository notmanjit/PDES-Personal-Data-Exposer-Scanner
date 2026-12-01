import os
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models.models import Scan, Finding
from backend.app.schemas.schemas import ScanCreateRequest, ScanStatusResponse, ScanComparisonResponse, FindingResponse
from backend.app.services.scan_manager import get_scan_manager, ScanManager

router = APIRouter(prefix="/scans", tags=["Scans"])


@router.post("", response_model=ScanStatusResponse)
def create_scan(req: ScanCreateRequest, db: Session = Depends(get_db)):
    """Create a new scan for a local folder or Git repository URL (FR-1.2, FR-1.3)."""
    scan = Scan(
        target_type=req.target_type,
        target_reference=req.target_reference,
        status="queued",
        options={
            "custom_includes": req.custom_includes,
            "custom_excludes": req.custom_excludes,
            "scan_commit_history": req.scan_commit_history
        }
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    # Launch asynchronous scan execution (NFR-1.2)
    manager = get_scan_manager()
    manager.start_scan_async(scan.id)

    return scan


@router.post("/upload", response_model=ScanStatusResponse)
async def upload_file_and_scan(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload an individual file and initiate immediate scan (FR-1.1)."""
    upload_dir = Path(tempfile.gettempdir()) / "pdes_uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    dest_file = upload_dir / f"{tempfile.mktemp(prefix='', dir='')}_{file.filename}"
    with open(dest_file, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    scan = Scan(
        target_type="upload",
        target_reference=str(dest_file),
        status="queued",
        options={"original_filename": file.filename}
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    manager = get_scan_manager()
    manager.start_scan_async(scan.id)

    return scan


@router.get("", response_model=List[ScanStatusResponse])
def list_scans(limit: int = 50, db: Session = Depends(get_db)):
    """List historical scans ordered by creation date (FR-6.5)."""
    return db.query(Scan).order_by(Scan.created_at.desc()).limit(limit).all()


@router.get("/{scan_id}", response_model=ScanStatusResponse)
def get_scan_status(scan_id: str, db: Session = Depends(get_db)):
    """Retrieve scan status and live progress (NFR-1.3, FR-7.1)."""
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    return scan


@router.post("/{scan_id}/cancel")
def cancel_scan(scan_id: str):
    """Cancel an in-progress scan (FR-7.1)."""
    manager = get_scan_manager()
    success = manager.cancel_scan(scan_id)
    if not success:
        raise HTTPException(status_code=400, detail="Scan could not be cancelled (may be already finished or not found)")
    return {"status": "cancelled", "scan_id": scan_id}


@router.get("/compare/{base_scan_id}/{target_scan_id}", response_model=ScanComparisonResponse)
def compare_scans(base_scan_id: str, target_scan_id: str, db: Session = Depends(get_db)):
    """Compare findings between two scans of the same target to track new vs resolved issues (FR-6.5)."""
    base_scan = db.query(Scan).filter(Scan.id == base_scan_id).first()
    target_scan = db.query(Scan).filter(Scan.id == target_scan_id).first()

    if not base_scan or not target_scan:
        raise HTTPException(status_code=404, detail="One or both scans not found")

    base_findings = db.query(Finding).filter(Finding.scan_id == base_scan_id).all()
    target_findings = db.query(Finding).filter(Finding.scan_id == target_scan_id).all()

    # Fingerprint by entity_type + masked_value
    def fingerprint(f: Finding):
        return f"{f.entity_type}::{f.masked_value}"

    base_map = {fingerprint(f): f for f in base_findings}
    target_map = {fingerprint(f): f for f in target_findings}

    new_list = [f for fp, f in target_map.items() if fp not in base_map]
    resolved_list = [f for fp, f in base_map.items() if fp not in target_map]
    common_list = [f for fp, f in target_map.items() if fp in base_map]

    return ScanComparisonResponse(
        base_scan_id=base_scan_id,
        target_scan_id=target_scan_id,
        new_findings=new_list,
        resolved_findings=resolved_list,
        common_findings=common_list
    )
