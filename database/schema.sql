-- Personal Data Exposure Scanner (PDES)
-- Database Schema for PostgreSQL 14+

CREATE TABLE IF NOT EXISTS scans (
    id VARCHAR(36) PRIMARY KEY,
    target_type VARCHAR(50) NOT NULL, -- file, folder, repo
    target_reference TEXT NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'queued', -- queued, running, completed, failed, cancelled
    total_files INTEGER NOT NULL DEFAULT 0,
    scanned_files INTEGER NOT NULL DEFAULT 0,
    skipped_files INTEGER NOT NULL DEFAULT 0,
    error_files INTEGER NOT NULL DEFAULT 0,
    options JSONB DEFAULT '{}'::jsonb,
    summary JSONB DEFAULT '{}'::jsonb,
    started_at TIMESTAMP NULL,
    ended_at TIMESTAMP NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS files (
    id VARCHAR(36) PRIMARY KEY,
    scan_id VARCHAR(36) NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    size BIGINT NOT NULL DEFAULT 0,
    scan_status VARCHAR(50) NOT NULL DEFAULT 'scanned', -- scanned, skipped, error
    error_message TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS findings (
    id VARCHAR(36) PRIMARY KEY,
    scan_id VARCHAR(36) NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    file_id VARCHAR(36) NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    entity_type VARCHAR(100) NOT NULL,
    detector_source VARCHAR(50) NOT NULL, -- regex, ner, both
    line_number INTEGER NOT NULL DEFAULT 1,
    masked_value TEXT NOT NULL,
    raw_value TEXT NULL,
    risk_level VARCHAR(20) NOT NULL, -- Critical, High, Medium, Low
    risk_score DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    justification TEXT NOT NULL,
    meta_data JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS risk_rules (
    id VARCHAR(36) PRIMARY KEY,
    entity_type VARCHAR(100) UNIQUE NOT NULL,
    base_weight DOUBLE PRECISION NOT NULL,
    context_modifiers JSONB DEFAULT '{}'::jsonb,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for fast querying & dashboard filtering (FR-6.2, NFR-1.3)
CREATE INDEX IF NOT EXISTS idx_scans_status ON scans(status);
CREATE INDEX IF NOT EXISTS idx_scans_created_at ON scans(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_files_scan_id ON files(scan_id);
CREATE INDEX IF NOT EXISTS idx_findings_scan_id ON findings(scan_id);
CREATE INDEX IF NOT EXISTS idx_findings_file_id ON findings(file_id);
CREATE INDEX IF NOT EXISTS idx_findings_risk_level ON findings(risk_level);
CREATE INDEX IF NOT EXISTS idx_findings_entity_type ON findings(entity_type);
