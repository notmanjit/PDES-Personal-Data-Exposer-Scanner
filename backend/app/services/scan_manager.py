import os
import uuid
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from sqlalchemy.orm import Session
from backend.app.db import SessionLocal
from backend.app.models.models import Scan, FileRecord, Finding
from backend.app.scanner.discovery import FileDiscoverer, sanitize_path
from backend.app.scanner.readers import read_file_content, BinaryFileError, FileTooLargeError, FileReadError
from backend.app.scanner.git_ingest import GitIngestor, is_valid_git_url
from backend.app.detectors.pattern_engine import PatternEngine
from backend.app.detectors.ner_engine import NEREngine
from backend.app.detectors.consolidator import consolidate_findings
from backend.app.risk.risk_engine import RiskEngine
from backend.app.config_loader import get_config_manager


class ScanManager:
    """
    Central orchestration service for managing scan lifecycle (Process 1.0).
    Runs scans asynchronously in background worker threads (NFR-1.2).
    Gracefully handles per-file errors without stopping scans (FR-7.3, NFR-1.4).
    """

    def __init__(self):
        self.config_manager = get_config_manager()
        self.pattern_engine = PatternEngine(self.config_manager)
        self.ner_engine = NEREngine(self.config_manager)
        self.risk_engine = RiskEngine(self.config_manager)
        self.file_discoverer = FileDiscoverer(self.config_manager)
        self.git_ingestor = GitIngestor()
        self._cancel_flags: Dict[str, bool] = {}

    def cancel_scan(self, scan_id: str) -> bool:
        """Signal an in-progress scan to cancel gracefully (FR-7.1)."""
        self._cancel_flags[scan_id] = True
        db = SessionLocal()
        try:
            scan = db.query(Scan).filter(Scan.id == scan_id).first()
            if scan and scan.status in ("queued", "running"):
                scan.status = "cancelled"
                scan.ended_at = datetime.utcnow()
                db.commit()
                return True
            return False
        finally:
            db.close()

    def start_scan_async(self, scan_id: str):
        """Spawn background thread for scan execution."""
        thread = threading.Thread(target=self._run_scan_job, args=(scan_id,), daemon=True)
        thread.start()

    def _run_scan_job(self, scan_id: str):
        db: Session = SessionLocal()
        temp_clone_dir: Optional[Path] = None

        try:
            scan = db.query(Scan).filter(Scan.id == scan_id).first()
            if not scan:
                return

            scan.status = "running"
            scan.started_at = datetime.utcnow()
            db.commit()

            options = scan.options or {}
            target_type = scan.target_type
            target_ref = scan.target_reference

            # 1. Resolve Target Files
            target_files = []
            if target_type == "folder" or target_type == "file":
                base_path = sanitize_path(target_ref)
                target_files = self.file_discoverer.discover_files(
                    base_path,
                    custom_includes=options.get("custom_includes"),
                    custom_excludes=options.get("custom_excludes")
                )
            elif target_type == "repo":
                if not is_valid_git_url(target_ref):
                    raise ValueError(f"Invalid Git URL: {target_ref}")
                temp_clone_dir = self.git_ingestor.clone_repository(target_ref)
                target_files = self.file_discoverer.discover_files(
                    temp_clone_dir,
                    custom_includes=options.get("custom_includes"),
                    custom_excludes=options.get("custom_excludes")
                )
            elif target_type == "upload":
                upload_path = Path(target_ref)
                if upload_path.exists():
                    target_files = [upload_path]
                else:
                    raise FileNotFoundError(f"Uploaded file missing: {target_ref}")

            scan.total_files = len(target_files)
            db.commit()

            max_file_size = self.config_manager.scanner_config.get("limits", {}).get("max_file_size_bytes", 26214400)

            # 2. Iterate Files and Run Detection Pipeline
            for file_path in target_files:
                # Check cancellation flag (FR-7.1)
                if self._cancel_flags.get(scan_id, False):
                    scan.status = "cancelled"
                    scan.ended_at = datetime.utcnow()
                    db.commit()
                    return

                file_rec = FileRecord(
                    scan_id=scan.id,
                    file_path=str(file_path),
                    file_type=file_path.suffix.lower() or "plain",
                    size=file_path.stat().st_size if file_path.exists() else 0
                )
                db.add(file_rec)
                db.flush()

                # Read file content safely (FR-7.3, NFR-1.4)
                try:
                    content = read_file_content(file_path, max_bytes=max_file_size)
                    file_rec.scan_status = "scanned"

                    # Run Pattern Engine (FR-2.1 - FR-2.6)
                    regex_findings = self.pattern_engine.detect(content, file_path=str(file_path))

                    # Run NER Engine (FR-3.1 - FR-3.4)
                    ner_findings = self.ner_engine.detect(content, file_path=str(file_path))

                    # Consolidate & De-duplicate findings (FR-4.1, FR-4.2)
                    raw_findings = consolidate_findings(regex_findings + ner_findings)

                    # Score Findings through Risk Engine (FR-5.1 - FR-5.5)
                    scored_findings = self.risk_engine.score_findings(raw_findings, file_path=str(file_path))

                    # Persist findings to D1
                    for sf in scored_findings:
                        db_finding = Finding(
                            scan_id=scan.id,
                            file_id=file_rec.id,
                            entity_type=sf.entity_type,
                            detector_source=sf.detector_source,
                            line_number=sf.line_number,
                            masked_value=sf.masked_value,
                            raw_value=sf.raw_value,
                            risk_level=sf.risk_level,
                            risk_score=sf.risk_score,
                            justification=sf.justification,
                            meta_data=sf.meta_data
                        )
                        db.add(db_finding)

                    scan.scanned_files += 1

                except BinaryFileError as b_err:
                    file_rec.scan_status = "skipped"
                    file_rec.error_message = str(b_err)
                    scan.skipped_files += 1
                except FileTooLargeError as l_err:
                    file_rec.scan_status = "skipped"
                    file_rec.error_message = str(l_err)
                    scan.skipped_files += 1
                except Exception as file_err:
                    # Non-fatal error handling: Log and continue scanning (FR-7.3, NFR-1.4)
                    file_rec.scan_status = "error"
                    file_rec.error_message = str(file_err)
                    scan.error_files += 1

                db.commit()

            # 3. Optional Git Commit History Scan (FR-1.6)
            if target_type == "repo" and temp_clone_dir and options.get("scan_commit_history", False):
                history_items = self.git_ingestor.scan_commit_history(temp_clone_dir)
                git_file_records: Dict[str, FileRecord] = {}

                for item in history_items:
                    line_text = item.get("line_text", "")
                    if not line_text:
                        continue

                    file_rel_path = item.get("file_path", "")
                    commit_hash = item.get("commit_hash", "")
                    commit_msg = item.get("commit_message", "")
                    author = item.get("author", "")
                    line_no = item.get("line_number", 1)
                    change_type = item.get("change_type", "deleted")

                    # Run Pattern Engine on the modified/deleted line
                    regex_f = self.pattern_engine.detect(line_text, file_path=file_rel_path)
                    if not regex_f:
                        continue

                    scored_f = self.risk_engine.score_findings(regex_f, file_path=file_rel_path)

                    # Ensure finding is mapped to its ACTUAL file, not the last scanned file
                    if file_rel_path not in git_file_records:
                        existing_rec = db.query(FileRecord).filter(
                            FileRecord.scan_id == scan.id,
                            FileRecord.file_path.endswith(file_rel_path)
                        ).first()

                        if existing_rec:
                            git_file_records[file_rel_path] = existing_rec
                        else:
                            new_rec = FileRecord(
                                scan_id=scan.id,
                                file_path=file_rel_path,
                                file_type=Path(file_rel_path).suffix or "plain",
                                size=0,
                                scan_status="git_history"
                            )
                            db.add(new_rec)
                            db.flush()
                            git_file_records[file_rel_path] = new_rec

                    target_file_rec = git_file_records[file_rel_path]

                    for sf in scored_f:
                        h_meta = dict(sf.meta_data)
                        h_meta["commit_hash"] = commit_hash
                        h_meta["commit_message"] = commit_msg
                        h_meta["author"] = author
                        h_meta["change_type"] = change_type
                        h_meta["file_path"] = file_rel_path

                        action_desc = "removed in" if change_type == "deleted" else "added in"
                        justification = f"[Git History: {action_desc} commit {commit_hash} ({commit_msg})] {sf.justification}"

                        h_finding = Finding(
                            scan_id=scan.id,
                            file_id=target_file_rec.id,
                            entity_type=sf.entity_type,
                            detector_source="git_history",
                            line_number=line_no,
                            masked_value=sf.masked_value,
                            raw_value=sf.raw_value,
                            risk_level=sf.risk_level,
                            risk_score=sf.risk_score,
                            justification=justification,
                            meta_data=h_meta
                        )
                        db.add(h_finding)

                db.commit()

            # 4. Generate Final Scan Summary (FR-6.1, FR-7.2)
            all_findings = db.query(Finding).filter(Finding.scan_id == scan.id).all()
            summary = {
                "total_findings": len(all_findings),
                "critical": sum(1 for f in all_findings if f.risk_level == "Critical"),
                "high": sum(1 for f in all_findings if f.risk_level == "High"),
                "medium": sum(1 for f in all_findings if f.risk_level == "Medium"),
                "low": sum(1 for f in all_findings if f.risk_level == "Low")
            }

            scan.summary = summary
            scan.status = "completed"
            scan.ended_at = datetime.utcnow()
            db.commit()

        except Exception as e:
            if scan:
                scan.status = "failed"
                scan.summary = {"error": str(e)}
                scan.ended_at = datetime.utcnow()
                db.commit()
            print(f"[ScanManager] Scan {scan_id} failed: {e}")

        finally:
            # Clean up clone if needed
            if temp_clone_dir:
                self.git_ingestor.cleanup(temp_clone_dir)
            if scan_id in self._cancel_flags:
                del self._cancel_flags[scan_id]
            db.close()


# Global ScanManager instance
_scan_manager = None

def get_scan_manager() -> ScanManager:
    global _scan_manager
    if _scan_manager is None:
        _scan_manager = ScanManager()
    return _scan_manager
