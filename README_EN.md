# Medical Insurance Catalog Version Alignment Engine (Catalog Alignment Gateway)

## Product Positioning

**A catalog-dictionary collaborative tracking gateway for medical technology systems**

This product provides hospital IT departments, medical insurance offices, and medical affairs departments with version alignment monitoring, drift early warning, and audit traceability capabilities between medical insurance catalog versions and in-house information systems (HIS drug dictionary, LIS test item association tables). It provides verifiable evidence materials during new version releases, monthly reconciliation, or spot inspections from the medical insurance bureau.

## Target Users

- **IT Department (Primary)**: Responsible for maintaining version synchronization of HIS drug dictionaries and LIS association tables
- **Medical Insurance Office (Secondary)**: Responsible for medical insurance reconciliation, appeals, and recovery
- **Medical Affairs Department (Tertiary)**: Responsible for regulatory compliance and grade review material preparation

## Core Features

### M1 Catalog Parser
- Parses National Medical Insurance Bureau catalog JSON, extracting version numbers, effective dates, and item lists
- Handles multi-version coexistence (historical + current + pending effective versions)
- Detects version conflicts and outputs conflict lists

### M2 HIS Dictionary Mapping Engine
- Builds mapping relationships between HIS drug dictionary → catalog versions
- Detects version drift (ahead/behind/not synchronized)
- Outputs mapping quality reports (coverage rate, unknown rate, conflict rate)

### M3 LIS Test Item Association Mapping
- Maps LIS test item association tables to catalog versions
- Cross-system drift reports (which test items have drug association versions lagging behind)

### M4 Alignment Monitoring Engine
- Four-state state machine: ALIGNED / DRIFTED / UNKNOWN / SYNCING
- Drift detection rules with severity scoring (1–5)
- Polling scheduler + emergency check mode

### M5 Alert and Audit Chain
- Alert generator: filterable by department/severity, writes to JSONL
- HMAC-SHA256 tamper-proof audit chain
- Structured audit log archiving (JSONL), supports querying by time/version range

### M6 REST API (M5a)
- `GET /health` — Liveness probe
- `GET /ready` — Readiness probe (SQLite writable + catalog readable + HMAC configured)
- `GET /align/status` — Current alignment status
- `POST /align/check` — Trigger immediate alignment check
- `GET /align/alerts` — Alert query
- `GET /align/audit` — Audit timeline (spot inspection evidence)
- `GET /align/config` — Current configuration query
- `PATCH /align/config` — Runtime configuration update

### M7 CLI Tool (M5b)
- `align-cli check` — Trigger immediate alignment check
- `align-cli status` — Query current alignment status (without triggering new check)
- `align-cli report` — Generate HTML/JSON report

### M8 Report Generator
- HTML visual report (for medical affairs/insurance departments)
- JSON structured report (for OA system integration)

## Tech Stack

- **Python 3.11+**
- **FastAPI** — REST API
- **Typer** — CLI tool
- **SQLite** — Persistent state
- **cryptography** — HMAC-SHA256 audit chain
- **Pydantic** — Data models
- **Jinja2** — HTML report templates
- **Docker** — Containerized deployment

## Quick Start

### Method One: Docker Deployment (Recommended)

```bash
# Build image
docker build -t catalog-align-gateway .

# Start service
docker-compose up -d

# Check service status
curl http://127.0.0.1:8000/health
```

### Method Two: Local Run

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure environment variables
cp config/.env.example .env
# Edit .env, fill in real paths and keys

# Start API service
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Or use CLI
align-cli --config config/catalog_config.yaml check --catalog data/sample_catalog.json --his-dict data/sample_his_dict.json
```

## Directory Structure

```
catalog-align-gateway/
├── src/
│   ├── models/          # Pydantic data models (M1/M2)
│   ├── parsers/          # Catalog parser (M1)
│   ├── mappers/          # HIS/LIS mapping engine (M2)
│   ├── engine/           # Alignment monitoring engine (M3)
│   ├── audit/            # Alert generator + HMAC audit chain (M4)
│   ├── api/              # FastAPI main app + routes (M5a)
│   ├── cli/              # Typer CLI (M5b)
│   └── reports/          # Report generator (M8)
├── config/
│   ├── .env.example      # Environment variable template
│   └── catalog_config.yaml  # Application configuration
├── data/                 # Sample data
│   ├── sample_catalog.json
│   ├── sample_his_dict.json
│   └── sample_lis_mapping.json
├── tests/                # Test suite
├── templates/            # Jinja2 report templates
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## API Documentation

After starting the service, visit: `http://<host>:8000/docs` to view Swagger UI.

## Configuration

### Environment Variables (.env)

| Variable | Description | Example |
|----------|-------------|---------|
| `CATALOG_JSON_PATH` | National Medical Insurance Bureau catalog JSON path | `/data/catalog.json` |
| `HIS_DICT_PATH` | HIS drug dictionary snapshot path | `/data/his_dict.json` |
| `LIS_MAPPING_PATH` | LIS test item association table path | `/data/lis_mapping.json` |
| `SQLITE_PATH` | SQLite database path | `/data/align.db` |
| `HMAC_KEY` | HMAC signature key (replace in production) | `changeme` |
| `API_KEY` | API authentication key (replace in production) | `changeme` |
| `JWT_SECRET` | JWT authentication key (replace in production) | `changeme` |

### Application Configuration (catalog_config.yaml)

```yaml
alert_thresholds:
  drift_severity_mapping:
    1: info
    2: warning
    3: warning
    4: error
    5: critical

polling_interval_seconds: 3600   # Default polling interval (seconds)
default_catalog_version: "v2026a"  # Default catalog version
```

## Minimal Data Contract

**Input:**
- National Medical Insurance Bureau catalog JSON (with version number, item codes, indication restrictions, reimbursement rates)
- HIS drug dictionary snapshot (with drug_id, drug_name, catalog_version_tag)
- LIS test item association table (with test_code, drug_code, mapping_version)

**Output:**
- Alignment status report (JSON)
- Alert records (JSONL)
- Audit chain (JSONL)
- HTML visual report

## Compliance and Security

- API authentication supports API Key or JWT mode (stub implementation, replace with real keys in production)
- HMAC-SHA256 audit chain ensures version switching operations are tamper-proof
- Audit logs support spot inspection evidence

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
