import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, BigInteger, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Scan(Base):
    __tablename__ = "scans"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    target_type = Column(String(50), nullable=False)  # file, folder, repo
    target_reference = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="queued")  # queued, running, completed, failed, cancelled
    total_files = Column(Integer, nullable=False, default=0)
    scanned_files = Column(Integer, nullable=False, default=0)
    skipped_files = Column(Integer, nullable=False, default=0)
    error_files = Column(Integer, nullable=False, default=0)
    options = Column(JSON, default=dict)
    summary = Column(JSON, default=dict)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    files = relationship("FileRecord", back_populates="scan", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="scan", cascade="all, delete-orphan")


class FileRecord(Base):
    __tablename__ = "files"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id = Column(String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True)
    file_path = Column(Text, nullable=False)
    file_type = Column(String(50), nullable=False)
    size = Column(BigInteger, nullable=False, default=0)
    scan_status = Column(String(50), nullable=False, default="scanned")  # scanned, skipped, error
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    scan = relationship("Scan", back_populates="files")
    findings = relationship("Finding", back_populates="file", cascade="all, delete-orphan")


class Finding(Base):
    __tablename__ = "findings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id = Column(String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True)
    file_id = Column(String(36), ForeignKey("files.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(100), nullable=False, index=True)
    detector_source = Column(String(50), nullable=False)  # regex, ner, both
    line_number = Column(Integer, nullable=False, default=1)
    masked_value = Column(Text, nullable=False)
    raw_value = Column(Text, nullable=True)  # stored securely, exposed only via explicit reveal (FR-6.3)
    risk_level = Column(String(20), nullable=False, index=True)  # Critical, High, Medium, Low
    risk_score = Column(Float, nullable=False, default=0.0)
    justification = Column(Text, nullable=False)
    meta_data = Column(JSON, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    scan = relationship("Scan", back_populates="findings")
    file = relationship("FileRecord", back_populates="findings")


class RiskRuleModel(Base):
    __tablename__ = "risk_rules"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_type = Column(String(100), unique=True, nullable=False)
    base_weight = Column(Float, nullable=False)
    context_modifiers = Column(JSON, default=dict)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
