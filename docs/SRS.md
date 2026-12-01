# Software Requirements Specification (SRS)
## Personal Data Exposure Scanner (PDES)

### 1. Introduction
PDES is a self-contained system that inspects files, directories, and Git repositories using deterministic pattern matching and Named Entity Recognition (NER) to identify sensitive identifiers (emails, phone numbers, government IDs, credit cards, credentials, API keys, person names, addresses, and organizations) and classifies their exposure risk through a configurable, rules-based risk engine.

### 2. Functional Requirements Summary
- **Ingestion**: Individual file upload (FR-1.1), local folder recursive scanning (FR-1.2), Git repository clone (FR-1.3), traversal with filters (FR-1.4), multi-format parsers (FR-1.5: .txt, .py, .js, .json, .env, .csv, .docx, .pdf, .xlsx), Git commit history scan (FR-1.6), binary skipping (FR-1.7), max file size enforcement (FR-1.8).
- **Pattern Detection**: Email (FR-2.1), phone (FR-2.2), government IDs (FR-2.3: SSN, Aadhaar with Verhoeff, PAN), credit cards with Luhn (FR-2.4), credentials & API keys with Shannon entropy (FR-2.5), configurable patterns (FR-2.6).
- **NER Detection**: Person names (FR-3.1), locations/addresses (FR-3.2), organizations (FR-3.3), swappable interface (FR-3.4).
- **Consolidation**: Merging overlapping regex & NER spans into single record (FR-4.1), tracking location, source, masked values (FR-4.2).
- **Risk Engine**: Low, Medium, High, Critical classifications (FR-5.1), entity weighting (FR-5.2), file context weighting (.env files) (FR-5.3), proximity bonus (FR-5.4), external editable rules (FR-5.5).
- **Dashboard & Reporting**: Summary by risk level (FR-6.1), filtering (FR-6.2), masked by default with explicit reveal action (FR-6.3), CSV & PDF exports (FR-6.4), historical scan retention & diff (FR-6.5), cancel & progress monitoring (FR-7.1, FR-7.2), non-terminating file error logging (FR-7.3).

### 3. Non-Functional Requirements Summary
- **Performance**: 50 text files under 200KB scanned within 30s (NFR-1.1), asynchronous scan processing (NFR-1.2), API response under 500ms (NFR-1.3), fault-tolerant scan loops (NFR-1.4).
- **Security**: No scanned content transmitted externally (NFR-2.1), masked values by default (NFR-2.2), path traversal sanitization (NFR-2.3).
- **Usability**: Plain-language risk explanations (NFR-3.1), external configuration files (NFR-3.2), automated pytest coverage (NFR-3.3).
- **Portability**: Deployable via Docker Compose with zero OS-specific prerequisites (SRS 5.4).
