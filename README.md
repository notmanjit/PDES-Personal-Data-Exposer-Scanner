# Personal Data Exposure Scanner (PDES)

> Software Engineering Lab — CSMC502  
> Authors: Madhurjya Choudhury (CSM25045), Manjit Kumar Pankaj (CSM25033), Sarmin Sarma (CSM25059)

PDES is a high-performance, self-contained sensitive identifier scanner and exposure risk analyzer. It scans codebases, folders, uploaded files, and remote Git repositories using deterministic regex pattern matching, checksum validators (Luhn, Verhoeff, SSN, PAN), Shannon entropy calculation, and Named Entity Recognition (NER). Scored findings are classified (Critical, High, Medium, Low) by an explainable, rules-based risk engine and delivered through an interactive React dashboard with PDF and CSV export capabilities.

---

## Key Features

- **Ingestion & Target Support (Process 2.0)**:
  - Recursive folder scanning with include/exclude filters (FR-1.2, FR-1.4)
  - Git repository scanning with optional commit history diff inspection for deleted secrets (FR-1.3, FR-1.6)
  - Direct file uploads (FR-1.1)
  - Multi-format parsers: `.txt`, `.py`, `.js`, `.json`, `.env`, `.csv`, `.docx`, `.pdf`, `.xlsx` (FR-1.5)
  - Binary file skipping and file size limits (FR-1.7, FR-1.8)
  - Strict input path sanitization preventing path traversal (NFR-2.3)

- **Pattern & Checksum Detection (Process 3.0)**:
  - Email addresses (RFC compliant) (FR-2.1)
  - Phone numbers (international and domestic formats) (FR-2.2)
  - Government IDs: US SSN, Indian PAN, Indian Aadhaar validated with the **Verhoeff algorithm** (FR-2.3)
  - Credit Cards: Visa, MasterCard, Amex, Discover validated with the **Luhn algorithm (mod 10)** (FR-2.4)
  - Credentials & Secrets: AWS keys, GitHub tokens, Slack tokens, Google API keys, JWTs, private keys, and high-entropy secret detection (FR-2.5)
  - External configuration: patterns loaded from `backend/config/patterns.yaml` without modifying core code (FR-2.6)

- **Named Entity Recognition (NER)**:
  - Detection of Person names (FR-3.1), Physical addresses and locations (FR-3.2), Organizations (FR-3.3)
  - Swappable interface: supports Microsoft Presidio / spaCy, with an intelligent local offline heuristic engine fallback (FR-3.4, NFR-2.1)

- **Finding Consolidation & Risk Scoring (Process 4.0)**:
  - Merges overlapping regex and NER detections into unified finding records (FR-4.1)
  - Weighted risk scoring: entity base weights, file context bonuses (e.g. `+2.0` in `.env` files), and proximity bonuses (`+2.5` for co-located PII clusters) (FR-5.1 - FR-5.4)
  - Plain-language justifications explainable to non-specialists (NFR-3.1)
  - Severity categories: **Critical** (Red), **High** (Orange), **Medium** (Yellow), **Low** (Grey) (SRS 4.1)

- **Interactive Dashboard & Reporting (Process 5.0)**:
  - Live progress monitoring with cancellation controls (FR-7.1, NFR-1.2)
  - Masked values by default with explicit reveal action (FR-6.3, NFR-2.2)
  - Filterable by risk level, entity type, and file path (FR-6.2)
  - Instant CSV spreadsheet export (FR-6.4)
  - Styled Executive PDF report export with risk badges and summary statistics (FR-6.4)
  - Historical scan tracking and two-scan comparison audit (FR-6.5)

---

## Architecture & Directory Layout

```plaintext
pdes/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI REST API skeleton & lifecycle
│   │   ├── db.py                  # Database connection (PostgreSQL & SQLite)
│   │   ├── config_loader.py       # External YAML configuration manager
│   │   ├── api/                   # REST Endpoints (scans, findings, exports)
│   │   ├── services/              # Asynchronous scan manager daemon (1.0)
│   │   ├── scanner/               # File discovery, readers, git cloner (2.0)
│   │   ├── detectors/             # Pattern engine, validators, NER, consolidator (3.0)
│   │   ├── risk/                  # Rules-based risk engine (4.0)
│   │   ├── reports/               # CSV and ReportLab PDF generators (5.0)
│   │   ├── models/                # SQLAlchemy ORM models (D1)
│   │   └── schemas/               # Pydantic v2 validation schemas
│   ├── config/
│   │   ├── patterns.yaml          # External regex patterns (D2)
│   │   ├── risk_rules.yaml        # Weights, modifiers, proximity rules (D2)
│   │   └── scanner.yaml           # Limits, exclusions, supported extensions
│   ├── tests/                     # Automated pytest suite (20 tests, 100% passing)
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── api/client.js          # REST client
│   │   ├── components/            # Navbar, RiskBadge, SummaryCards, MaskedValue, FindingsTable
│   │   ├── pages/                 # NewScan, ScanProgress, Results, History, CompareScans, RulesConfig
│   │   ├── App.jsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.js
│   ├── nginx.conf
│   └── Dockerfile
│
├── database/
│   └── schema.sql                 # PostgreSQL 14+ schema with indexes
├── sample_data/                   # Test files with realistic mock PII
├── docs/                          # Architecture & SRS specifications
├── docker-compose.yml             # Single-command full stack deployment
├── .env.example
└── README.md
```

---

## Quickstart via Docker Compose (Recommended for Production / Evaluation)

To run the full stack (PostgreSQL 15, FastAPI Backend, React Frontend + Nginx) with zero manual environment configuration:

```bash
docker compose up --build
```

- **Frontend Dashboard**: Open [http://localhost:3000](http://localhost:3000)
- **Backend API & Swagger Docs**: Open [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check**: `GET http://localhost:8000/health`

---

## Quickstart for Local Development

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- Git

### 1. Backend Setup

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Run the API server
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
By default, the backend connects to an automatic local SQLite database (`pdes.db`). To connect to a PostgreSQL instance, set `DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/pdes`.

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```
Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Running Automated Tests

PDES includes a comprehensive test suite covering all validators, regex patterns, NER, consolidator, risk scoring rules, file discovery, and API endpoints (NFR-3.3):

```bash
# From the project root
python -m pytest backend/tests -v
```

All 20 unit and integration tests pass deterministically in under 4 seconds.

---

## Testing with Sample Data

PDES includes realistic, safe test files under `sample_data/`:
1. In the React Dashboard, click **New Scan**.
2. Select **Local Folder Path** and enter: `./sample_data` (or the absolute path).
3. Click **Start Security Scan**.
4. Monitor the live progress bar and transition to the results dashboard.
5. Review the categorized findings:
   - AWS Keys and GitHub tokens detected and scored as **Critical**.
   - Database credentials in `.env` elevated by file context modifiers.
   - Credit card numbers verified with Luhn algorithm.
   - Masked values revealed on demand.
   - Export results to **CSV** or styled **PDF**.

---

## License & Compliance Note (SRS 7.1)
Scan results and exported reports contain sensitive data identifiers. PDES is a detection aid and does not transmit raw scanned file contents to any third-party service (NFR-2.1).
