# HMS-BMC — Enterprise Hotel Management System

Full-stack bilingual (English / Khmer) Hotel Management System built against `HMS-SRS-001` v1.0, covering all 18 operational, financial, back-office, governance, and guest portal modules (`DASH`, `ROOM`, `RES`, `GUEST`, `FO`, `BILL`, `HK`, `MNT`, `SVC`, `INV`, `EXP`, `STAFF`, `USER`, `RPT`, `NOTIF`, `PORTAL`, `CFG`, `AUD`).

## Stack Overview

| Layer | Technology |
|---|---|
| **Backend** | FastAPI 0.115.6 (Python 3.12), SQLAlchemy 2.0.36 (`asyncpg`), Alembic 1.14.0 |
| **Database** | PostgreSQL 16 (`btree_gist` non-overlapping date ranges, `pg_trgm`, immutability triggers) |
| **Frontend** | Next.js 15.1.6 (App Router standalone), React 19, TypeScript 5.7, Tailwind CSS 4 |
| **Storage & Printing** | MinIO (S3 SigV4 15-min presigned URLs), WeasyPrint (Khmer Noto/Khmer OS PDFs), `openpyxl` (`.xlsx`) |
| **Proxy & Backups** | Nginx 1.27 (`nginx/nginx.conf` dev HTTP, `nginx/nginx.tls.conf` TLS 1.3 + HSTS), `pg_backup` daily sidecar |

## Quick Start (Docker Compose)

1. Copy the environment template (already pre-populated in `.env` for local development):
   ```bash
   cp .env.example .env
   ```
2. Build and start all 6 services (`postgres`, `pg_backup`, `minio`, `backend`, `frontend`, `nginx`):
   ```bash
   docker compose up -d --build --wait
   ```
3. Verify health & access URLs:
   - **Web App (Nginx Gateway)**: `http://localhost:8080`
   - **Guest Portal**: `http://localhost:8080/portal`
   - **API Swagger Docs**: `http://localhost:8000/api/v1/docs`
   - **Health Probe**: `http://localhost:8080/health/ready` → `{"status":"ready"}`

> **Production Security:** Before deploying beyond localhost, generate fresh random secrets in `.env` (`SECRET_KEY`, `PII_ENCRYPTION_KEY`, `HMAC_KEY`, `POSTGRES_PASSWORD`, `S3_SECRET_KEY`, `PAYMENT_GATEWAY_WEBHOOK_SECRET`), set `APP_ENV=production` and `COOKIE_SECURE=true`, configure verified statutory VAT/Service Charge rates and live FX rates under **Settings & RBAC**, and deploy TLS using `nginx/nginx.tls.conf`.

## Local Development & Quality Checks

### Backend
```bash
cd backend
pip install -r requirements.txt
python -m alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Run unit + live PostgreSQL acceptance suite inside the running container:
```bash
docker exec -e RUN_INTEGRATION=1 -e HMS_API_BASE_URL=http://localhost:8000/api/v1 hms-bmc-backend-1 python -m pytest -v
```

### Frontend
```bash
cd frontend
pnpm install --config.dangerously-allow-all-builds=true
pnpm exec tsc --noEmit
pnpm dev
```

## Handover Documentation (`docs/`)

- [HMS-Technical-Documentation.pdf](docs/HMS-Technical-Documentation.pdf) ([DOCX](docs/HMS-Technical-Documentation.docx)) — Architecture, 97-table data model, 129-path/153-op API, security, operations
- [HMS-Setup-and-Demo-Guide.pdf](docs/HMS-Setup-and-Demo-Guide.pdf) ([DOCX](docs/HMS-Setup-and-Demo-Guide.docx)) — Phase-by-phase onboarding runbook & full 14-role Demo Day script
- [HMS-User-Guide-by-Role.pdf](docs/HMS-User-Guide-by-Role.pdf) ([DOCX](docs/HMS-User-Guide-by-Role.docx)) — Illustrated SOPs, approval limits, and page access matrix for all roles
- [srs_traceability.md](docs/srs_traceability.md) & [srs_extracted.md](docs/srs_extracted.md) — Complete `HMS-SRS-001` requirement mapping
