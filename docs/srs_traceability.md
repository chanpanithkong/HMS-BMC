# HMS-BMC SRS Traceability & Architecture Checklist

Source: [srs_extracted.md](file:///C:/Users/Jam/next/HMS-BMC/docs/srs_extracted.md) (`HMS-SRS-001` v1.0)

## 1. Roles (14) & Permission Model (`SEC-*`, `FR-USER-*`)
Roles: `SYSADMIN`, `OWNER`, `GM`, `FOM`, `RECEPT`, `RESV`, `ACCT`, `HKSUP`, `HKSTAFF`, `MAINT`, `SVCSTAFF`, `INVOFF`, `AUDITOR`, `GUEST`.
Actions: `view`, `create`, `edit`, `approve`, `export`, `void`, `manage` (+ `limit_amount`, `limit_percent`, record scope).
Separation of duties (`BR-037`): requester != approver on discounts above limit, refunds, post-invoice credit notes/voids, adjustments, expenses, stock adjustments, over-receipts, permission changes.

## 2. Core Engines & Concurrency (`BR-*`, `NFR-INT-*`, `Section 10.8`)
- **Pricing Engine (`BR-010`, `BR-011`)**: Precedence `SPECIAL_DATE > SEASON > WEEKEND > STANDARD`, plus `extra_person_rates` for adults/children above `base_occupancy`. Non-overlapping seasons/special dates enforced.
- **Tax & Service Charge Engine (`BR-013`)**: Configurable `tax_definitions` (`is_inclusive`, `applies_to`, `calc_order`, `compound_on`, `effective_from/to`). Per-line rounding to minor unit, versioned snapshot in `charge_taxes`.
- **Currency & Cash Rounding Engine (`BR-021`, `BR-044`)**: Base currency `USD` (`numeric(14,2)`), `KHR` (`numeric(16,0)` whole riel, configurable cash rounding e.g. 100 riel with separate rounding line). Immutable `exchange_rates` once used.
- **Availability & Locking (`BR-003`, `BR-004`, `BR-045`)**:
  - `room_assignments`: PostgreSQL `EXCLUDE USING gist (room_id WITH =, stay_range WITH &&) WHERE (is_active)` on `daterange(arrival, departure, '[)')`.
  - `room_blocks`: `EXCLUDE USING gist (room_id WITH =, block_range WITH &&) WHERE (status = 'ACTIVE')`.
  - `room_type_inventory`: `(room_type_id, night)` locked with `SELECT ... FOR UPDATE ORDER BY room_type_id, night`, `CHECK (committed <= sellable + overbook_limit)`.
- **Balance Engine (`BR-015`)**: Derived from `folio_charges` + `charge_taxes` - `payment_allocations` + `refunds` +/- `adjustments`. Never editable directly.
- **Document Numbering (`BR-017`)**: Row-locked `numbering_series` (`SELECT ... FOR UPDATE`) for `INV`, `RCPT`, `CN`, `REF`, `WO`, `PO`, `EXP`. Non-sequential `booking_ref` (8 chars unambiguous alphabet).
- **Idempotency (`NFR-REL-004`)**: `idempotency_keys` table storing `(key, method, path, request_hash, response_status, response_body, expires_at)` for 24h replay protection.
- **Immutable Audit Trail (`FR-AUD-*`, `NFR-INT-008`)**: `audit_logs` written in the same transaction; DB trigger/rule + role privilege preventing `UPDATE`/`DELETE` on `audit_logs`, `folio_charges`, `payments`, `inventory_transactions`. Masked IDs in audit payloads.
- **Encryption & Storage (`BR-022`, `SEC-004`, `SEC-005`)**: Guest ID numbers encrypted at rest (Fernet/AES-GCM key from env) + HMAC-SHA256 `id_number_hash` + `id_last4`. Attachments validated by magic bytes (`.jpg`, `.png`, `.webp`, `.pdf`), stored in MinIO/S3 with 15-min SigV4 presigned URLs.

## 3. Modules & Endpoints (18 Modules)
1. `DASH`: Role-specific KPIs, room/HK counts, occupancy/ADR/RevPAR, posted revenue vs collected payments, booking/revenue trends, drill-down links.
2. `ROOM`: Buildings, floors, room types, beds, amenities, rooms (3 independent statuses: `inventory_status`, `housekeeping_status`, `occupancy_status`), rate plans, room rates (standard/weekend/season/special), extra person rates, room blocks (`OOO`, `OOS`, `HOLD`, `HOUSE_USE`), room history, room status board.
3. `RES`: Availability search, quote, individual/walk-in/group reservations, group blocks with release date, room assignment/unassignment, booking confirmation PDF, timeline calendar, cancellation with policy fee, tentative expiry, no-show, complimentary/house-use, reinstatement.
4. `GUEST`: Guest profiles (Latin + Khmer), encrypted ID documents + audited reveal, duplicate detection (ID hash, phone, email, name+DOB), merge profiles, preferences, notes/VIP flags, history, company/travel-agent profiles, anonymisation.
5. `FO`: Arrivals/departures lists, check-in (BR-026 check, ID required, eligible room, folio creation, deposit transfer, registration card PDF), walk-in workflow, early check-in / late check-out fee or waiver, room move, check-out (BR-027 zero balance or AR transfer, departure HK task), undo check-in/out within window.
6. `BILL`: Folios (guest, master, company, non-resident), split folio routing, charges, discounts (role limit + approval), pre-invoice void, post-invoice credit notes/adjustments, payments (USD/KHR, KHR cash rounding, card last4/ref only, deposit receipt), payment reversal, refunds (SoD approval, <= net paid), invoices (A4 PDF + 80mm receipt), cashier shifts (opening float per currency, expected vs counted cash, variance approval), daily cash summary, AR accounts, night audit (idempotent per business date).
7. `HK`: Housekeeping status board, auto departure tasks, stayover tasks, supervisor assignment, mobile/tablet task start/pause/complete, inspection pass/fail (D-14 gate), DND/Refused Service flags, damage reports (-> MNT work order), lost & found, staff workload.
8. `MNT`: Issue reporting, work orders (Critical/High/Medium/Low, Open..Verified), technician/contractor assignment, OOO/OOS room blocking (reject if occupied or conflicting assignments), verification releases block -> Dirty, equipment registry, preventive schedules, labour/contractor costs, spare parts issued from inventory.
9. `SVC`: Service outlets (enable/disable, staff outlet scope), categories, products with effective-dated prices, service orders (in-house folio or non-resident), minibar, laundry, service revenue summary.
10. `INV`: Categories, items, UOM conversions, storage locations, suppliers, purchase requests -> purchase orders (approval above threshold), goods receipts (partial delivery, block over-receipt without approval), stock issues (WAC valuation), adjustments (reason + approval, no negative stock), physical stock counts, reorder alerts, immutable `inventory_transactions`.
11. `EXP`: Expense categories, expense registration (multi-currency, attachment required above threshold), role-limit approval routing (SoD), rejection with reason, reversal + re-entry, daily/monthly summaries.
12. `STAFF`: Departments, positions, employees (separate from users, optional 1:1 link), status change alerts to SYSADMIN when linked user active, shift schedules, attendance, active dept staff check for HK/MNT, staff activity summary.
13. `USER`: Users, roles, permissions, role editor + cross-role matrix, approval limits, self-assignment prevention, last-SYSADMIN protection, Argon2id/bcrypt, account lockout (5 failures -> 15 min), JWT + rotating refresh + HttpOnly cookie/bearer + TOTP 2FA, active sessions view/revoke, password reset tokens.
14. `RPT`: All 22 reports (`RPT-01`..`RPT-22`) with exact measures (Section 12.2), filters, PDF (Khmer font) + Excel (`openpyxl` typed cells + parameters sheet), export audit logging, role restriction, plus Double-Entry Accounting Journal view.
15. `NOTIF`: In-app notifications (low stock, night audit/backup/auth alerts, HK tasks, MNT critical/overdue, departure unpaid balances, employee inactive alert), bilingual templates (EN/KM), transactional outbox deliveries with retry & failure isolation.
16. `PORTAL`: Guest portal (`/portal`) with separate guest auth/registration, public availability search & bilingual room info, 10-min inventory hold during checkout, signed gateway callback confirmation, guest self-service reservations & profile.
17. `CFG`: Hotel profile (EN/KM, branding, tax ID), buildings/floors, currencies & cash rounding, immutable exchange rates, tax & service charge definitions, payment methods, guest required fields, check-in/out times & early/late policy, cancellation/deposit policies, numbering series, languages/timezone, document templates preview, notification settings, backup status, approval for financial config changes.
18. `AUD`: Immutable transaction-coupled audit log (`INSERT`/`SELECT` only), masked sensitive fields, search/filter & audited export.

## 4. Infrastructure & Acceptance
- Docker Compose: `postgres:16-alpine`, `pg_backup` (`pg_dump -Fc | gzip`, 14-day retention), `minio`, `backend` (FastAPI + WeasyPrint/Noto Khmer + worker), `frontend` (Next.js standalone), `nginx` (`nginx.conf` + `nginx.tls.conf` blueprint).
- Acceptance tests: `AT-DASH-01..04`, `AT-ROOM-01..06`, `AT-RES-01..09`, `AT-GUEST-01..04`, `AT-FO-01..06`, `AT-BILL-01..09`, `AT-HK-01..04`, `AT-MNT-01..03`, `AT-SVC-01..03`, `AT-INV-01..03`, `AT-EXP-01..02`, `AT-STAFF-01..02`, `AT-USER-01..04`, `AT-RPT-01..04`, `AT-NOTIF-01..02`, `AT-PORTAL-01..02`, `AT-CFG-01..03`, `AT-AUD-01..03`, `TS-01..10`, plus `SEC-*` tests.
