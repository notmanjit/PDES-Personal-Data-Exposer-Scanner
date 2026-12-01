# Personal Data Exposure Scanner (PDES) — Architecture & Design

## 1. High-Level Architecture Overview
PDES follows a modular, pipeline-based architecture designed for high throughput, local offline execution, and explainable risk classification:

```mermaid
flowchart TD
    User["User / Web Browser"] --> UI["React Dashboard (Port 3000)"]
    UI -->|REST API JSON| API["FastAPI Backend (Port 8000)"]
    
    subgraph Core Pipeline
        API --> ScanMgr["1.0 Scan Manager"]
        ScanMgr --> Reader["2.0 Target Ingestion & Readers"]
        Reader --> FileDisc["File Discovery (.txt, .py, .env, .csv, .docx, .pdf, .xlsx)"]
        Reader --> GitIngest["Git Cloner & History Inspector"]
        
        FileDisc --> Detect["3.0 Detection Engine"]
        GitIngest --> Detect
        
        Detect --> PatternEng["Regex Pattern Engine (Luhn, Verhoeff, SSN, PAN, Keys)"]
        Detect --> NEREng["NER Engine (spaCy / Contextual Rule Fallback)"]
        
        PatternEng --> Consolidator["Finding Consolidator & De-duplicator"]
        NEREng --> Consolidator
        
        Consolidator --> RiskEng["4.0 Rules-Based Risk Engine"]
        RiskEng --> Scorer["Base Weights + File Context (.env) + Proximity (+2.5)"]
    end
    
    subgraph Data Stores
        ScanMgr <--> D1["PostgreSQL / SQLite Database"]
        RiskEng --> D1
        ConfigLoader["External Config Loader"] <--> D2["YAML Configs (patterns.yaml, risk_rules.yaml)"]
        D2 -.-> PatternEng
        D2 -.-> RiskEng
    end

    subgraph Reporting
        D1 --> ReportSvc["5.0 Results & Export Service"]
        ReportSvc --> CSV["CSV Generator"]
        ReportSvc --> PDF["ReportLab PDF Generator"]
    end
```

## 2. Functional Requirements Implementation Matrix

| Requirement ID | Description | Component Implementation | Verification |
| --- | --- | --- | --- |
| **FR-1.1** | File upload scan | `api/scans.py:upload_file_and_scan` | `test_api.py` |
| **FR-1.2** | Folder recursive scan | `scanner/discovery.py:FileDiscoverer` | `test_scanner.py` |
| **FR-1.3** | Git repository clone | `scanner/git_ingest.py:GitIngestor` | Unit & Integration |
| **FR-1.4** | Traversal with exclude filters | `scanner/discovery.py` (`node_modules`, `.git`, `venv`) | `test_scanner.py` |
| **FR-1.5** | Multi-format parsers | `scanner/readers.py` (.docx, .pdf, .xlsx, text) | `test_scanner.py` |
| **FR-1.6** | Git commit history scan | `scanner/git_ingest.py:scan_commit_history` | Automated & Manual |
| **FR-1.7** | Skip unparsable binary files | `scanner/readers.py:is_binary_content` | `test_scanner.py` |
| **FR-1.8** | Configurable max file size | `config/scanner.yaml` (25MB limit) | `test_scanner.py` |
| **FR-2.1** | Email regex detection | `config/patterns.yaml` | `test_pattern_engine.py` |
| **FR-2.2** | International phone detection | `detectors/validators.py:phone_validator` | `test_validators.py` |
| **FR-2.3** | Government IDs (SSN, Aadhaar Verhoeff, PAN) | `detectors/validators.py` | `test_validators.py` |
| **FR-2.4** | Credit Card Luhn algorithm | `detectors/validators.py:luhn_checksum` | `test_validators.py` |
| **FR-2.5** | API keys & Shannon entropy | `detectors/pattern_engine.py` + `calculate_shannon_entropy` | `test_validators.py` |
| **FR-2.6** | External custom patterns | `backend/config/patterns.yaml` & `api/exports.py:reload_configuration` | `test_pattern_engine.py` |
| **FR-3.1** | Person names NER | `detectors/ner_engine.py` | `test_ner_engine.py` |
| **FR-3.2** | Addresses / Locations NER | `detectors/ner_engine.py` | `test_ner_engine.py` |
| **FR-3.3** | Organizations detection | `detectors/ner_engine.py` | `test_ner_engine.py` |
| **FR-3.4** | Swappable NER engine | `detectors/base.py:BaseDetector` | Architectural |
| **FR-4.1** | Merge overlapping findings | `detectors/consolidator.py:consolidate_findings` | `test_consolidator.py` |
| **FR-4.2** | Record location, source, masked value | `detectors/base.py:RawFinding` | `test_consolidator.py` |
| **FR-5.1** | Low/Medium/High/Critical risk levels | `risk/risk_engine.py:RiskEngine` | `test_risk_engine.py` |
| **FR-5.2** | Weighted by entity type | `config/risk_rules.yaml` | `test_risk_engine.py` |
| **FR-5.3** | Weighted by file context (.env) | `risk/risk_engine.py:_compute_file_context` | `test_risk_engine.py` |
| **FR-5.4** | Proximity risk scoring (+2.5) | `risk/risk_engine.py:_compute_proximity_bonuses` | `test_risk_engine.py` |
| **FR-5.5** | Editable risk rules | `config/risk_rules.yaml` | `test_risk_engine.py` |
| **FR-6.1** | Summary metrics by risk level | `api/findings.py:get_scan_summary` | `test_api.py` |
| **FR-6.2** | Filter findings by level, type, path | `api/findings.py:get_scan_findings` | `test_api.py` |
| **FR-6.3** | Masked by default + reveal action | `api/findings.py:reveal_finding_value` | `test_api.py` |
| **FR-6.4** | Export as CSV & PDF | `reports/csv_export.py` & `reports/pdf_export.py` | `test_api.py` |
| **FR-6.5** | Historical scan retention & diff | `api/scans.py:compare_scans` | `test_api.py` |
| **FR-7.1** | Start, monitor, and cancel scan | `services/scan_manager.py:cancel_scan` | `test_api.py` |
| **FR-7.2** | Completion notification & summary | `services/scan_manager.py` | `test_api.py` |
| **FR-7.3** | Non-terminating per-file error handling | `services/scan_manager.py` (continues on error) | `test_api.py` |
