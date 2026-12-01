from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class ScanCreateRequest(BaseModel):
    target_type: str = Field(..., description="'folder' or 'repo'")
    target_reference: str = Field(..., description="Local folder path or remote Git URL")
    custom_includes: Optional[List[str]] = Field(default=None, description="Optional file extensions to include (e.g. ['.py', '.env'])")
    custom_excludes: Optional[List[str]] = Field(default=None, description="Optional folder names to exclude")
    scan_commit_history: bool = Field(default=False, description="Scan git commit history for deleted secrets")


class ScanSummary(BaseModel):
    total_findings: int = 0
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0


class ScanStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    target_type: str
    target_reference: str
    status: str
    total_files: int
    scanned_files: int
    skipped_files: int
    error_files: int
    options: Optional[Dict[str, Any]] = None
    summary: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    created_at: datetime


class FindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scan_id: str
    file_id: str
    file_path: Optional[str] = None
    entity_type: str
    detector_source: str
    line_number: int
    masked_value: str
    risk_level: str
    risk_score: float
    justification: str
    meta_data: Optional[Dict[str, Any]] = None
    created_at: datetime


class FindingRevealResponse(BaseModel):
    id: str
    entity_type: str
    raw_value: str
    masked_value: str


class FileRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scan_id: str
    file_path: str
    file_type: str
    size: int
    scan_status: str
    error_message: Optional[str] = None
    created_at: datetime


class ScanComparisonResponse(BaseModel):
    base_scan_id: str
    target_scan_id: str
    new_findings: List[FindingResponse]
    resolved_findings: List[FindingResponse]
    common_findings: List[FindingResponse]
