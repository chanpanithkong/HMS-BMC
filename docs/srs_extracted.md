SOFTWARE REQUIREMENTS SPECIFICATION

Hotel Management System

Prepared for the Hotel Management System Development Project

| Document title | Hotel Management System - Software Requirements Specification |
| --- | --- |
| Document version | 1.0 |
| Document status | Draft for Review |
| Prepared for | Hotel Management System Development Project |
| Prepared by | Business Analysis and System Design Team |
| Date | 27 October 2026 |

This document is a draft for review and approval. Assumptions, proposed targets, illustrative values and items requiring verification against current official Cambodian sources are labelled throughout. No legal, tax or regulatory compliance is claimed, and the document does not describe implemented or tested software.

# Document Control

| Item | Detail |
| --- | --- |
| Document title | Hotel Management System - Software Requirements Specification |
| Document identifier | HMS-SRS-001 |
| Document version | 1.0 |
| Document status | Draft for Review — not approved |
| Prepared for | Hotel Management System Development Project |
| Prepared by | Business Analysis and System Design Team |
| Date | 27 October 2026 |
| Classification | Confidential — Project Use |

Revision history

| Version | Date | Author | Description |
| --- | --- | --- | --- |
| 1.0 | 27 October 2026 | Business Analysis and System Design Team | First complete draft for stakeholder review, including requirements catalogues, database design, architecture, testing, traceability and roadmap |

Version 1.0 is a draft for review, as requested in the project metadata. It does not become the approved baseline until the approval table below is signed, and any changes agreed during review are recorded as a new revision.

Approval (pending)

| Role | Name | Decision | Signature | Date |
| --- | --- | --- | --- | --- |
| Hotel Owner (Sponsor) |  |  |  |  |
| Hotel Manager |  |  |  |  |
| Front Office Manager |  |  |  |  |
| Accountant |  |  |  |  |
| System Administrator / IT |  |  |  |  |
| Project Manager |  |  |  |  |

Deliverables map

| Deliverable | Location in this document |
| --- | --- |
| 1. Complete SRS document | Sections 1–21 |
| 2. Functional requirements catalogue | Section 6 (by module) and Appendix A (consolidated) |
| 3. Non-functional requirements catalogue | Section 7 and Appendix B (consolidated) |
| 4. Business rules catalogue | Section 8 |
| 5. Database design specification | Section 10 |
| 6. System architecture specification | Sections 11, 13 and 15 |
| 7. Testing and traceability specification | Sections 16, 17 and 20 |
| 8. Implementation roadmap | Section 19 |

Statement labels used in this document

| Label | Meaning |
| --- | --- |
| [Assumption A-nn] | Provisional assumption; must be confirmed (Section 5.1) |
| [Verify V-nn] | Item requiring verification against current official Cambodian sources or qualified advice (Section 5.4) |
| [Decision D-nn] | Open decision for the hotel (Section 5.5) |
| Proposed target | Quality target not yet agreed or measured |
| Illustrative | Example only — rates, taxes, exchange rates and amounts are not real or confirmed values |
| Configurable | Set by authorised users; not hard-coded |

# 1. Introduction

## 1.1 Purpose

This Software Requirements Specification (SRS) defines the functional, non-functional, data, integration, reporting, security, user-interface, architectural, testing and operational requirements of the Hotel Management System (HMS). It is the basis for review and approval before design and development, and for later acceptance testing.

## 1.2 Intended Audience

| Audience | Use of this document |
| --- | --- |
| Hotel owner and managers | Confirm scope, policies, priorities and decisions |
| Front office, housekeeping, maintenance, accounting staff | Validate workflows and rules |
| Software developers | Implement requirements, rules and APIs |
| UI/UX designers | Design screens and flows (Section 14) |
| Database designers | Implement the data model (Section 10) |
| Testers | Derive tests from acceptance criteria (Sections 16–17) |
| Project manager | Plan phases, dependencies and risks (Section 19) |

## 1.3 Product Scope Summary

The HMS is a web application that centralises front office, reservations, rooms, guests, billing, housekeeping, maintenance, additional services, inventory, expenses, staff records, reporting, notifications, configuration and audit for one hotel property initially, with an architecture prepared for multiple properties.

## 1.4 Document Conventions

- Functional requirements: FR-[MODULE]-nnn; non-functional: NFR-[CATEGORY]-nnn; business rules: BR-nnn; use cases: UC-nn; acceptance tests: AT-[MODULE]-nn; reports: RPT-nn; business objectives: BO-nn.

- Module codes: DASH, ROOM, RES, GUEST, FO (check-in/check-out), BILL, HK, MNT, SVC, INV, EXP, STAFF, USER, RPT, NOTIF, PORTAL, CFG, AUD.

- Priorities: Must Have, Should Have, Could Have (MoSCoW). Optional modules are marked as such.

- A night is the stay date from the evening of date d to the morning of d + 1; a stay from 10 to 13 November consists of the nights of 10, 11 and 12 November.

- Monetary examples use USD and KHR for illustration only.

## 1.5 References

| Ref | Source | Use |
| --- | --- | --- |
| R1 | ISO/IEC/IEEE 29148:2018 | Requirements structure |
| R2 | OWASP Top 10 and ASVS 4.x | Security reference (no compliance claimed) |
| R3 | PCI DSS (current version) | Reference for card-data handling scope; the HMS stores no card data (A-12) |
| R4 | W3C WCAG 2.2 | Proposed accessibility target |
| R5 | Unicode Standard — Khmer block | Khmer text |
| R6 | Current Cambodian laws, regulations and official guidance on tax, accounting, tourism/hotel operation, guest registration and personal data | To be identified and verified (Section 5.4) |

# 2. Business Background and Objectives

## 2.1 Background

Small and medium-sized hotels in Cambodia commonly manage reservations, room status, guest records, billing and cash through a mix of paper registers, spreadsheets, messaging apps and standalone tools. Typical consequences include double bookings, room status uncertainty between front office and housekeeping, billing errors, untraceable payment corrections, slow month-end reporting and limited visibility for owners. These are stated as typical problems for validation with the hotel [Decision D-01].

## 2.2 Business Objectives

| ID | Objective | Indicative Measure (to be agreed) |
| --- | --- | --- |
| BO-01 | Eliminate double bookings and conflicting room assignments | Zero overlapping confirmed assignments enforced by the database |
| BO-02 | Give staff a single, real-time view of room status | Room inventory, housekeeping and occupancy status visible on one board |
| BO-03 | Accurate, traceable billing and payments | All charges, payments, refunds and corrections linked to folios with audit trail; daily cashier reconciliation |
| BO-04 | Faster front-office service | Check-in and check-out completed within agreed task times (NFR-USA) |
| BO-05 | Coordinated housekeeping and maintenance | Rooms released for sale only after cleaning/inspection or maintenance completion |
| BO-06 | Owner and manager visibility of performance | Occupancy, ADR, RevPAR, revenue, receivables and expenses available on demand |
| BO-07 | Control of costs and supplies | Expenses approved and recorded; stock levels and reorder alerts maintained |
| BO-08 | Protect guest data and financial integrity | RBAC, audit logging, encryption of sensitive data, separation of duties |
| BO-09 | Support local practice | Khmer/English, USD/KHR, cash and bank transfer, local formats |
| BO-10 | Allow growth | Architecture supports more rooms, users and future properties |

## 2.3 Expected Benefits

Benefits are expected, not yet achieved: fewer booking errors; reduced revenue leakage from unposted charges; faster check-out; reliable management reports; stronger controls over cash and refunds; better guest service through preferences and history.

# 3. System Scope

## 3.1 Modules and Release Classification

| # | Module | Code | Classification | Phase |
| --- | --- | --- | --- | --- |
| 1 | Dashboard | DASH | Must (basic); Should (trends) | 1 / 2 |
| 2 | Room and Room Type Management | ROOM | Must | 1 |
| 3 | Reservation Management | RES | Must | 1 |
| 4 | Guest Management | GUEST | Must | 1 |
| 5 | Check-in and Check-out | FO | Must | 1 |
| 6 | Billing, Invoices and Payments | BILL | Must | 1 |
| 7 | Housekeeping | HK | Must (status); Should (tasks, inspection) | 1 / 2 |
| 8 | Maintenance | MNT | Should | 2 |
| 9 | Additional Services and Restaurant Charges | SVC | Should; configurable per hotel | 2 |
| 10 | Inventory and Purchasing | INV | Should | 2 |
| 11 | Expense Management | EXP | Should | 2 |
| 12 | Staff and Employee Management | STAFF | Should | 2 |
| 13 | User and Role Management | USER | Must | 1 |
| 14 | Reporting and Analytics | RPT | Must (essential); Should (advanced) | 1 / 2 |
| 15 | Notifications | NOTIF | Should | 2 |
| 16 | Guest Portal and Online Booking | PORTAL | Could — optional module | 3 |
| 17 | System Configuration | CFG | Must | 1 |
| 18 | Audit Trail | AUD | Must | 1 |

## 3.2 Out of Scope (unless separately approved)

Full general-ledger accounting and statutory financial statements; payroll; full restaurant point-of-sale (POS) operation (only charge posting is in scope); channel manager and OTA connectivity (Phase 3); door-lock/key-card integration; storage of payment card data; native mobile apps; revenue-management optimisation.

## 3.3 Context Diagram

Figure 1. Context Diagram

# 4. Stakeholders and User Roles

## 4.1 Roles and Responsibilities

| Code | Role | Responsibilities | Key Restrictions |
| --- | --- | --- | --- |
| SYSADMIN | System Administrator | Users, roles, technical settings, backups, monitoring | No financial postings or approvals; cannot grant self permissions |
| OWNER | Hotel Owner | Strategic oversight, approval of policies, high-value approvals, all reports | Does not perform routine postings by default |
| GM | Hotel Manager | Operations management; approves discounts, refunds, voids and expenses within limits; pricing; reports | Cannot approve own requests |
| FOM | Front Office Manager | Front office supervision; overrides (room moves, late check-out), shift reconciliation approval, discounts within limit | Limited financial approvals |
| RECEPT | Receptionist | Reservations, walk-ins, check-in/out, folio postings, payments, receipts | No refunds/voids approval; discounts only within own limit |
| RESV | Reservation Officer | Reservations, groups, availability, confirmations, deposits | No check-out or refunds |
| ACCT | Accountant | Payments review, invoices, refunds processing, reconciliation, expenses, financial reports, exchange rates (if delegated) | Cannot approve own adjustments |
| HKSUP | Housekeeping Supervisor | Assign tasks, inspect rooms, release rooms, lost and found, damage reports | No billing |
| HKSTAFF | Housekeeping Staff | View and update assigned tasks; report issues | Own tasks only |
| MAINT | Maintenance Staff | Work orders, status updates, parts usage | Room blocking requires authorised role (FOM/GM/HKSUP or maintenance supervisor permission) |
| SVCSTAFF | Restaurant or Service Staff | Record service orders and post charges to folios of in-house guests | Own outlet only; no corrections after posting |
| INVOFF | Inventory Officer | Items, stock receipts/issues, purchase requests, goods receipt | Stock adjustments above threshold need approval |
| AUDITOR | Auditor / Read-Only Manager | Read-only access to records, reports and audit logs | No create/edit/approve |
| GUEST | Guest / Customer (optional portal) | Own profile and reservations | Own data only |

## 4.2 Permission Model

Permissions are expressed as <resource>.<action> where action ∈ {view, create, edit, approve, export, void/delete, manage}. A role grants permissions; record scope (own tasks, own outlet, own reservations for guests) and approval limits (amount or percentage bands) further restrict access. All checks are enforced by the backend (Section 13).

## 4.3 Role–Permission Matrix (proposed default)

Legend: V view · C create · E edit · A approve · X export · D void/deactivate (no physical deletion of financial records) · M manage · — none · (o) own records/tasks only · (l) within limit.

| Area | SYSADMIN | OWNER | GM | FOM | RECEPT | RESV | ACCT | HKSUP | HKSTAFF | MAINT | SVCSTAFF | INVOFF | AUDITOR | GUEST |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dashboard | V (tech) | V | V | V | V | V | V | V (HK) | — | V (MNT) | — | V (INV) | V | — |
| Rooms and types | V | V | V C E D | V E (status) | V | V | V | V E (HK status) | V (o) | V | — | — | V | — |
| Rates and pricing | — | V A | V C E A | V | V | V | V | — | — | — | — | — | V | V (public) |
| Reservations | — | V | V C E D A | V C E D A (l) | V C E D | V C E D | V | V (arrivals) | — | — | — | — | V | V C E D (o) |
| Guests | — | V | V C E | V C E | V C E | V C E | V | V (name/room) | — | — | V (name/room) | — | V (masked) | V E (o) |
| Check-in / out | — | V | V C E A | V C E A | V C E | — | V | — | — | — | — | — | V | — |
| Folio charges | — | V | V C E A | V C A (l) | V C | — | V C | — | — | — | C (o outlet) | — | V | V (o) |
| Payments, receipts | — | V | V C | V C | V C | V C (deposits) | V C | — | — | — | — | — | V | C (online, if enabled) |
| Refunds, voids, corrections | — | V A | V A (l) | V A (l) | C (request) | C (request) | V C E | — | — | — | — | — | V | — |
| Invoices | — | V X | V C X | V C X | V C | — | V C X | — | — | — | — | — | V X | V (o) |
| Housekeeping | — | V | V | V | V | — | — | V C E A | V E (o) | V | — | — | V | — |
| Maintenance | — | V | V A | V C | C (report) | — | V | C (report) | C (report) | V C E | — | — | V | — |
| Services | — | V | V C E | V | V C | — | V | — | — | — | V C (o) | — | V | — |
| Inventory and purchasing | — | V A | V A | — | — | — | V | V C (requests) | — | V C (parts) | — | V C E | V | — |
| Expenses | — | V A | V C A (l) | V C | — | — | V C E | — | — | — | — | V C | V | — |
| Staff | V (link) | V | V C E | V | — | — | V | V (HK staff) | — | — | — | — | V | — |
| Reports | V (tech) | V X | V X | V X (FO) | V (shift) | V (res) | V X | V (HK) | — | V (MNT) | V (outlet) | V (INV) | V X | — |
| Users and roles | V C E D M | V | V | — | — | — | — | — | — | — | — | — | V | — |
| Settings | V E (tech) | V A M | V E (operational) | V | — | — | V E (fin, if delegated) | — | — | — | — | — | V | — |
| Audit logs | V X | V X | V | — | — | — | V (finance) | — | — | — | — | — | V X | — |

Final role assignments and approval limits require hotel approval [Decision D-05].

# 5. Assumptions, Constraints and Dependencies

## 5.1 Assumptions

| ID | Assumption | Implication |
| --- | --- | --- |
| A-01 | Initial deployment serves one hotel property; data model includes hotel_id for future multi-property | Multi-property UI and reporting deferred to Phase 3 |
| A-02 | Web application accessed by browser | No native apps |
| A-03 | Multiple staff use the system simultaneously (provisional: up to 30 concurrent staff users) | Concurrency controls required (Section 10.8) |
| A-04 | PostgreSQL database | Section 10 |
| A-05 | Next.js + TypeScript frontend; Python + FastAPI backend | Section 15 |
| A-06 | English and Khmer interface and documents | Unicode, fonts, translations |
| A-07 | USD and KHR supported where configured; USD is the provisional base (accounting) currency | Exchange-rate rules (BR-021) |
| A-08 | Cash and bank transfer always supported; card and online payments depend on integrations | Payment method configuration |
| A-09 | Audit trail for important business and financial operations | Section 6.18 |
| A-10 | Guest online booking optional for first release | Module 16 is Phase 3 |
| A-11 | Restaurant, spa and other services configurable (may be disabled) | Module 9 |
| A-12 | No raw payment card data (PAN, CVV, track data) is stored or processed by the HMS | Card payments recorded by reference from a terminal/gateway |
| A-13 | Reservation, folio charge, invoice and payment are distinct records and events | Section 10.6 |
| A-14 | Provisional size for design and testing: up to 150 rooms, 30 concurrent staff users, 20,000 guest profiles, 15,000 reservations per year | Performance targets (Section 7.1) |
| A-15 | Night audit (end-of-day) is performed once per business day, posting room charges for in-house guests | Billing design (Module 6) |
| A-16 | Time zone Asia/Phnom_Penh (UTC+7) | Business date and timestamps |
| A-17 | Standard check-in 14:00 and check-out 12:00 (illustrative, configurable) | Early/late charges |
| A-18 | Rooms are sold per night; day-use and hourly rates are not in the first release | Rate model |

## 5.2 Constraints

| ID | Constraint |
| --- | --- |
| C-01 | Technology stack: Next.js, React, TypeScript, Tailwind CSS, shadcn/ui; Python, FastAPI, Pydantic, SQLAlchemy; PostgreSQL |
| C-02 | All critical business rules, calculations and authorisation enforced in the backend and, where structural, in the database |
| C-03 | No storage of raw card credentials |
| C-04 | Legal, tax and regulatory requirements must not be assumed; they must be verified (Section 5.4) |
| C-05 | Budget, team size and dates not yet defined; no delivery dates are committed |
| C-06 | Internet connectivity quality at the property may vary; the design must tolerate brief interruptions (NFR-REL) |

## 5.3 Dependencies

| ID | Dependency | Affects |
| --- | --- | --- |
| DP-01 | Payment gateway or card terminal provider (if card/online payments required) | BILL, PORTAL |
| DP-02 | Email/SMS/messaging provider (e.g., SMTP, SMS gateway, messaging app business API) | NOTIF |
| DP-03 | Hosting provider or local server | Deployment, availability, backups |
| DP-04 | Licensed Khmer Unicode fonts for PDFs | Documents |
| DP-05 | Official current tax rules and exchange-rate source chosen by the hotel | BILL, CFG |
| DP-06 | Accounting system export format (if integration needed) | RPT, Section 11 |

## 5.4 Items Requiring Verification Against Current Official Cambodian Sources

The following must be verified with the relevant authorities, official publications, or qualified tax/legal advisers before configuration. The HMS will not hard-code any of them.

| ID | Item to Verify | Why It Matters | Responsible |
| --- | --- | --- | --- |
| V-01 | Which taxes apply to hotel accommodation, food and beverage and other services; their rates, bases, inclusive/exclusive presentation and calculation order | Tax configuration and invoice content | Accountant / tax adviser |
| V-02 | Invoice and receipt requirements (mandatory fields, numbering, language, taxpayer identification, e-invoicing obligations if any) | Invoice templates and numbering | Accountant / tax adviser |
| V-03 | Accounting and record-keeping requirements, including retention periods for financial records | Data retention | Accountant |
| V-04 | Whether hotels must record and/or report guest identity information (for example for foreign guests) to any authority, the required data fields and timing | Guest identification fields and reports | Hotel owner / legal adviser |
| V-05 | Current personal-data protection and privacy requirements applicable to guest and employee data | Privacy controls and retention | Legal adviser |
| V-06 | Rules on pricing or invoicing in KHR and USD, and any official exchange-rate reference to use | Currency rules | Accountant |
| V-07 | Requirements for card payments and payment service providers | Integrations | Hotel owner / provider |
| V-08 | Any tourism or hotel licensing requirements affecting records or reporting | Reports | Hotel owner |
| V-09 | Employment-record requirements for staff data | Staff module | HR / legal adviser |

## 5.5 Open Decisions

| ID | Decision | Owner |
| --- | --- | --- |
| D-01 | Confirm current problems and priorities | Owner |
| D-02 | Rate structure: seasons, weekend definition, special dates, child policy, extra-person rules | GM |
| D-03 | Deposit, cancellation, no-show, early/late policies | GM / Owner |
| D-04 | Discount and approval limits by role | Owner |
| D-05 | Final role-permission matrix | Owner, GM |
| D-06 | Exchange-rate source, update frequency and who may change rates | Accountant |
| D-07 | Whether tentative (unconfirmed) reservations consume inventory | GM |
| D-08 | Whether overbooking by room type is ever allowed (default: not allowed) | GM |
| D-09 | Which services (restaurant, spa, laundry, minibar) are enabled | GM |
| D-10 | Hosting model (cloud, local, hybrid), RPO/RTO | Owner, SYSADMIN |
| D-11 | Notification channels and providers | GM |
| D-12 | Whether the guest portal and online payment are needed and when | Owner |
| D-13 | Inventory valuation method (proposed: weighted average cost) | Accountant |
| D-14 | Whether housekeeping inspection is mandatory before a room becomes sellable | GM, HKSUP |
| D-15 | Treatment of complimentary and house-use rooms in occupancy and ADR | GM, Accountant |

# 6. Functional Requirements

## 6.0 Structure and Summary

Each module subsection contains: a module profile (ID and name, business purpose, actors and authorised roles, priority, preconditions, main and alternative workflows, business rules, validation rules, exception handling, data inputs and outputs, acceptance criteria reference) and a table of uniquely identified functional requirements. Each requirement describes one testable behaviour and references its business rules, dependencies and acceptance test. Acceptance tests numbered below 100 are specified in Given-When-Then form in Section 16; tests numbered 101 and above are planned tests derived directly from the requirement text and detailed in the test plan.

| Section | Module ID | Module | Must | Should | Could | Total |
| --- | --- | --- | --- | --- | --- | --- |
| 6.1 | DASH | Dashboard | 9 | 5 | 0 | 14 |
| 6.2 | ROOM | Room and Room Type Management | 15 | 7 | 0 | 22 |
| 6.3 | RES | Reservation Management | 23 | 6 | 1 | 30 |
| 6.4 | GUEST | Guest Management | 9 | 3 | 2 | 14 |
| 6.5 | FO | Check-in and Check-out | 16 | 5 | 0 | 21 |
| 6.6 | BILL | Billing, Invoices and Payments | 23 | 4 | 0 | 27 |
| 6.7 | HK | Housekeeping | 3 | 9 | 1 | 13 |
| 6.8 | MNT | Maintenance Management | 2 | 9 | 2 | 13 |
| 6.9 | SVC | Additional Services and Restaurant Charges | 1 | 7 | 2 | 10 |
| 6.10 | INV | Inventory and Purchasing | 0 | 12 | 1 | 13 |
| 6.11 | EXP | Expense Management | 0 | 8 | 0 | 8 |
| 6.12 | STAFF | Staff and Employee Management | 1 | 6 | 2 | 9 |
| 6.13 | USER | User and Role Management | 15 | 1 | 0 | 16 |
| 6.14 | RPT | Reporting and Analytics | 16 | 7 | 2 | 25 |
| 6.15 | NOTIF | Notifications | 1 | 9 | 2 | 12 |
| 6.16 | PORTAL | Guest Portal and Online Booking (Optional) | 0 | 0 | 11 | 11 |
| 6.17 | CFG | System Configuration | 11 | 4 | 0 | 15 |
| 6.18 | AUD | Audit Trail | 12 | 0 | 0 | 12 |
|  |  | Total | 157 | 102 | 26 | 285 |

## 6.1 Module DASH: Dashboard

| Element | Description |
| --- | --- |
| Module ID and name | DASH — Dashboard |
| Business purpose | Give each role an at-a-glance, real-time view of hotel operations and performance, with drill-down to source lists. |
| Actors and authorised roles | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF, AUDITOR (each sees role-relevant widgets) |
| Priority | Must Have (core indicators); Should Have (trends, charts) |
| Business objectives | BO-02, BO-06 |
| Preconditions | User signed in with dashboard permission; business date set. |
| Main workflow | (1) User opens Dashboard; the system shows role-specific widgets for the current business date. (2) User changes the date or period filter. (3) System recalculates indicators server-side and shows the calculation time. (4) User clicks an indicator to open the underlying filtered list. |
| Alternative workflows | A1 No data for period: widgets show zero with “No activity” message; A2 Period spans multiple months: trend charts aggregate by day or week automatically |
| Business rules | BR-015, BR-019, BR-025, BR-042 |
| Validation rules | Period end ≥ start; maximum period 24 months for trends; Only indicators permitted by the user’s role are returned |
| Exception handling | Calculation timeout: widget shows “Temporarily unavailable” with retry; other widgets load independently |
| Data inputs | Business date, period, property (future) |
| Data outputs | Indicators, charts, lists with drill-down |
| Acceptance criteria | Section 16.1: AT-DASH-01, AT-DASH-02, AT-DASH-03, AT-DASH-04 |

Status dimensions (used throughout the system and never merged into one field):

| Dimension | Values | Changed by |
| --- | --- | --- |
| Room inventory status | Active, Out of Service (OOS — sellable with caution), Out of Order (OOO — not sellable, excluded from inventory), Inactive (permanently withdrawn) | ROOM, MNT |
| Housekeeping status | Dirty, Cleaning in Progress, Clean, Inspected, (Do Not Disturb flag; Refused Service flag) | HK, FO (check-out sets Dirty) |
| Physical occupancy | Vacant, Occupied | FO only (check-in, check-out, room move) |
| Reservation status | Tentative, Confirmed, Guaranteed, Checked-in, Checked-out, Cancelled, No-show | RES, FO |

Dashboard indicator definitions (for the selected business date unless stated):

| Indicator | Definition |
| --- | --- |
| Total rooms | Rooms with inventory status ≠ Inactive |
| Out of order rooms | Rooms with an OOO block covering the night of the business date |
| Available rooms (sellable inventory) | Total rooms − OOO rooms |
| Occupied rooms | Rooms with occupancy = Occupied (in-house stays) |
| Reserved rooms (arriving) | Count of reservation room lines with arrival = business date and status Confirmed/Guaranteed (assigned or unassigned) |
| Vacant rooms remaining to sell tonight | Available rooms − occupied rooms staying tonight − arriving room lines not yet checked in |
| Dirty rooms | Rooms with housekeeping status Dirty or Cleaning in Progress |
| Rooms under maintenance | Rooms with OOO or OOS blocks covering today, plus rooms with open high-priority work orders |
| Arrivals / departures today | Room lines with arrival / departure = business date, split expected vs completed |
| Current occupancy rate (%) | Occupied rooms tonight ÷ available rooms tonight × 100 (complimentary/house use per D-15) |
| Revenue summary | Room revenue, service revenue and total revenue posted in the period (net of discounts, excluding taxes), per Section 12.2 — not payments |
| Payments collected | Payments received in the period by method and currency (base-currency equivalent) |
| Outstanding guest balances | Σ open in-house folio balances + Σ accounts-receivable balances, as of now |
| Booking trends | Reservations created per day/week (pickup) and room nights booked for future dates |
| Revenue trends | Posted room and service revenue per day for the period |
| Housekeeping summary | Tasks by status today (pending, in progress, completed, inspected), rooms Dirty |

Functional requirements — DASH

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-DASH-001 | The system shall display role-specific dashboard widgets based on the user’s permissions. | Must Have | — | FR-USER-008 | AT-DASH-03 |
| FR-DASH-002 | The system shall display total rooms, available rooms, occupied rooms, out-of-order rooms and rooms reserved for arrival for the selected business date using the definitions in Section 6.1. | Must Have | BR-019 | FR-ROOM-001 | AT-DASH-01 |
| FR-DASH-003 | The system shall display counts of rooms by housekeeping status (Dirty, Cleaning in Progress, Clean, Inspected). | Must Have | BR-018 | FR-HK-001 | AT-DASH-03 |
| FR-DASH-004 | The system shall display expected and completed arrivals and departures for the business date with links to the arrival and departure lists. | Must Have | — | FR-FO-001 | AT-DASH-101 |
| FR-DASH-005 | The system shall calculate and display the occupancy rate for the business date as occupied rooms ÷ available rooms × 100, rounded to one decimal place. | Must Have | BR-042 | FR-RPT-001 | AT-DASH-01 |
| FR-DASH-006 | The system shall display posted room revenue, service revenue and total revenue for a selected period, labelled as posted net revenue excluding taxes. | Must Have | BR-013 | FR-BILL-001 | AT-DASH-02 |
| FR-DASH-007 | The system shall display payments collected for a selected period by payment method and currency, separately from revenue. | Must Have | BR-021 | FR-BILL-010 | AT-DASH-02 |
| FR-DASH-008 | The system shall display total outstanding in-house folio balances and accounts-receivable balances as of the current time. | Must Have | BR-015 | FR-BILL-018 | AT-DASH-102 |
| FR-DASH-009 | The system shall display booking-trend charts (reservations created and room nights on the books) for a selected period. | Should Have | — | FR-RES-001 | AT-DASH-103 |
| FR-DASH-010 | The system shall display daily revenue-trend charts for a selected period. | Should Have | — | FR-RPT-009 | AT-DASH-104 |
| FR-DASH-011 | The system shall display housekeeping task counts by status for the business date. | Should Have | — | FR-HK-003 | AT-DASH-105 |
| FR-DASH-012 | The system shall provide date and period filters (today, yesterday, this week, this month, custom range) applied to all period-based widgets. | Must Have | BR-025 | — | AT-DASH-04 |
| FR-DASH-013 | The system shall allow the user to click an indicator to open the underlying filtered list. | Should Have | — | — | AT-DASH-106 |
| FR-DASH-014 | The system shall show the time at which dashboard values were calculated and refresh them automatically at a configurable interval (proposed 5 minutes). | Should Have | — | NFR-PERF-003 | AT-DASH-107 |

## 6.2 Module ROOM: Room and Room Type Management

| Element | Description |
| --- | --- |
| Module ID and name | ROOM — Room and Room Type Management |
| Business purpose | Maintain the hotel’s physical room inventory, room types, rates and availability so that rooms can be sold, assigned and reported accurately. |
| Actors and authorised roles | GM (create/edit), FOM, RECEPT, RESV (view), HKSUP (housekeeping status), MAINT (blocks via MNT), OWNER (rate approval) |
| Priority | Must Have |
| Business objectives | BO-01, BO-02, BO-06 |
| Preconditions | User has room or rate management permission. |
| Main workflow | (1) Manager creates a room type with capacity, beds, amenities and standard rate. (2) Manager creates rooms, assigning number, type, floor and building. (3) Manager defines rate plans with weekend, seasonal and special-date rates. (4) Staff search availability for a date range and view room status and history. |
| Alternative workflows | A1 Copy an existing room type or rate plan as a template; A2 Bulk-create rooms for a floor (e.g., 201–220) |
| Business rules | BR-001, BR-005, BR-010, BR-011, BR-019, BR-045 |
| Validation rules | Room number unique per property (BR-001); Capacity values positive integers; max occupancy ≥ max adults; Rates ≥ 0 with currency; season dates non-overlapping per plan and room type (BR-011); Room type cannot be deactivated while active rooms or future reservations reference it |
| Exception handling | Deactivating a room with future assignments: blocked with list of reservations to reassign; Rate overlap: save rejected with conflicting period identified |
| Data inputs | Room type data, room data, rates, blocks |
| Data outputs | Room lists, availability grid, room history, rate tables |
| Acceptance criteria | Section 16.2: AT-ROOM-01, AT-ROOM-02, AT-ROOM-03, AT-ROOM-04, AT-ROOM-05, AT-ROOM-06 |

Availability calculation for a requested date range [arrival, departure) — evaluated by the backend for every night n in the range:

- Room-type availability avail(t, n) = sellable(t, n) − committed(t, n) where sellable(t, n) = rooms of type t with inventory status Active or OOS (OOS configurable) and no OOO block covering n, and no room block (house use/hold) covering n; committed(t, n) = Σ room lines of type t with status Confirmed, Guaranteed or Checked-in (and Tentative if D-07) whose stay includes night n (assigned or not yet assigned to a specific room) + group block rooms not yet picked up before their release date.

- The type is available for the request if min over n of avail(t, n) ≥ rooms requested (no overbooking unless BR-045 enabled).

- Specific-room availability: room r is available if it is not OOO on any night in the range and has no active assignment overlapping the range (BR-003).

- The system maintains a room_type_inventory row per room type per night (sellable, committed) updated transactionally (Section 10.8) so that checks are fast and lockable.

Illustrative example: Deluxe type has 10 rooms; on 10 Nov one is OOO; 7 Deluxe room lines are booked for the night of 10 Nov (5 assigned, 2 unassigned). avail(Deluxe, 10 Nov) = 9 − 7 = 2.

Functional requirements — ROOM

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-ROOM-001 | The system shall allow authorised users to create, update, view and deactivate room types with code, names (English/Khmer), description and category. | Must Have | — | — | AT-ROOM-101 |
| FR-ROOM-002 | The system shall record for each room type the maximum adults, maximum children, maximum occupancy and maximum extra beds. | Must Have | BR-005 | — | AT-ROOM-102 |
| FR-ROOM-003 | The system shall record bed configurations (bed type and quantity) for each room type. | Must Have | — | — | AT-ROOM-103 |
| FR-ROOM-004 | The system shall maintain a configurable amenity list and allow amenities to be assigned to room types and overridden per room. | Should Have | — | — | AT-ROOM-104 |
| FR-ROOM-005 | The system shall allow authorised users to create, update, view and deactivate individual rooms with room number, room type, floor, building, view/features and notes. | Must Have | BR-001 | FR-ROOM-001 | AT-ROOM-01 |
| FR-ROOM-006 | The system shall reject a room number that already exists in the same property. | Must Have | BR-001 | — | AT-ROOM-01 |
| FR-ROOM-007 | The system shall maintain buildings and floors for the property and require each room to reference one floor. | Should Have | — | — | AT-ROOM-105 |
| FR-ROOM-008 | The system shall allow rate plans (e.g., Standard, Breakfast Included, Corporate, Long Stay) to be defined with currency, meal inclusion, cancellation policy and deposit policy. | Must Have | BR-010 | FR-CFG-009 | AT-ROOM-106 |
| FR-ROOM-009 | The system shall store a standard nightly rate per rate plan and room type. | Must Have | BR-010 | — | AT-ROOM-02 |
| FR-ROOM-010 | The system shall store weekend rates for configurable weekend days per rate plan and room type. | Should Have | BR-010 | — | AT-ROOM-02 |
| FR-ROOM-011 | The system shall store seasonal rates for date ranges and reject overlapping seasons for the same rate plan and room type. | Should Have | BR-011 | — | AT-ROOM-02, AT-ROOM-03 |
| FR-ROOM-012 | The system shall store special-date rates (e.g., holidays, events) that take precedence over seasonal and weekend rates. | Should Have | BR-010 | — | AT-ROOM-02 |
| FR-ROOM-013 | The system shall store extra-person charges per night for adults and children above the base occupancy. | Must Have | BR-005 | — | AT-ROOM-107 |
| FR-ROOM-014 | The system shall calculate the nightly rate for a given room type, rate plan, date and occupancy using the precedence in BR-010. | Must Have | BR-010 | FR-ROOM-009 | AT-ROOM-02 |
| FR-ROOM-015 | The system shall calculate room-type availability for a date range using the method in Section 6.2. | Must Have | BR-004, BR-045 | — | AT-ROOM-04 |
| FR-ROOM-016 | The system shall calculate specific-room availability for a date range, excluding rooms with overlapping assignments or OOO blocks. | Must Have | BR-003, BR-019 | — | AT-ROOM-05 |
| FR-ROOM-017 | The system shall allow authorised users to block rooms for house use or holds for a date range with a reason, removing them from sellable inventory. | Should Have | BR-019 | — | AT-ROOM-108 |
| FR-ROOM-018 | The system shall display each room’s current inventory status, housekeeping status and occupancy status as separate fields. | Must Have | BR-028 | — | AT-ROOM-06 |
| FR-ROOM-019 | The system shall display a room history showing stays, room moves, housekeeping tasks, maintenance work orders and status changes. | Should Have | — | FR-AUD-002 | AT-ROOM-109 |
| FR-ROOM-020 | The system shall search and filter rooms by number, type, floor, building, inventory status, housekeeping status, occupancy and features. | Must Have | — | — | AT-ROOM-110 |
| FR-ROOM-021 | The system shall prevent deactivation of a room type or room that has future reservations or assignments and list the affected reservations. | Must Have | — | — | AT-ROOM-111 |
| FR-ROOM-022 | The system shall display a room-status board showing all rooms with colour-coded statuses and text labels. | Must Have | — | FR-HK-001 | AT-ROOM-06 |

## 6.3 Module RES: Reservation Management

| Element | Description |
| --- | --- |
| Module ID and name | RES — Reservation Management |
| Business purpose | Create and manage individual, group and walk-in reservations with accurate availability, pricing, deposits and policies, preventing conflicting bookings. |
| Actors and authorised roles | RECEPT, RESV, FOM, GM; GUEST via PORTAL |
| Priority | Must Have |
| Business objectives | BO-01, BO-04 |
| Preconditions | User has reservation permission; rate plans and policies configured. |
| Main workflow | (1) User searches availability for dates, occupancy and room type. (2) User selects room type(s) and rate plan; system shows nightly prices and total estimate. (3) User selects or creates the guest profile. (4) User optionally assigns a specific room. (5) User records deposit (if required) and confirms. (6) System saves in one transaction after re-checking availability, generates booking reference, and sends/prints confirmation. |
| Alternative workflows | A1 Group reservation with multiple room lines and optional group block; A2 Tentative reservation with option date; A3 Walk-in: arrival today, immediate check-in (Module 5); A4 Modification of dates/room/occupancy with re-pricing; A5 Cancellation with policy fee; A6 No-show processing at night audit |
| Business rules | BR-002 to BR-012, BR-031, BR-040, BR-042, BR-045, BR-046 |
| Validation rules | Dates per BR-002; Occupancy per BR-005; At least one room line; guest name and contact required; Discount within limit (BR-012); Deposit amount ≥ 0 and per policy |
| Exception handling | Availability lost during save (concurrent booking): 409 with alternatives; Assigned room no longer eligible: assignment removed, reservation kept at room-type level with warning; Notification sending failure: reservation saved; failure logged and retried |
| Data inputs | Dates, occupancy, room types, rate plan, guest, deposit, notes |
| Data outputs | Reservation with booking reference, nightly rates, totals, confirmation document |
| Acceptance criteria | Section 16.3: AT-RES-01, AT-RES-02, AT-RES-03, AT-RES-04, AT-RES-05, AT-RES-06, AT-RES-07, AT-RES-08, AT-RES-09 |

Reservation statuses: Tentative → Confirmed → (Guaranteed, if deposit/guarantee received) → Checked-in → Checked-out; Tentative/Confirmed/Guaranteed → Cancelled; Confirmed/Guaranteed → No-show.

Preventing two users from reserving the same room for overlapping dates (BR-003, BR-004):

- Specific rooms — table room_assignments has an exclusion constraint EXCLUDE USING gist (room_id WITH =, stay_range WITH &&) WHERE (active), where stay_range = daterange(arrival, departure, '[)'). Two transactions inserting overlapping assignments for the same room cannot both commit; the second receives a constraint violation, which the API returns as 409 ROOM_CONFLICT.

- Room-type inventory — the save transaction locks the room_type_inventory rows for each night in a deterministic order (SELECT … FOR UPDATE ORDER BY room_type_id, night), checks committed + requested ≤ sellable (+ overbooking limit), increments committed, and inserts the reservation lines. Concurrent requests for the same nights are serialised; a CHECK constraint committed ≤ sellable + overbook_limit provides a final guard.

- Idempotency — create/confirm requests carry an Idempotency-Key; a retried request returns the original reservation rather than creating a duplicate.

- Frontend checks are advisory only; the backend result is authoritative.

Figure 2. Module RES: Reservation Management

Functional requirements — RES

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-RES-001 | The system shall search availability by arrival date, departure date, adults, children and optional room type and rate plan, returning available room types with nightly and total prices. | Must Have | BR-004, BR-010 | FR-ROOM-015 | AT-RES-101 |
| FR-RES-002 | The system shall create an individual reservation with one or more room lines, each with room type, rate plan, occupancy and nightly rates. | Must Have | BR-002, BR-005 | — | AT-RES-102 |
| FR-RES-003 | The system shall create a walk-in reservation with arrival on the current business date for immediate check-in. | Must Have | BR-002 | FR-FO-006 | AT-RES-103 |
| FR-RES-004 | The system shall create a group reservation with a master record, group name, contact, multiple room lines and a billing arrangement (individual, master, split). | Should Have | BR-031 | — | AT-RES-104 |
| FR-RES-005 | The system shall support group blocks that hold a number of rooms per type and night until a release date, after which unpicked rooms are released automatically. | Could Have | BR-031 | — | AT-RES-105 |
| FR-RES-006 | The system shall allow a reservation room line to be booked by room type without a specific room assigned. | Must Have | — | — | AT-RES-04 |
| FR-RES-007 | The system shall allow assignment of a specific eligible room to a room line and reject assignments that conflict with another active assignment. | Must Have | BR-003 | FR-ROOM-016 | AT-RES-02, AT-RES-03 |
| FR-RES-008 | The system shall generate a unique, non-sequential-guessable booking reference for each reservation (e.g., 8 alphanumeric characters excluding ambiguous characters). | Must Have | — | — | AT-RES-106 |
| FR-RES-009 | The system shall link each reservation to a primary guest profile and allow additional guests to be recorded per room line. | Must Have | — | FR-GUEST-001 | AT-RES-107 |
| FR-RES-010 | The system shall record arrival and departure dates and expected arrival time. | Must Have | BR-002 | — | AT-RES-09 |
| FR-RES-011 | The system shall record adult and child counts per room line and validate them against room-type capacity. | Must Have | BR-005 | — | AT-RES-108 |
| FR-RES-012 | The system shall calculate the estimated reservation cost per night and in total, including extra-person charges, discounts, service charges and taxes, labelled as an estimate. | Must Have | BR-010, BR-013 | FR-BILL-005 | AT-RES-109 |
| FR-RES-013 | The system shall apply discounts within the user’s limit and create an approval request for discounts above the limit. | Must Have | BR-012 | FR-USER-011 | AT-RES-06 |
| FR-RES-014 | The system shall record deposits received against a reservation as payments with method, currency and reference, and issue a deposit receipt. | Must Have | BR-008, BR-021 | FR-BILL-010 | AT-RES-110 |
| FR-RES-015 | The system shall confirm a reservation only after re-validating availability inside the save transaction. | Must Have | BR-004 | — | AT-RES-01, AT-RES-04 |
| FR-RES-016 | The system shall prevent two users from successfully reserving inventory or a specific room for overlapping nights beyond availability, using database locking and constraints as described in Section 6.3. | Must Have | BR-003, BR-004, BR-045 | — | AT-RES-01, AT-RES-02 |
| FR-RES-017 | The system shall require an idempotency key for create and confirm requests and return the original result for duplicate requests. | Must Have | — | NFR-REL-004 | AT-RES-05 |
| FR-RES-018 | The system shall allow modification of dates, room types, rooms, occupancy, rate plan and guest details, re-validating availability and re-pricing according to BR-006. | Must Have | BR-006 | — | AT-RES-111 |
| FR-RES-019 | The system shall record every reservation status change and modification with user, time and before/after values. | Must Have | BR-038 | FR-AUD-002 | AT-RES-112 |
| FR-RES-020 | The system shall cancel a reservation with a mandatory reason, release its inventory immediately and calculate any cancellation fee from the attached policy. | Must Have | BR-007 | — | AT-RES-07 |
| FR-RES-021 | The system shall apply a calculated cancellation or no-show fee to the reservation’s deposit or as a charge only after confirmation by an authorised user. | Should Have | BR-007, BR-008, BR-009 | FR-BILL-003 | AT-RES-07 |
| FR-RES-022 | The system shall mark unarrived Confirmed or Guaranteed reservations as No-show during night audit and release remaining nights. | Must Have | BR-009 | FR-BILL-016 | AT-RES-08 |
| FR-RES-023 | The system shall record early-arrival and late-departure requests on a reservation for later processing at check-in/check-out. | Should Have | BR-030 | FR-FO-007 | AT-RES-113 |
| FR-RES-024 | The system shall support tentative reservations with an option date-time and cancel them automatically when the option expires. | Should Have | BR-046 | — | AT-RES-114 |
| FR-RES-025 | The system shall generate a booking confirmation document (PDF and printable) in English or Khmer showing reference, dates, rooms, rates, policies and deposit. | Must Have | — | FR-CFG-012 | AT-RES-115 |
| FR-RES-026 | The system shall provide a reservation calendar (timeline) showing rooms and room types against dates with reservations as bars. | Must Have | — | — | AT-RES-116 |
| FR-RES-027 | The system shall search reservations by booking reference, guest name, phone, email, dates, status, room type and group. | Must Have | — | — | AT-RES-117 |
| FR-RES-028 | The system shall support complimentary and house-use reservations with approval and reason. | Should Have | BR-042 | — | AT-RES-118 |
| FR-RES-029 | The system shall record the booking source (walk-in, phone, email, website, OTA, travel agent) and market segment for each reservation. | Should Have | — | FR-RPT-006 | AT-RES-119 |
| FR-RES-030 | The system shall prevent check-in, modification of past nights, or cancellation of reservations that are Checked-out, Cancelled or No-show, except through an authorised reinstatement. | Must Have | BR-006 | — | AT-RES-120 |

## 6.4 Module GUEST: Guest Management

| Element | Description |
| --- | --- |
| Module ID and name | GUEST — Guest Management |
| Business purpose | Maintain one accurate profile per guest with contact, identification, preferences and history, while protecting sensitive personal data. |
| Actors and authorised roles | RECEPT, RESV, FOM, GM (manage); ACCT, AUDITOR (view, masked); GUEST (own profile via portal) |
| Priority | Must Have |
| Business objectives | BO-04, BO-08 |
| Preconditions | User has guest permission. |
| Main workflow | (1) User searches existing guests by name, phone, email or ID. (2) If none, user creates a profile with required fields. (3) System checks duplicates and saves. (4) Profile shows reservations, stays, folios, preferences and notes. |
| Alternative workflows | A1 Merge duplicate profiles (authorised); A2 Company/travel-agent profile linked to guests and reservations |
| Business rules | BR-022, BR-043 |
| Validation rules | Required fields configurable (V-04); Phone stored in E.164 with Cambodian local display format; Email format; ID expiry ≥ check-in date when ID required |
| Exception handling | Duplicate detected: user links existing profile or overrides with reason (exact ID match requires authorised override) |
| Data inputs | Names (Latin/Khmer), nationality, contacts, address, ID details and scans, preferences, notes |
| Data outputs | Guest profile, history, masked ID displays |
| Acceptance criteria | Section 16.4: AT-GUEST-01, AT-GUEST-02, AT-GUEST-03, AT-GUEST-04 |

Functional requirements — GUEST

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-GUEST-001 | The system shall create guest profiles with title, first and last name (Latin and optional Khmer script), gender, date of birth, nationality, phone, email, address and preferred language. | Must Have | — | — | AT-GUEST-101 |
| FR-GUEST-002 | The system shall record guest identification documents (type, number, issuing country, expiry, scan) where required by configuration. | Must Have | BR-022 | FR-CFG-007 | AT-GUEST-102 |
| FR-GUEST-003 | The system shall encrypt identification numbers at rest and display them masked except to users with the ID-view permission. | Must Have | BR-022 | NFR-SEC-010 | AT-GUEST-01 |
| FR-GUEST-004 | The system shall record an audit entry each time a full identification number or document image is viewed or exported. | Must Have | BR-022 | FR-AUD-001 | AT-GUEST-02 |
| FR-GUEST-005 | The system shall search guests by name (partial, Latin or Khmer), phone, email, ID number (permission required), booking reference and company. | Must Have | — | — | AT-GUEST-103 |
| FR-GUEST-006 | The system shall check for possible duplicate guests on creation using ID number, phone, email and name + date of birth, and present matches before saving. | Must Have | BR-043 | — | AT-GUEST-03 |
| FR-GUEST-007 | The system shall allow a user to link a reservation to an existing guest instead of creating a new profile. | Must Have | BR-043 | — | AT-GUEST-03 |
| FR-GUEST-008 | The system shall allow authorised users to merge two guest profiles, moving reservations, stays and folios to the surviving profile and recording the merge. | Should Have | BR-043 | — | AT-GUEST-104 |
| FR-GUEST-009 | The system shall display guest history: reservations, completed stays, nights, total spend and last stay date. | Must Have | — | — | AT-GUEST-04 |
| FR-GUEST-010 | The system shall record guest preferences (e.g., room location, bed type, pillow, dietary) visible at reservation and check-in. | Should Have | — | — | AT-GUEST-105 |
| FR-GUEST-011 | The system shall record guest notes with author and timestamp, including internal flags such as VIP or restricted guest. | Should Have | — | — | AT-GUEST-106 |
| FR-GUEST-012 | The system shall allow profile updates with change history. | Must Have | BR-038 | — | AT-GUEST-107 |
| FR-GUEST-013 | The system shall maintain company and travel-agent profiles that can be linked to guests and reservations. | Could Have | — | — | AT-GUEST-108 |
| FR-GUEST-014 | The system shall support a guest’s request for profile anonymisation by authorised users, retaining financial records as required by retention rules (V-03, V-05). | Could Have | BR-022 | NFR-PRIV-004 | AT-GUEST-109 |

## 6.5 Module FO: Check-in and Check-out

| Element | Description |
| --- | --- |
| Module ID and name | FO — Check-in and Check-out |
| Business purpose | Process guest arrivals and departures accurately, controlling room eligibility, occupancy status, folios and final settlement. |
| Actors and authorised roles | RECEPT, FOM, GM; HKSUP (room readiness); ACCT (settlement review) |
| Priority | Must Have |
| Business objectives | BO-01, BO-02, BO-03, BO-04 |
| Preconditions | Business date open; user has front-office permission; cashier shift open for payment-taking users. |
| Main workflow | (1) Receptionist opens the arrival list and selects the reservation. (2) Verifies guest identity and records ID data. (3) Assigns or confirms an eligible room. (4) Collects deposit/guarantee per policy. (5) Confirms check-in: system records actual arrival time, sets room Occupied, creates folio, transfers deposits. (6) At departure, receptionist opens the folio, posts final charges, settles balance, issues invoice/receipt and checks out: room becomes Vacant–Dirty and a departure-cleaning task is created. |
| Alternative workflows | A1 Walk-in check-in; A2 Early check-in with charge or waiver; A3 Late check-out with charge or waiver; A4 Room move during stay; A5 Express/early departure (departure before booked date) with policy handling; A6 Balance transferred to company account (accounts receivable) |
| Business rules | BR-018, BR-026, BR-027, BR-028, BR-030, BR-032 |
| Validation rules | Check-in conditions BR-026; Check-out conditions BR-027; Actual times recorded by server clock |
| Exception handling | Assigned room becomes ineligible (dirty/OOO): system blocks check-in and suggests eligible rooms; Payment device failure: check-out remains pending; folio balance unchanged; Network interruption during check-in: idempotent retry completes or reports existing check-in |
| Data inputs | Reservation, guest ID data, room, payments |
| Data outputs | Check-in record, folio, room status updates, invoice, receipt, check-out record, housekeeping task |
| Acceptance criteria | Section 16.5: AT-FO-01, AT-FO-02, AT-FO-03, AT-FO-04, AT-FO-05, AT-FO-06 |

Room readiness and release flow (from check-out to sellable):

Figure 3. Module FO: Check-in and Check-out

A Vacant–Dirty room is never offered for same-day check-in. If inspection is mandatory (D-14), only Vacant–Inspected rooms are eligible; otherwise Vacant–Clean is sufficient.

Functional requirements — FO

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-FO-001 | The system shall display the arrival list for a selected date with reservation status, room assignment, room readiness, deposit status and special requests. | Must Have | — | FR-RES-027 | AT-FO-101 |
| FR-FO-002 | The system shall display the departure list for a selected date with room, folio balance and late check-out requests. | Must Have | — | — | AT-FO-102 |
| FR-FO-003 | The system shall verify at check-in that the reservation is Confirmed or Guaranteed and that the arrival date equals the business date, or apply early check-in rules. | Must Have | BR-026 | — | AT-FO-103 |
| FR-FO-004 | The system shall require the configured guest identification data to be recorded before completing check-in. | Must Have | BR-022, BR-026 | FR-GUEST-002 | AT-FO-104 |
| FR-FO-005 | The system shall allow only eligible rooms (correct type or approved upgrade, Active, not OOO, Vacant, Clean or Inspected per D-14, no conflicting assignment) to be assigned at check-in. | Must Have | BR-026, BR-018, BR-019 | FR-ROOM-016 | AT-FO-01, AT-FO-02 |
| FR-FO-006 | The system shall process a walk-in by creating the reservation, assigning an eligible room and checking in within one workflow. | Must Have | BR-026 | FR-RES-003 | AT-FO-105 |
| FR-FO-007 | The system shall apply the early check-in policy (charge or waiver with permission) when check-in occurs before the standard check-in time. | Should Have | BR-030 | FR-CFG-008 | AT-FO-106 |
| FR-FO-008 | The system shall record the actual check-in timestamp and the user who performed it. | Must Have | BR-025 | — | AT-FO-03 |
| FR-FO-009 | The system shall set the room occupancy to Occupied and the reservation status to Checked-in in the same transaction as the check-in record. | Must Have | BR-028 | — | AT-FO-03 |
| FR-FO-010 | The system shall create a guest folio at check-in and transfer reservation deposits to it. | Must Have | BR-008 | FR-BILL-001 | AT-FO-03 |
| FR-FO-011 | The system shall check deposit/guarantee requirements at check-in and allow authorised override with reason. | Should Have | BR-026 | — | AT-FO-107 |
| FR-FO-012 | The system shall print or display a guest registration card in English or Khmer for signature. | Should Have | — | FR-CFG-012 | AT-FO-108 |
| FR-FO-013 | The system shall support room moves for in-house guests to eligible rooms, recording time and reason and setting the previous room Vacant–Dirty. | Must Have | BR-032 | FR-HK-002 | AT-FO-109 |
| FR-FO-014 | The system shall apply the late check-out policy (charge or waiver with permission) when check-out occurs after the standard time. | Should Have | BR-030 | — | AT-FO-06 |
| FR-FO-015 | The system shall calculate the final bill at check-out, including any room nights not yet posted by night audit, early-departure policy effects and late check-out charges. | Must Have | BR-015, BR-029 | FR-BILL-005 | AT-FO-110 |
| FR-FO-016 | The system shall prevent completion of check-out while the folio balance is not zero, unless the balance is transferred to an approved accounts-receivable account by an authorised user. | Must Have | BR-027 | FR-BILL-020 | AT-FO-04 |
| FR-FO-017 | The system shall record the actual check-out timestamp and user, set the reservation to Checked-out, set the room to Vacant and housekeeping status to Dirty in one transaction. | Must Have | BR-027, BR-028, BR-018 | — | AT-FO-05 |
| FR-FO-018 | The system shall create a departure-cleaning task automatically on check-out. | Must Have | BR-018 | FR-HK-002 | AT-FO-05 |
| FR-FO-019 | The system shall not mark a checked-out room as available for same-day sale until housekeeping completes the readiness flow. | Must Have | BR-018 | FR-HK-007 | AT-FO-05 |
| FR-FO-020 | The system shall allow an authorised user to undo a check-in or check-out performed in error within a configurable window (proposed 30 minutes) if no subsequent dependent transactions exist, recording the reason. | Should Have | BR-024 | — | AT-FO-111 |
| FR-FO-021 | The system shall be idempotent for check-in and check-out requests so that a retried request does not duplicate records. | Must Have | — | NFR-REL-004 | AT-FO-112 |

## 6.6 Module BILL: Billing, Invoices and Payments

| Element | Description |
| --- | --- |
| Module ID and name | BILL — Billing, Invoices and Payments |
| Business purpose | Record every guest charge, discount, tax, payment, refund and correction in traceable records, produce invoices and receipts, and reconcile cash and payments by shift and day. |
| Actors and authorised roles | RECEPT, FOM, ACCT, GM, OWNER (approvals), SVCSTAFF (postings via SVC), AUDITOR (view) |
| Priority | Must Have |
| Business objectives | BO-03, BO-08, BO-09 |
| Preconditions | Business date open; cashier shift open for users taking payments; taxes, service charges, payment methods and currencies configured. |
| Main workflow | (1) Folio created at check-in (or for non-resident/company accounts). (2) Night audit posts room charges nightly; services post charges. (3) Payments recorded in any enabled method and currency; receipts issued. (4) At check-out, invoice issued from the folio; balance settled. (5) Shift closed and reconciled; daily cash summary produced. |
| Alternative workflows | A1 Split folio (e.g., room to company, extras to guest); A2 Interim invoice for long stays; A3 Payment by company (accounts receivable) after departure; A4 Refund of overpayment or deposit with approval; A5 Void of a charge before invoicing; credit note after invoicing |
| Business rules | BR-008, BR-012 to BR-017, BR-020, BR-021, BR-024, BR-027, BR-029, BR-037, BR-041 |
| Validation rules | Amounts positive decimal with currency precision; Payment currency enabled; exchange rate exists for non-base currency; Refund ≤ net paid (BR-016); Discount within limit; Void allowed only before invoicing and with permission |
| Exception handling | Gateway/terminal timeout: payment recorded as Pending until confirmed; never duplicated (idempotency); Missing exchange rate: payment in that currency blocked; Failure during payment posting: transaction rolled back; nothing partially saved |
| Data inputs | Charges, discounts, payments, refunds, adjustments, exchange rates |
| Data outputs | Folios, invoices, receipts, credit notes, shift and daily reports |
| Acceptance criteria | Section 16.6: AT-BILL-01, AT-BILL-02, AT-BILL-03, AT-BILL-04, AT-BILL-05, AT-BILL-06, AT-BILL-07, AT-BILL-08, AT-BILL-09 |

Financial record model (A-13): a reservation is a booking (not revenue); a folio charge is revenue posted for a service delivered; an invoice is a numbered document issued to a payer summarising charges; a payment is money received; a refund is money returned. Each is a separate record type, linked but never merged.

Calculation rules (per folio; all amounts in base currency unless stated):

| Item | Rule |
| --- | --- |
| Room charge (per night) | Nightly rate stored on the reservation for that night (BR-010) + extra-person charges − room discount for that night |
| Service charges (other services) | Σ (quantity × unit price − line discount) for posted service lines |
| Discounts | Per line: percentage × gross line amount or fixed amount, rounded to minor unit; never below zero (BR-012) |
| Taxes and service charge | For each line and each applicable configured tax/service-charge definition in calculation order: exclusive: round(base × rate), where base = net line amount (plus earlier definitions if configured as compounding); inclusive: tax portion = round(gross − gross ÷ (1 + rate)) (BR-013) |
| Invoice total | Σ net line amounts + Σ tax and service-charge amounts |
| Deposits applied | Σ deposits transferred from the reservation to the folio |
| Payments received | Σ payments allocated to the folio (base-currency equivalents) |
| Refunds | Σ refunds paid from the folio |
| Outstanding balance | Invoice/folio total − deposits applied − payments received + refunds paid ± approved adjustments (BR-015) |

Illustrative example (rates, tax and exchange rate are illustrative, not real Cambodian values — V-01, V-06): 2 nights × 60.00 = 120.00; 10 % room discount −12.00 → 108.00; extra person 2 × 10.00 = 20.00; laundry 15.00. Net = 143.00. Illustrative service charge 10 % = 14.30; illustrative tax 10 % on (net + service charge) = 15.73. Total 173.03. Deposit applied 50.00; card payment 100.00 → outstanding 23.03 USD. Settled in KHR at an illustrative rate of 4,100 KHR/USD: 23.03 × 4,100 = 94,423 KHR; cash rounding to 100 riel → 94,400 KHR tendered, rounding difference −23 KHR (−0.0056 USD → recorded as a −0.01 USD rounding line). The payment record stores currency KHR, amount 94,400, rate 4,100, base equivalent 23.02, and the rounding line 0.01 closes the balance.

Mixed-currency rules (BR-021): charges are always in base currency; payments store tendered currency, amount, rate and base equivalent; change given in either currency is recorded; reports show both tendered totals per currency and base equivalents.

Functional requirements — BILL

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-BILL-001 | The system shall maintain a guest folio per stay (and optional additional folios for split billing) listing all charges, taxes, discounts, payments, refunds and adjustments with running balance. | Must Have | BR-015 | FR-FO-010 | AT-BILL-101 |
| FR-BILL-002 | The system shall post room charges per night through night audit with the stored nightly rate, extra-person charges and room discounts. | Must Have | BR-010, BR-029 | FR-BILL-016 | AT-BILL-01 |
| FR-BILL-003 | The system shall allow authorised users to post additional charges (service code, quantity, unit price, description) to a folio. | Must Have | BR-036 | FR-SVC-006 | AT-BILL-01 |
| FR-BILL-004 | The system shall apply discounts to charge lines within the user’s limit and route larger discounts for approval. | Must Have | BR-012, BR-037 | FR-USER-011 | AT-BILL-01 |
| FR-BILL-005 | The system shall calculate taxes and service charges per line using the configured definitions, calculation order and rounding, and store the definition version and amounts on each line. | Must Have | BR-013 | FR-CFG-005 | AT-BILL-01 |
| FR-BILL-006 | The system shall transfer reservation deposits to the folio at check-in as payment allocations. | Must Have | BR-008 | — | AT-BILL-102 |
| FR-BILL-007 | The system shall record partial payments and multiple payments against a folio or invoice until the balance is zero. | Must Have | BR-014 | — | AT-BILL-103 |
| FR-BILL-008 | The system shall support configurable payment methods (cash, bank transfer, card via terminal reference, mobile wallet/QR reference, company account) with required reference fields per method. | Must Have | BR-020 | FR-CFG-006 | AT-BILL-104 |
| FR-BILL-009 | The system shall record card payments only by terminal/gateway reference, last four digits and approval code, never storing full card numbers or security codes. | Must Have | A-12 | NFR-SEC-012 | AT-BILL-04 |
| FR-BILL-010 | The system shall record for each payment the tendered currency and amount, exchange rate used, base-currency equivalent, method, reference, cashier, shift and timestamp. | Must Have | BR-021 | FR-CFG-004 | AT-BILL-02 |
| FR-BILL-011 | The system shall apply configurable cash rounding for KHR payments and record any rounding difference as a separate line. | Should Have | BR-021 | — | AT-BILL-02 |
| FR-BILL-012 | The system shall issue a numbered payment receipt for every payment, printable and exportable to PDF in English or Khmer. | Must Have | BR-017 | FR-CFG-012 | AT-BILL-105 |
| FR-BILL-013 | The system shall issue numbered invoices from a folio (final or interim) showing hotel and payer details, line items, taxes, totals, payments and balance, in English and/or Khmer. | Must Have | BR-017 | — | AT-BILL-01 |
| FR-BILL-014 | The system shall allow a charge to be voided before the folio is invoiced by a user with void permission, with mandatory reason, keeping the voided line visible. | Must Have | BR-024 | — | AT-BILL-05 |
| FR-BILL-015 | The system shall correct invoiced charges only through credit notes or adjustment entries linked to the original, with reason and approval. | Must Have | BR-024, BR-037 | — | AT-BILL-06 |
| FR-BILL-016 | The system shall run night audit once per business date: post room charges for in-house guests, process no-shows, flag open shifts and unbalanced folios, and advance the business date; re-running for the same date posts nothing twice. | Must Have | BR-029, BR-009 | FR-RES-022 | AT-BILL-08 |
| FR-BILL-017 | The system shall process refunds with reason, method and reference after approval by a different authorised user, limited to the net amount paid. | Must Have | BR-016, BR-037 | — | AT-BILL-07 |
| FR-BILL-018 | The system shall calculate the outstanding balance of each folio, invoice and guest from transactions, never from an editable field. | Must Have | BR-015 | — | AT-BILL-01 |
| FR-BILL-019 | The system shall reverse an erroneous payment through an approved reversal record linked to the original, restoring the balance, without deleting the original. | Must Have | BR-024 | — | AT-BILL-106 |
| FR-BILL-020 | The system shall transfer a folio balance to a company or accounts-receivable account with authorisation, and track its later settlement. | Should Have | BR-027 | — | AT-BILL-107 |
| FR-BILL-021 | The system shall require an idempotency key for payment, refund and reversal requests and prevent duplicate postings. | Must Have | — | NFR-REL-004 | AT-BILL-03 |
| FR-BILL-022 | The system shall open and close cashier shifts per user, recording opening float per currency, and computing expected cash per currency at closing. | Must Have | BR-041 | — | AT-BILL-09 |
| FR-BILL-023 | The system shall produce a shift report showing payments and refunds by method and currency, expected versus counted cash, and differences requiring approval above tolerance. | Must Have | BR-041 | FR-RPT-012 | AT-BILL-09 |
| FR-BILL-024 | The system shall produce a daily cash summary and payment reconciliation per business date, matching payments by method to folios and receipts. | Must Have | — | FR-RPT-011 | AT-BILL-108 |
| FR-BILL-025 | The system shall export invoices and receipts to PDF with embedded Khmer-capable fonts and support browser printing on A4 and, if configured, 80 mm receipt printers. | Must Have | — | NFR-CMP-005 | AT-BILL-109 |
| FR-BILL-026 | The system shall support split folios, allowing charges to be routed by category (e.g., room to company folio, extras to guest folio). | Should Have | — | — | AT-BILL-110 |
| FR-BILL-027 | The system shall prevent posting to folios of checked-out stays except by authorised late-charge posting with reason. | Should Have | BR-024 | — | AT-BILL-111 |

## 6.7 Module HK: Housekeeping

| Element | Description |
| --- | --- |
| Module ID and name | HK — Housekeeping |
| Business purpose | Manage room cleanliness and readiness from check-out to inspection, coordinate staff workloads and record damage and lost-and-found items. |
| Actors and authorised roles | HKSUP, HKSTAFF; FOM/RECEPT (view and priority requests); MAINT (via damage reports) |
| Priority | Must Have (room status); Should Have (tasks, inspection, lost and found) |
| Business objectives | BO-02, BO-05 |
| Preconditions | Rooms and housekeeping staff configured. |
| Main workflow | (1) System creates departure-cleaning tasks on check-out and stayover tasks daily. (2) Supervisor assigns tasks to staff. (3) Staff start and complete tasks on mobile/tablet. (4) Supervisor inspects and passes or fails. (5) Room becomes ready for sale. |
| Alternative workflows | A1 Guest refuses service or Do Not Disturb; A2 Damage found: report creates maintenance work order and optional guest charge request; A3 Lost item found: lost-and-found record |
| Business rules | BR-018, BR-028, BR-019 |
| Validation rules | Task completion only by assigned staff or supervisor; Inspection only by users with inspection permission |
| Exception handling | Room OOO during task: task cancelled with reason |
| Data inputs | Tasks, assignments, statuses, inspection results, damage and lost-and-found records |
| Data outputs | Room readiness, workload reports, history |
| Acceptance criteria | Section 16.7: AT-HK-01, AT-HK-02, AT-HK-03, AT-HK-04 |

Functional requirements — HK

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-HK-001 | The system shall maintain a housekeeping status for each room (Dirty, Cleaning in Progress, Clean, Inspected) independent of occupancy and inventory status. | Must Have | BR-028 | — | AT-HK-101 |
| FR-HK-002 | The system shall create departure-cleaning tasks automatically on check-out and room move. | Must Have | BR-018 | FR-FO-018 | AT-HK-01 |
| FR-HK-003 | The system shall generate daily stayover-cleaning tasks for occupied rooms according to a configurable schedule. | Should Have | — | — | AT-HK-102 |
| FR-HK-004 | The system shall allow supervisors to assign and reassign tasks to housekeeping staff. | Should Have | — | — | AT-HK-103 |
| FR-HK-005 | The system shall allow assigned staff to start, pause and complete tasks, recording timestamps. | Should Have | — | — | AT-HK-104 |
| FR-HK-006 | The system shall allow supervisors to inspect cleaned rooms and mark them Inspected or return them to Dirty with notes. | Should Have | BR-018 | — | AT-HK-02, AT-HK-03 |
| FR-HK-007 | The system shall make a vacant room eligible for check-in only when its housekeeping status is Clean (or Inspected if inspection is mandatory). | Must Have | BR-018 | FR-FO-005 | AT-HK-02 |
| FR-HK-008 | The system shall record Do Not Disturb and Refused Service flags on occupied rooms for the day. | Should Have | — | — | AT-HK-105 |
| FR-HK-009 | The system shall record room damage reports with description and photos, optionally creating a maintenance work order and a guest-charge request. | Should Have | — | FR-MNT-001 | AT-HK-04 |
| FR-HK-010 | The system shall record lost-and-found items with room, date, finder, description, storage location and return/disposal status. | Should Have | — | — | AT-HK-106 |
| FR-HK-011 | The system shall show housekeeping history per room and per staff member. | Should Have | — | — | AT-HK-107 |
| FR-HK-012 | The system shall display staff workload (assigned, completed, average duration) for the day. | Could Have | — | — | AT-HK-108 |
| FR-HK-013 | The system shall allow housekeeping tasks and statuses to be updated from mobile and tablet browsers. | Should Have | — | NFR-CMP-002 | AT-HK-109 |

## 6.8 Module MNT: Maintenance Management

| Element | Description |
| --- | --- |
| Module ID and name | MNT — Maintenance Management |
| Business purpose | Track maintenance issues and preventive work, control room blocking and record costs and parts. |
| Actors and authorised roles | MAINT, FOM, GM, HKSUP (report), RECEPT (report), INVOFF (parts) |
| Priority | Should Have |
| Business objectives | BO-05, BO-07 |
| Preconditions | Equipment and rooms configured; maintenance users assigned. |
| Main workflow | (1) Staff report an issue. (2) Work order created with priority. (3) Technician assigned and updates status. (4) If room unusable, authorised user sets OOO for dates. (5) Work completed and verified; block released; room goes to housekeeping. |
| Alternative workflows | A1 Preventive maintenance schedules generate work orders; A2 Parts issued from inventory; A3 External contractor cost recorded |
| Business rules | BR-019, BR-023 |
| Validation rules | OOO block requires reason, date range and permission; Cannot set OOO on an occupied room before a room move; Future assignments in the block range must be reassigned first |
| Exception handling | Block conflicts with reservations: list shown; save blocked until reassigned |
| Data inputs | Issues, work orders, blocks, parts, costs |
| Data outputs | Work orders, blocks, maintenance history and cost reports |
| Acceptance criteria | Section 16.8: AT-MNT-01, AT-MNT-02, AT-MNT-03 |

Effect of maintenance on availability: OOO blocks remove the room from sellable inventory for every night in the block (Section 6.2) and from the denominator of occupancy (Section 12.2). OOS marks a room as sellable with caution (e.g., minor issue); OOS rooms remain in inventory unless configured otherwise. Completing a work order does not automatically make the room sellable: the room returns to housekeeping (Dirty) for cleaning before release.

Functional requirements — MNT

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-MNT-001 | The system shall allow any staff user to report a maintenance issue with location (room or area), description, photos and suggested priority. | Should Have | — | — | AT-MNT-101 |
| FR-MNT-002 | The system shall create work orders with priority (Critical, High, Medium, Low), category, location and due date. | Should Have | — | — | AT-MNT-102 |
| FR-MNT-003 | The system shall allow assignment of work orders to maintenance staff or external contractors. | Should Have | — | — | AT-MNT-103 |
| FR-MNT-004 | The system shall track work order status (Open, Assigned, In Progress, On Hold, Completed, Verified, Cancelled) with timestamps. | Should Have | — | — | AT-MNT-104 |
| FR-MNT-005 | The system shall allow authorised users to place a room Out of Order or Out of Service for a date range with reason, linked to a work order. | Must Have | BR-019 | FR-ROOM-017 | AT-MNT-02 |
| FR-MNT-006 | The system shall prevent saving an OOO block while the room is occupied or while active reservation assignments exist for the block range, listing them for reassignment. | Must Have | BR-019, BR-003 | — | AT-MNT-01 |
| FR-MNT-007 | The system shall release the room block when the work order is verified and set the room housekeeping status to Dirty. | Should Have | BR-018, BR-019 | — | AT-MNT-03 |
| FR-MNT-008 | The system shall maintain equipment records (asset tag, type, location, supplier, warranty, service interval). | Could Have | — | — | AT-MNT-105 |
| FR-MNT-009 | The system shall generate preventive maintenance work orders from schedules. | Could Have | — | — | AT-MNT-106 |
| FR-MNT-010 | The system shall record labour and contractor costs on work orders. | Should Have | — | — | AT-MNT-107 |
| FR-MNT-011 | The system shall record spare parts used on work orders and issue them from inventory. | Should Have | BR-023 | FR-INV-006 | AT-MNT-108 |
| FR-MNT-012 | The system shall require completion notes and verification by a supervisor or front office manager for High and Critical work orders. | Should Have | — | — | AT-MNT-109 |
| FR-MNT-013 | The system shall show maintenance history per room and equipment. | Should Have | — | — | AT-MNT-110 |

## 6.9 Module SVC: Additional Services and Restaurant Charges

| Element | Description |
| --- | --- |
| Module ID and name | SVC — Additional Services and Restaurant Charges |
| Business purpose | Record additional services (restaurant, laundry, minibar, spa, transport, etc.) and post them accurately to guest folios. |
| Actors and authorised roles | SVCSTAFF, RECEPT, FOM, GM, ACCT |
| Priority | Should Have (configurable; may be disabled) |
| Business objectives | BO-03 |
| Preconditions | Service module and outlets enabled (D-09); price list configured. |
| Main workflow | (1) Staff select outlet and guest (room/folio). (2) Add service products and quantities. (3) Confirm order; charges post to the folio with taxes. (4) Order status updates (open, served, posted, cancelled). |
| Alternative workflows | A1 Non-resident (walk-in) customer paid immediately; A2 Correction of posted service charge by authorised user |
| Business rules | BR-013, BR-024, BR-036 |
| Validation rules | Folio must be open; outlet enabled; price ≥ 0 |
| Exception handling | Guest checked out: posting blocked (late charge workflow FR-BILL-027) |
| Data inputs | Service categories, products, prices, orders |
| Data outputs | Folio charges, service revenue reports |
| Acceptance criteria | Section 16.9: AT-SVC-01, AT-SVC-02, AT-SVC-03 |

Functional requirements — SVC

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-SVC-001 | The system shall allow enabling or disabling service outlets (restaurant, bar, laundry, minibar, spa, transport, other) per hotel. | Must Have | BR-036 | FR-CFG-001 | AT-SVC-02 |
| FR-SVC-002 | The system shall maintain service categories and service products with code, names (English/Khmer), unit, price, tax category and active flag. | Should Have | BR-013 | — | AT-SVC-101 |
| FR-SVC-003 | The system shall maintain price changes with effective dates without altering previously posted charges. | Should Have | — | — | AT-SVC-102 |
| FR-SVC-004 | The system shall record service orders with outlet, guest/folio or non-resident customer, items, quantities and status. | Should Have | — | — | AT-SVC-03 |
| FR-SVC-005 | The system shall limit service staff to posting for their assigned outlet(s). | Should Have | BR-036 | — | AT-SVC-01 |
| FR-SVC-006 | The system shall post service order lines as folio charges with taxes and service charges calculated per BR-013. | Should Have | BR-013 | FR-BILL-003 | AT-SVC-03 |
| FR-SVC-007 | The system shall record minibar consumption per room and post it to the occupying guest’s folio. | Could Have | — | — | AT-SVC-103 |
| FR-SVC-008 | The system shall record laundry items and post charges on completion. | Could Have | — | — | AT-SVC-104 |
| FR-SVC-009 | The system shall allow authorised correction of posted service charges through void (before invoicing) or credit note. | Should Have | BR-024 | FR-BILL-014 | AT-SVC-105 |
| FR-SVC-010 | The system shall produce service revenue by outlet, category and product. | Should Have | — | FR-RPT-009 | AT-SVC-106 |

## 6.10 Module INV: Inventory and Purchasing

| Element | Description |
| --- | --- |
| Module ID and name | INV — Inventory and Purchasing |
| Business purpose | Track hotel supplies (housekeeping materials, toiletries, food ingredients, maintenance parts), purchasing and stock movements, separate from room reservations and guest billing. |
| Actors and authorised roles | INVOFF, HKSUP, MAINT (requests and issues), GM/OWNER (approvals), ACCT (valuation) |
| Priority | Should Have |
| Business objectives | BO-07 |
| Preconditions | Items, units, locations and suppliers configured. |
| Main workflow | (1) Department raises purchase request. (2) Approved request converted to purchase order. (3) Goods received against PO; stock increases. (4) Items issued to departments; stock decreases. (5) Counts and adjustments reconcile stock. |
| Alternative workflows | A1 Direct receipt without PO (authorised); A2 Partial delivery; A3 Return to supplier |
| Business rules | BR-023, BR-034, BR-035 |
| Validation rules | Quantities > 0; unit conversions defined; no negative stock unless enabled |
| Exception handling | Receipt exceeds PO: requires approval |
| Data inputs | Items, suppliers, requests, POs, receipts, issues, adjustments |
| Data outputs | Stock levels, valuation, movement history, reorder alerts |
| Acceptance criteria | Section 16.10: AT-INV-01, AT-INV-02, AT-INV-03 |

Functional requirements — INV

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-INV-001 | The system shall maintain inventory categories and items with code, name, unit of measure, reorder level, storage location and active flag. | Should Have | — | — | AT-INV-101 |
| FR-INV-002 | The system shall maintain units of measurement and conversions (e.g., box = 12 pieces). | Should Have | — | — | AT-INV-102 |
| FR-INV-003 | The system shall maintain suppliers with contact details, tax identification (if applicable) and payment terms. | Should Have | — | — | AT-INV-103 |
| FR-INV-004 | The system shall record purchase requests and route them for approval. | Should Have | BR-034 | — | AT-INV-104 |
| FR-INV-005 | The system shall create purchase orders from approved requests and require approval above a configured amount. | Should Have | BR-034 | — | AT-INV-105 |
| FR-INV-006 | The system shall record stock issues to departments or work orders, reducing stock at current average cost. | Should Have | BR-035 | — | AT-INV-01 |
| FR-INV-007 | The system shall record goods receipts against purchase orders, supporting partial deliveries and blocking over-receipt without approval. | Should Have | BR-034 | — | AT-INV-02 |
| FR-INV-008 | The system shall record stock adjustments with reason and require approval above a configured value. | Should Have | BR-023 | — | AT-INV-106 |
| FR-INV-009 | The system shall prevent negative stock unless negative stock is enabled. | Should Have | BR-023 | — | AT-INV-107 |
| FR-INV-010 | The system shall alert inventory users when stock falls to or below the reorder level. | Should Have | — | FR-NOTIF-009 | AT-INV-01 |
| FR-INV-011 | The system shall keep an immutable stock movement history per item and location. | Should Have | BR-024 | — | AT-INV-108 |
| FR-INV-012 | The system shall value inventory using weighted average cost (or the method chosen in D-13). | Should Have | BR-035 | — | AT-INV-03 |
| FR-INV-013 | The system shall support physical stock counts with variance reports. | Could Have | BR-023 | — | AT-INV-109 |

## 6.11 Module EXP: Expense Management

| Element | Description |
| --- | --- |
| Module ID and name | EXP — Expense Management |
| Business purpose | Record and approve hotel operating expenses with supporting documents for management reporting. This module does not replace a full accounting system. |
| Actors and authorised roles | ACCT, GM, OWNER (approval), FOM/INVOFF (request) |
| Priority | Should Have |
| Business objectives | BO-07 |
| Preconditions | Expense categories and approval limits configured. |
| Main workflow | (1) User registers expense with category, date, amount, currency, method, description, attachment. (2) System routes for approval by limit. (3) Approver approves or rejects with reason. (4) Approved expenses appear in reports. |
| Alternative workflows | A1 Correction of approved expense by reversal and re-entry |
| Business rules | BR-021, BR-033, BR-037 |
| Validation rules | Amount > 0; currency enabled; date not in future; attachment required above threshold |
| Exception handling | Approver equals requester: blocked |
| Data inputs | Expense details and documents |
| Data outputs | Approved/rejected expenses; daily and monthly summaries |
| Acceptance criteria | Section 16.11: AT-EXP-01, AT-EXP-02 |

Functional requirements — EXP

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-EXP-001 | The system shall maintain expense categories (e.g., utilities, salaries advance, repairs, supplies, marketing). | Should Have | — | — | AT-EXP-101 |
| FR-EXP-002 | The system shall register expenses with date, category, description, amount, currency, exchange rate, payment method, payee and reference. | Should Have | BR-021 | — | AT-EXP-102 |
| FR-EXP-003 | The system shall attach supporting documents (PDF/JPEG/PNG) to expenses and require an attachment above a configurable amount. | Should Have | — | — | AT-EXP-103 |
| FR-EXP-004 | The system shall route expenses for approval according to role-based limits. | Should Have | BR-033 | — | AT-EXP-01 |
| FR-EXP-005 | The system shall prevent a user from approving their own expense. | Should Have | BR-037 | — | AT-EXP-02 |
| FR-EXP-006 | The system shall record rejection with reason and keep rejected expenses visible. | Should Have | BR-033 | — | AT-EXP-104 |
| FR-EXP-007 | The system shall correct approved expenses only by reversal and re-entry, linked to the original. | Should Have | BR-024 | — | AT-EXP-105 |
| FR-EXP-008 | The system shall produce daily and monthly expense summaries by category, currency and payment method. | Should Have | — | FR-RPT-014 | AT-EXP-106 |

## 6.12 Module STAFF: Staff and Employee Management

| Element | Description |
| --- | --- |
| Module ID and name | STAFF — Staff and Employee Management |
| Business purpose | Maintain employee records, departments, positions, assignments and shifts, separately from system user accounts. |
| Actors and authorised roles | GM, FOM, HKSUP (own department), SYSADMIN (link to user accounts) |
| Priority | Should Have |
| Business objectives | BO-05 |
| Preconditions | Departments and positions configured. |
| Main workflow | (1) Manager creates employee profile. (2) Assigns department, position and status. (3) Schedules shifts. (4) Optionally links to a user account. |
| Alternative workflows | A1 Attendance recording (if required) |
| Business rules | BR-022 (applies equally to staff personal data) |
| Validation rules | Employee number unique; contact formats |
| Exception handling | Deactivated employee with active user account: SYSADMIN notified to deactivate account |
| Data inputs | Employee data, shifts, attendance |
| Data outputs | Staff lists, schedules, activity reports |
| Acceptance criteria | Section 16.12: AT-STAFF-01, AT-STAFF-02 |

Functional requirements — STAFF

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-STAFF-001 | The system shall maintain employee profiles with employee number, names (Latin/Khmer), contact, department, position, start date and employment status. | Should Have | — | — | AT-STAFF-101 |
| FR-STAFF-002 | The system shall maintain departments and job positions. | Should Have | — | — | AT-STAFF-102 |
| FR-STAFF-003 | The system shall record employment status changes with effective dates. | Should Have | — | — | AT-STAFF-103 |
| FR-STAFF-004 | The system shall keep employee records separate from user accounts and allow an optional one-to-one link. | Must Have | — | FR-USER-001 | AT-STAFF-01 |
| FR-STAFF-005 | The system shall notify the System Administrator when an employee linked to an active user account becomes inactive. | Should Have | — | FR-USER-004 | AT-STAFF-02 |
| FR-STAFF-006 | The system shall maintain shift schedules per department and employee. | Should Have | — | — | AT-STAFF-104 |
| FR-STAFF-007 | The system shall record attendance (clock-in/out or manual) if the attendance option is enabled. | Could Have | — | — | AT-STAFF-105 |
| FR-STAFF-008 | The system shall assign housekeeping and maintenance staff to tasks only if they are active employees of the relevant department. | Should Have | — | FR-HK-004 | AT-STAFF-106 |
| FR-STAFF-009 | The system shall provide staff activity summaries from operational records (tasks completed, check-ins processed, postings). | Could Have | — | FR-RPT-019 | AT-STAFF-107 |

## 6.13 Module USER: User and Role Management

| Element | Description |
| --- | --- |
| Module ID and name | USER — User and Role Management |
| Business purpose | Control who can access the system and what they can do, using RBAC with action-level permissions, approval limits and separation of duties. |
| Actors and authorised roles | SYSADMIN; OWNER/GM (approve business-permission changes); all users (own password and sessions) |
| Priority | Must Have |
| Business objectives | BO-08 |
| Preconditions | System administrator account exists. |
| Main workflow | (1) Administrator creates user, links employee, assigns roles. (2) User activates account and sets password. (3) Permissions apply immediately to API requests. |
| Alternative workflows | A1 Password reset; A2 Account lockout and unlock; A3 Role created by copying a template |
| Business rules | BR-020, BR-037, BR-039 |
| Validation rules | Unique username/email; password policy; at least one active SYSADMIN |
| Exception handling | Self role assignment blocked; Deactivating last SYSADMIN blocked |
| Data inputs | User, role, permission data |
| Data outputs | Accounts, roles, permission matrix, activity logs |
| Acceptance criteria | Section 16.13: AT-USER-01, AT-USER-02, AT-USER-03, AT-USER-04 |

Permission granularity: for each resource the actions view, create, edit, approve, export and void/delete (where applicable) are separate permissions; approval permissions carry amount or percentage limits; page access in the frontend is derived from the same permissions.

Functional requirements — USER

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-USER-001 | The system shall allow administrators to create user accounts with username, display name, email, phone, language and optional employee link. | Must Have | — | — | AT-USER-101 |
| FR-USER-002 | The system shall allow administrators to update user account details with change history. | Must Have | BR-038 | — | AT-USER-102 |
| FR-USER-003 | The system shall allow activation (via invitation or temporary password) and deactivation of accounts. | Must Have | — | — | AT-USER-04 |
| FR-USER-004 | The system shall revoke all active sessions immediately when an account is deactivated. | Must Have | — | — | AT-USER-04 |
| FR-USER-005 | The system shall enforce the password policy in BR-039 and store passwords using Argon2id or bcrypt. | Must Have | BR-039 | NFR-SEC-003 | AT-USER-103 |
| FR-USER-006 | The system shall support administrator-initiated and self-service password reset using single-use, time-limited tokens. | Must Have | BR-039 | — | AT-USER-104 |
| FR-USER-007 | The system shall allow roles to be created, copied, edited and deactivated, and permissions to be assigned to roles. | Must Have | BR-020 | — | AT-USER-105 |
| FR-USER-008 | The system shall enforce permissions at the API level for every endpoint (view, create, edit, approve, export, void/delete) and hide unauthorised pages and actions in the user interface. | Must Have | BR-020 | NFR-SEC-002 | AT-USER-01 |
| FR-USER-009 | The system shall allow assignment of one or more roles to a user and prevent users from assigning roles or permissions to themselves. | Must Have | BR-037 | — | AT-USER-03 |
| FR-USER-010 | The system shall lock an account after the configured number of consecutive failed logins and allow authorised unlock. | Must Have | BR-039 | — | AT-USER-02 |
| FR-USER-011 | The system shall support approval permissions with configurable amount/percentage limits (discounts, refunds, voids, adjustments, expenses, stock adjustments). | Must Have | BR-012, BR-020 | — | AT-USER-106 |
| FR-USER-012 | The system shall enforce separation of duties so that requester and approver of controlled actions are different users. | Must Have | BR-037 | — | AT-USER-107 |
| FR-USER-013 | The system shall expire idle sessions after the configured timeout and allow users and administrators to view and revoke sessions. | Must Have | BR-039 | — | AT-USER-108 |
| FR-USER-014 | The system shall log user activity (logins, logouts, failed logins, permission changes) to the audit trail. | Must Have | BR-038 | FR-AUD-001 | AT-USER-02 |
| FR-USER-015 | The system shall require multi-factor authentication for Owner, Hotel Manager, Accountant and System Administrator roles when MFA is enabled. | Should Have | — | NFR-SEC-001 | AT-USER-109 |
| FR-USER-016 | The system shall prevent deactivation of the last active System Administrator. | Must Have | — | — | AT-USER-110 |

## 6.14 Module RPT: Reporting and Analytics

| Element | Description |
| --- | --- |
| Module ID and name | RPT — Reporting and Analytics |
| Business purpose | Provide accurate, role-restricted operational and financial reports with clear definitions, exports and printing. |
| Actors and authorised roles | OWNER, GM, FOM, ACCT, RECEPT (shift), RESV, HKSUP, MAINT, INVOFF, AUDITOR |
| Priority | Must Have (essential reports); Should Have (advanced) |
| Business objectives | BO-06, BO-03 |
| Preconditions | User has report permission. |
| Main workflow | (1) User selects report. (2) Sets filters. (3) System generates on screen. (4) User exports PDF/Excel or prints. |
| Alternative workflows | A1 Large report generated in background with notification |
| Business rules | BR-013, BR-015, BR-021, BR-025, BR-042 |
| Validation rules | Required filters present; period length limits |
| Exception handling | Generation failure: error with reference ID; no partial file delivered |
| Data inputs | Filters |
| Data outputs | Reports per Section 12 |
| Acceptance criteria | Section 16.14: AT-RPT-01, AT-RPT-02, AT-RPT-03, AT-RPT-04 |

The report catalogue, measure definitions and calculation rules are in Section 12. Each report requirement below references a report ID.

Functional requirements — RPT

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-RPT-001 | The system shall produce the Daily Occupancy Report (RPT-01). | Must Have | BR-042 | — | AT-RPT-101 |
| FR-RPT-002 | The system shall produce the Monthly Occupancy Report (RPT-02). | Must Have | BR-042 | — | AT-RPT-02 |
| FR-RPT-003 | The system shall produce the Room Availability Report (RPT-03). | Must Have | BR-019 | — | AT-RPT-102 |
| FR-RPT-004 | The system shall produce the Arrivals Report (RPT-04). | Must Have | — | — | AT-RPT-103 |
| FR-RPT-005 | The system shall produce the Departures Report (RPT-05). | Must Have | — | — | AT-RPT-104 |
| FR-RPT-006 | The system shall produce the Reservation Report (RPT-06). | Must Have | — | — | AT-RPT-105 |
| FR-RPT-007 | The system shall produce the Cancellation Report (RPT-07). | Should Have | — | — | AT-RPT-106 |
| FR-RPT-008 | The system shall produce the No-show Report (RPT-08). | Should Have | — | — | AT-RPT-107 |
| FR-RPT-009 | The system shall produce the Room Revenue Report (RPT-09), labelled as posted net room revenue. | Must Have | BR-013 | — | AT-RPT-01 |
| FR-RPT-010 | The system shall produce the Total Hotel Revenue Report (RPT-10). | Must Have | — | — | AT-RPT-108 |
| FR-RPT-011 | The system shall produce the Payment Report (RPT-11) by method and currency, labelled as collected payments. | Must Have | BR-021 | — | AT-RPT-01 |
| FR-RPT-012 | The system shall produce the Cashier Shift Report (RPT-12). | Must Have | BR-041 | — | AT-RPT-109 |
| FR-RPT-013 | The system shall produce the Outstanding Balance Report (RPT-13) as receivables at a point in time. | Must Have | BR-015 | — | AT-RPT-110 |
| FR-RPT-014 | The system shall produce the Expense Report (RPT-14). | Should Have | — | — | AT-RPT-111 |
| FR-RPT-015 | The system shall produce the Inventory Report (RPT-15). | Should Have | — | — | AT-RPT-112 |
| FR-RPT-016 | The system shall produce the Housekeeping Report (RPT-16). | Should Have | — | — | AT-RPT-113 |
| FR-RPT-017 | The system shall produce the Maintenance Report (RPT-17). | Should Have | — | — | AT-RPT-114 |
| FR-RPT-018 | The system shall produce the Guest History Report (RPT-18). | Should Have | BR-022 | — | AT-RPT-115 |
| FR-RPT-019 | The system shall produce the Staff Activity Report (RPT-19). | Could Have | — | — | AT-RPT-116 |
| FR-RPT-020 | The system shall produce the Tax Summary Report (RPT-20) by tax definition and period. | Must Have | BR-013 | — | AT-RPT-117 |
| FR-RPT-021 | The system shall produce the Profitability Report (RPT-21) labelled as an operational estimate based on recorded revenue and expenses. | Could Have | — | — | AT-RPT-118 |
| FR-RPT-022 | The system shall support date, status, room type and other report-specific filters. | Must Have | — | — | AT-RPT-119 |
| FR-RPT-023 | The system shall export reports to PDF and Excel and support browser printing. | Must Have | — | — | AT-RPT-03 |
| FR-RPT-024 | The system shall restrict each report to authorised roles and audit exports containing personal or financial data. | Must Have | BR-020, BR-038 | — | AT-RPT-03, AT-RPT-04 |
| FR-RPT-025 | The system shall state on every financial report which measure it shows (gross charges, net revenue, collected payments, receivables, refunds or expenses) and the period rule used. | Must Have | — | — | AT-RPT-01 |

## 6.15 Module NOTIF: Notifications

| Element | Description |
| --- | --- |
| Module ID and name | NOTIF — Notifications |
| Business purpose | Inform guests and staff of relevant events through in-app notifications and optional external channels. |
| Actors and authorised roles | System; RESV, RECEPT, HKSUP, MAINT, INVOFF, GM (recipients); GUEST (external messages) |
| Priority | Should Have |
| Business objectives | BO-04, BO-05 |
| Preconditions | Notification rules configured; external providers configured if used (DP-02). |
| Main workflow | (1) Business event occurs and commits. (2) System queues notification(s) per rules. (3) Worker renders template in recipient language and delivers. (4) Delivery status recorded. |
| Alternative workflows | A1 Provider unavailable: retries then marks failed |
| Business rules | BR-022, BR-038 |
| Validation rules | Guest messages only with valid contact and consent where required |
| Exception handling | External delivery failure never affects the business transaction |
| Data inputs | Events, templates, contacts |
| Data outputs | In-app notifications, emails/SMS/messages, delivery logs |
| Acceptance criteria | Section 16.15: AT-NOTIF-01, AT-NOTIF-02 |

Functional requirements — NOTIF

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-NOTIF-001 | The system shall send reservation confirmation notifications to the guest through enabled channels after confirmation. | Should Have | — | FR-RES-025 | AT-NOTIF-101 |
| FR-NOTIF-002 | The system shall send modification notifications when reservation dates, rooms or prices change. | Should Have | — | — | AT-NOTIF-102 |
| FR-NOTIF-003 | The system shall send cancellation notifications including any fee applied. | Should Have | — | — | AT-NOTIF-103 |
| FR-NOTIF-004 | The system shall send upcoming arrival reminders a configurable number of days before arrival. | Could Have | — | — | AT-NOTIF-104 |
| FR-NOTIF-005 | The system shall create in-app departure reminders for front office for today’s departures with outstanding balances. | Should Have | — | — | AT-NOTIF-105 |
| FR-NOTIF-006 | The system shall send payment reminders for outstanding company/receivable balances per configuration. | Could Have | — | — | AT-NOTIF-106 |
| FR-NOTIF-007 | The system shall create in-app notifications for housekeeping task assignments and changes. | Should Have | — | — | AT-NOTIF-107 |
| FR-NOTIF-008 | The system shall create maintenance alerts for new Critical/High work orders and overdue work orders. | Should Have | — | — | AT-NOTIF-108 |
| FR-NOTIF-009 | The system shall create low-stock notifications for items at or below reorder level. | Should Have | — | FR-INV-010 | AT-NOTIF-109 |
| FR-NOTIF-010 | The system shall create system alerts for failed backups, failed night audit, integration failures and repeated failed logins. | Must Have | — | NFR-OBS-006 | AT-NOTIF-01 |
| FR-NOTIF-011 | The system shall manage notification templates per event, channel and language (English/Khmer). | Should Have | — | — | AT-NOTIF-02 |
| FR-NOTIF-012 | The system shall send external messages only through configured integrations (email, SMS, messaging) and record delivery status and retries. | Should Have | — | Section 11 | AT-NOTIF-01 |

## 6.16 Module PORTAL: Guest Portal and Online Booking (Optional)

| Element | Description |
| --- | --- |
| Module ID and name | PORTAL — Guest Portal and Online Booking (Optional) |
| Business purpose | Allow guests to search availability, book, pay (if integrated) and manage their own reservations online. |
| Actors and authorised roles | GUEST; RESV (monitor); System (gateway) |
| Priority | Could Have — optional module (Phase 3) |
| Business objectives | BO-04, BO-10 |
| Preconditions | Portal enabled; public rate plans and policies configured; payment gateway integrated if prepayment required. |
| Main workflow | (1) Guest searches dates and occupancy. (2) Selects room type and public rate. (3) Enters details or signs in. (4) Pays deposit/prepayment if required. (5) Receives confirmation. |
| Alternative workflows | A1 Guest modifies or cancels within policy; A2 Guest books without account (email verification of booking) |
| Business rules | BR-002, BR-004, BR-007, BR-040 |
| Validation rules | CAPTCHA/rate limiting on public endpoints; email verification; same backend rules as staff |
| Exception handling | Payment failed: reservation not confirmed; inventory hold released after timeout |
| Data inputs | Search, guest details, payments |
| Data outputs | Confirmed reservations, emails, guest account pages |
| Acceptance criteria | Section 16.16: AT-PORTAL-01, AT-PORTAL-02 |

Functional requirements — PORTAL

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-PORTAL-001 | The system shall allow guests to register and verify an account by email. | Could Have | — | — | AT-PORTAL-101 |
| FR-PORTAL-002 | The system shall authenticate guests separately from staff, with guest-only permissions. | Could Have | BR-040 | — | AT-PORTAL-102 |
| FR-PORTAL-003 | The system shall provide public availability search for public rate plans without exposing other guests’ data. | Could Have | BR-040 | — | AT-PORTAL-103 |
| FR-PORTAL-004 | The system shall display room type descriptions, photos, amenities, rates and policies in English and Khmer. | Could Have | — | — | AT-PORTAL-104 |
| FR-PORTAL-005 | The system shall create online reservations using the same availability and pricing rules as staff reservations. | Could Have | BR-004, BR-040 | FR-RES-016 | AT-PORTAL-105 |
| FR-PORTAL-006 | The system shall hold inventory during online checkout for a configurable time (proposed 10 minutes) and release it if payment is not completed. | Could Have | BR-040 | — | AT-PORTAL-02 |
| FR-PORTAL-007 | The system shall integrate with a payment gateway using hosted payment pages or tokenisation so that card data never reaches HMS servers. | Could Have | A-12 | Section 11 | AT-PORTAL-106 |
| FR-PORTAL-008 | The system shall confirm prepaid online reservations only after verified gateway confirmation (signed callback). | Could Have | BR-040 | — | AT-PORTAL-02 |
| FR-PORTAL-009 | The system shall show the guest only their own reservations and allow modification or cancellation according to policy. | Could Have | BR-040, BR-007 | — | AT-PORTAL-01 |
| FR-PORTAL-010 | The system shall allow guests to update their own profile and communication preferences. | Could Have | — | — | AT-PORTAL-107 |
| FR-PORTAL-011 | The system shall apply rate limiting and bot protection to public endpoints. | Could Have | — | NFR-SEC-008 | AT-PORTAL-108 |

## 6.17 Module CFG: System Configuration

| Element | Description |
| --- | --- |
| Module ID and name | CFG — System Configuration |
| Business purpose | Hold hotel-specific settings and policies so they are not hard-coded, with restricted and audited changes. |
| Actors and authorised roles | SYSADMIN (technical), OWNER/GM (operational and financial policies), ACCT (financial settings if delegated) |
| Priority | Must Have |
| Business objectives | BO-08, BO-09 |
| Preconditions | User has settings permission for the setting group. |
| Main workflow | (1) Authorised user edits a setting. (2) System validates and, for critical settings, requires approval. (3) Change saved with effective date and audit entry. |
| Alternative workflows | A1 Settings affecting calculations versioned with effective dates |
| Business rules | BR-013, BR-017, BR-021, BR-025, BR-044 |
| Validation rules | Typed schema per setting; ranges; required fields |
| Exception handling | Invalid setting rejected; previous value retained |
| Data inputs | Settings |
| Data outputs | Applied configuration, change history |
| Acceptance criteria | Section 16.17: AT-CFG-01, AT-CFG-02, AT-CFG-03 |

Functional requirements — CFG

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-CFG-001 | The system shall store the hotel profile: legal and trading names (English/Khmer), address in local format, phone, email, website, tax identification (if applicable, V-02), logo and branding colours. | Must Have | — | — | AT-CFG-101 |
| FR-CFG-002 | The system shall manage buildings, floors and room numbering conventions. | Should Have | BR-001 | — | AT-CFG-102 |
| FR-CFG-003 | The system shall configure the base currency and enabled currencies with minor units and cash rounding rules. | Must Have | BR-021 | — | AT-CFG-103 |
| FR-CFG-004 | The system shall maintain exchange rates with effective date-time, source and entering user, restricted to authorised users, never editing a rate once used. | Must Have | BR-044 | — | AT-CFG-02 |
| FR-CFG-005 | The system shall configure tax and service-charge definitions (name, rate, inclusive/exclusive, applicable categories, calculation order, effective dates) without hard-coded values. | Must Have | BR-013 | — | AT-CFG-01 |
| FR-CFG-006 | The system shall configure payment methods and their required reference fields. | Must Have | — | — | AT-CFG-104 |
| FR-CFG-007 | The system shall configure required guest data fields and identification types. | Must Have | BR-022 | — | AT-CFG-105 |
| FR-CFG-008 | The system shall configure standard check-in and check-out times and early/late policies. | Must Have | BR-030 | — | AT-CFG-03 |
| FR-CFG-009 | The system shall configure reservation, deposit, cancellation and no-show policies and attach them to rate plans. | Must Have | BR-007, BR-008, BR-009 | — | AT-CFG-106 |
| FR-CFG-010 | The system shall configure invoice, receipt, credit-note and booking-reference numbering series. | Must Have | BR-017 | — | AT-CFG-107 |
| FR-CFG-011 | The system shall configure languages (English, Khmer), default language, date/time formats and the hotel time zone. | Must Have | BR-025 | — | AT-CFG-108 |
| FR-CFG-012 | The system shall manage document templates (invoice, receipt, confirmation, registration card) per language with preview. | Should Have | — | — | AT-CFG-109 |
| FR-CFG-013 | The system shall configure notification settings and provider connections, storing credentials only in the secret store. | Should Have | — | NFR-SEC-009 | AT-CFG-110 |
| FR-CFG-014 | The system shall display backup configuration status (schedule, last success) to administrators; backup execution is handled by infrastructure. | Should Have | — | NFR-BKP-001 | AT-CFG-111 |
| FR-CFG-015 | The system shall audit every configuration change with before/after values and require approval for financial settings (taxes, exchange rates if configured, numbering, discount limits). | Must Have | BR-038 | FR-AUD-001 | AT-CFG-03 |

## 6.18 Module AUD: Audit Trail

| Element | Description |
| --- | --- |
| Module ID and name | AUD — Audit Trail |
| Business purpose | Provide a tamper-resistant record of security-relevant, business and financial actions for accountability and investigation. |
| Actors and authorised roles | System (writes); OWNER, GM, ACCT (finance), SYSADMIN, AUDITOR (view) |
| Priority | Must Have |
| Business objectives | BO-08 |
| Preconditions | None (always active). |
| Main workflow | (1) A controlled action is executed. (2) System writes audit entry in the same transaction. (3) Authorised users search and export audit entries. |
| Alternative workflows | A1 Audit export for investigation (itself audited) |
| Business rules | BR-022, BR-038 |
| Validation rules | Audit entries contain all required fields |
| Exception handling | If the audit write fails, the business transaction fails |
| Data inputs | Events |
| Data outputs | Audit log, audit reports |
| Acceptance criteria | Section 16.18: AT-AUD-01, AT-AUD-02, AT-AUD-03 |

Functional requirements — AUD

| ID | Requirement | Priority | Business Rules | Depends On | Acceptance Test |
| --- | --- | --- | --- | --- | --- |
| FR-AUD-001 | The system shall record login, logout and failed login events with user/attempted username, timestamp, IP address and user agent. | Must Have | BR-038 | — | AT-AUD-101 |
| FR-AUD-002 | The system shall record creation and updates of business records (reservations, guests, rooms, rates, folios, invoices, payments, refunds, expenses, inventory transactions, work orders) with before/after values of changed fields. | Must Have | BR-038 | — | AT-AUD-102 |
| FR-AUD-003 | The system shall record reservation modifications and cancellations with reasons. | Must Have | BR-006, BR-007 | — | AT-AUD-103 |
| FR-AUD-004 | The system shall record invoice adjustments, voids, credit notes, payment corrections and reversals with reason and approver. | Must Have | BR-024 | — | AT-AUD-02 |
| FR-AUD-005 | The system shall record refund requests and approvals. | Must Have | BR-016 | — | AT-AUD-104 |
| FR-AUD-006 | The system shall record user, role and permission changes. | Must Have | BR-037 | — | AT-AUD-105 |
| FR-AUD-007 | The system shall record configuration changes. | Must Have | — | — | AT-AUD-106 |
| FR-AUD-008 | The system shall record exports of personal or financial data and full views of guest identification numbers. | Must Have | BR-022 | — | AT-AUD-107 |
| FR-AUD-009 | The system shall write audit entries in the same database transaction as the audited change. | Must Have | BR-038 | — | AT-AUD-03 |
| FR-AUD-010 | The system shall prevent any application user from modifying or deleting audit entries (database role has INSERT and SELECT only). | Must Have | BR-038 | NFR-INT-008 | AT-AUD-01 |
| FR-AUD-011 | The system shall provide audit search by date range, user, action, entity type and record, with export. | Must Have | — | — | AT-AUD-108 |
| FR-AUD-012 | The system shall mask sensitive values (e.g., identification numbers) in audit before/after data. | Must Have | BR-022 | — | AT-AUD-109 |

# 7. Non-Functional Requirements

Each requirement has a unique identifier, a measurable target, a verification method and a priority. All targets are proposed and have not been measured.

## 7.1 Performance

All figures are proposed targets, not measured results. Test assumptions: dataset per A-14 scaled to three years of history (≈ 45,000 reservations, 60,000 guests, 1.5 million folio lines, 150 rooms); 30 concurrent staff users performing a mixed workload (50 % reads/lists, 30 % searches, 20 % writes); server sizing to be agreed (proposed baseline: 4 vCPU, 8 GB RAM application host and a database host or managed instance of similar size); measured at the server excluding client network latency, after warm-up, over a 30-minute steady period.

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-PERF-001 | Normal page interactions (navigation, opening records, saving forms) complete end-to-end in the browser within 2 seconds. | p95 ≤ 2.0 s | Browser-based load test (e.g., Playwright + k6 browser) under the test assumptions | Must Have |
| NFR-PERF-002 | Standard API requests (single-record reads and writes) complete within 500 ms. | p95 ≤ 500 ms; error rate < 0.5 % | API load test (k6 or Locust) | Must Have |
| NFR-PERF-003 | Dashboard loads all widgets within 3 seconds. | p95 ≤ 3.0 s | Load test | Should Have |
| NFR-PERF-004 | Availability search for up to 30 nights and all room types returns within 1 second. | p95 ≤ 1.0 s | Load test with concurrent searches and bookings | Must Have |
| NFR-PERF-005 | Reservation confirmation (including locking, pricing and audit) completes within 1.5 seconds. | p95 ≤ 1.5 s at 10 concurrent confirmations | Concurrency load test | Must Have |
| NFR-PERF-006 | Guest and reservation searches return the first page within 1 second. | p95 ≤ 1.0 s | Load test | Must Have |
| NFR-PERF-007 | Standard reports up to one month and 5,000 rows render within 5 seconds; larger reports run as background jobs with notification on completion. | p95 ≤ 5 s; background completion ≤ 2 min for 1-year reports | Timed report tests | Should Have |
| NFR-PERF-008 | No database query used by interactive screens exceeds 300 ms on the test dataset; slow queries above 500 ms are logged. | Max 300 ms per query | Query plan review; slow-query log | Should Have |
| NFR-PERF-009 | All list endpoints are paginated (default 25, max 100 rows). | Requests > 100 capped | API tests | Must Have |
| NFR-PERF-010 | Night audit completes within 5 minutes for 150 rooms. | ≤ 5 min | Timed batch test | Must Have |

## 7.2 Security

Security controls use OWASP Top 10 and OWASP ASVS 4.x Level 2 as reference. No certification or compliance is claimed.

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-SEC-001 | Authentication uses username/email and password with optional TOTP MFA, mandatory for Owner, Hotel Manager, Accountant and System Administrator when enabled. | MFA enforceable per role | Security tests | Must Have |
| NFR-SEC-002 | Every API endpoint enforces authentication and permission checks server-side (deny by default), including record scope for guests, outlets and assigned tasks. | 100 % of role × endpoint matrix outcomes as expected | Automated authorisation test matrix | Must Have |
| NFR-SEC-003 | Passwords are stored only as Argon2id (preferred) or bcrypt hashes with per-password salt. | No reversible storage | Code review; DB inspection | Must Have |
| NFR-SEC-004 | Password reset uses single-use tokens valid ≤ 30 minutes, does not reveal account existence, and revokes other sessions on reset. | As stated | Security tests | Must Have |
| NFR-SEC-005 | Sessions use HttpOnly, Secure, SameSite cookies; idle timeout configurable (proposed 30 min); absolute lifetime 12 h; revocation supported. | As stated | Header inspection; session tests | Must Have |
| NFR-SEC-006 | SQL injection prevented by parameterised queries (SQLAlchemy); XSS prevented by output encoding, Content-Security-Policy and sanitisation of rich text; CSRF prevented by SameSite cookies plus CSRF token on state-changing requests. | No high/critical findings | SAST (Bandit, Semgrep), DAST (OWASP ZAP) | Must Have |
| NFR-SEC-007 | All inputs are validated server-side by Pydantic schemas (type, length, range, format, enumerations); unknown fields rejected. | Invalid input → 422 with field errors | Negative API tests | Must Have |
| NFR-SEC-008 | Rate limiting: login 10 requests/min/IP; public portal endpoints 60/min/IP; authenticated API 300/min/user (proposed, configurable). | Excess → 429 | Automated tests | Must Have |
| NFR-SEC-009 | Secrets (database credentials, signing keys, provider keys) are stored in a secret manager or protected environment injection, never in source control or plain database fields; secret scanning runs in CI. | No secrets in repository | gitleaks in CI; review | Must Have |
| NFR-SEC-010 | Sensitive personal data (ID numbers, ID images) is encrypted at application level with keys outside the database; all traffic uses HTTPS (TLS 1.2+) with HSTS; database and backups are encrypted at rest. | As stated | Configuration review; TLS scan | Must Have |
| NFR-SEC-011 | Financial records (charges, payments, refunds, invoices) cannot be edited or deleted through any API; corrections only via controlled endpoints with approval. | No such endpoints; DB privileges restrict UPDATE/DELETE on posted amounts | API and DB tests | Must Have |
| NFR-SEC-012 | The HMS never stores, logs or transmits full card numbers, security codes or track data; card payments use terminal references or gateway tokens. | Zero card data in DB/logs | Data scan; code review | Must Have |
| NFR-SEC-013 | Error responses do not reveal stack traces, SQL or internal identifiers; they include a correlation ID. | As stated | Fault-injection tests | Must Have |
| NFR-SEC-014 | Dependencies and container images are scanned in CI (pip-audit, npm audit, image scanner); critical vulnerabilities block release; high fixed within 30 days. | No open critical at release | CI reports | Must Have |
| NFR-SEC-015 | File uploads restricted by type allow-list (PDF, JPEG, PNG) and size (proposed 10 MB), content verified, stored outside web root and served only via authorised endpoints. | Disallowed files rejected | Upload tests | Must Have |
| NFR-SEC-016 | An independent security assessment (penetration test or equivalent review) is performed before production go-live and after major releases. | No unresolved critical/high findings | Assessment report | Should Have |

## 7.3 Reliability and Availability

Infrastructure assumption for the proposed target: a single production application host and a managed or well-maintained PostgreSQL instance with daily backups and point-in-time recovery, monitored 24/7 by automated checks, with business-hours technical support. Higher availability (e.g., 99.9 %) would require redundant hosts and database replication at additional cost.

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-REL-001 | Proposed monthly availability of 99.5 % (excluding announced maintenance windows), measured at the health endpoint. | ≥ 99.5 % per month (≈ 3.6 h maximum unplanned downtime) | External uptime monitoring | Should Have |
| NFR-REL-002 | Multi-step operations (reservation confirmation, check-in, check-out, payment with allocation, refund, night audit per room) execute in single ACID transactions; partial financial or booking updates are impossible. | No partial records after injected failures | Fault-injection integration tests | Must Have |
| NFR-REL-003 | After an unexpected restart, services recover automatically within 5 minutes; interrupted background jobs resume or are marked failed for retry. | ≤ 5 min | Restart tests | Should Have |
| NFR-REL-004 | Booking, check-in/out, payment, refund and reversal requests accept an Idempotency-Key; repeated requests within 24 hours return the original result without duplicates. | Single effect per key | Replay tests | Must Have |
| NFR-REL-005 | The frontend retries idempotent requests after temporary network interruption and preserves unsaved form input; users are informed of the request state. | No data loss on brief disconnects (≤ 60 s) | Network-throttling tests | Should Have |
| NFR-REL-006 | Failures of external integrations (email, SMS, payment gateway, channel manager) do not roll back committed business transactions; they are queued, retried with back-off and alerted. | Business records intact | Integration fault tests | Must Have |
| NFR-REL-007 | A documented manual fallback procedure exists for front desk operation during an outage, with controlled re-entry afterwards. | Procedure approved and rehearsed | Drill | Should Have |

## 7.4 Data Integrity

The following integrity rules are enforced by the backend and the database, never by the user interface alone.

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-INT-001 | Every table has a primary key; all relationships use foreign keys with ON DELETE RESTRICT unless explicitly justified. | Schema review | DB tests | Must Have |
| NFR-INT-002 | Unique constraints protect room numbers per property, booking references, invoice/receipt/credit-note numbers per series, usernames and employee numbers. | Violations rejected | Constraint tests | Must Have |
| NFR-INT-003 | CHECK constraints enforce departure > arrival, non-negative amounts where applicable, positive quantities, valid status values and currency codes. | Violations rejected | Constraint tests | Must Have |
| NFR-INT-004 | Overlapping active room assignments are prevented by a GiST exclusion constraint; room-type inventory cannot exceed sellable capacity (CHECK) under concurrent load. | Zero overlaps in 1,000-iteration concurrency test | Concurrency tests | Must Have |
| NFR-INT-005 | Monetary values use exact decimal types (NUMERIC in PostgreSQL, Decimal in Python, decimal strings in JSON); no floating point. | No float in money paths | Code review; static checks | Must Have |
| NFR-INT-006 | Folio, invoice and guest balances are derived from transactions; a daily integrity job recomputes balances and verifies that allocations do not exceed payments and invoices equal their lines, alerting on any difference. | Zero unexplained differences | Injected discrepancy test | Must Have |
| NFR-INT-007 | Room occupancy and reservation status are updated in the same transaction as check-in, check-out and room moves. | No inconsistent states | Integration tests | Must Have |
| NFR-INT-008 | Audit log rows cannot be updated or deleted by the application database role. | UPDATE/DELETE denied | DB privilege test | Must Have |
| NFR-INT-009 | Corrections to posted financial records are only possible through linked reversal, void (pre-invoice) or credit-note records with reason and approver. | As stated | API tests | Must Have |

## 7.5 Usability

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-USA-001 | Consistent navigation: sidebar, header with notifications and profile, breadcrumbs; the same patterns for lists, forms and dialogs in every module. | Heuristic review: no major inconsistencies | UX review; UAT | Must Have |
| NFR-USA-002 | A trained receptionist completes check-in of a reservation with pre-assigned room in ≤ 2 minutes and a walk-in check-in in ≤ 4 minutes. | Median times in UAT with ≥ 3 users | Timed UAT | Should Have |
| NFR-USA-003 | A trained receptionist completes check-out with one payment and invoice printing in ≤ 2 minutes. | Median ≤ 2 min | Timed UAT | Should Have |
| NFR-USA-004 | Validation messages appear next to the field, in the user’s language, and preserve entered data. | All forms comply | UI tests | Must Have |
| NFR-USA-005 | Dates display as DD/MM/YYYY (configurable) and amounts with currency code/symbol and correct minor units in every screen and document. | All outputs comply | UI and document tests | Must Have |
| NFR-USA-006 | Destructive or financial actions (cancel, void, refund, check-out, block room) require a confirmation dialog summarising the effect. | All such actions comply | UI review | Must Have |
| NFR-USA-007 | Statuses are shown with consistent text labels and colours (never colour alone). | All badges comply | UI review | Must Have |
| NFR-USA-008 | Core front-office tasks are operable by keyboard (shortcuts for search, new reservation, check-in, payment). | Keyboard-only completion of core tasks | Manual test | Should Have |
| NFR-USA-009 | Forms and tables meet the proposed accessibility target WCAG 2.2 AA for labels, contrast, focus and error identification. | No critical axe-core violations | Automated scan + manual review | Should Have |

## 7.6 Scalability

| Dimension | Initial deployment (proposed) | Future target (design capability) |
| --- | --- | --- |
| Rooms | up to 150 | up to 1,000 per property |
| Properties | 1 | up to 20 (Phase 3) |
| Concurrent staff users | 30 | 300 across properties |
| Reservations per year | 15,000 | 300,000 |
| Guest profiles | 20,000 | 1,000,000 |
| Folio lines per year | 500,000 | 10,000,000 |
| Data retention online | 5 years | 10 years |

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-SCL-001 | The initial deployment meets NFR-PERF targets at the initial figures with 3 years of history. | Targets met | Load test | Must Have |
| NFR-SCL-002 | The application tier is stateless so additional API instances can be added behind a load balancer without code changes. | Two-instance test passes | Deployment test | Should Have |
| NFR-SCL-003 | All property-owned tables include hotel_id and queries are property-scoped, enabling multi-property operation without schema redesign. | Design review; test with two properties | DB and API tests | Should Have |
| NFR-SCL-004 | Large transactional tables (folio_charges, audit_logs, inventory_transactions) support partitioning by date without application changes. | Partition keys present | Design review | Could Have |
| NFR-SCL-005 | Reporting queries can be directed to a read replica when configured. | Configuration switch | Test | Could Have |

## 7.7 Maintainability

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-MNT-001 | Modular architecture: backend modules aligned with Section 6 (routers, schemas, services, repositories); business logic only in services. | Code review | Architecture review | Must Have |
| NFR-MNT-002 | Reusable UI components (tables, forms, dialogs, badges, date pickers) in a shared component library. | Component inventory | Code review | Must Have |
| NFR-MNT-003 | Coding standards enforced in CI: Ruff/Black and mypy (Python); ESLint/Prettier and TypeScript strict (frontend). | Zero lint/type errors on main | CI | Must Have |
| NFR-MNT-004 | OpenAPI documentation generated by FastAPI with descriptions and examples; typed frontend client generated from it. | All endpoints documented | Review | Must Have |
| NFR-MNT-005 | All schema changes via versioned Alembic migrations, reviewed and tested; no manual production schema changes. | Release checklist | Audit of releases | Must Have |
| NFR-MNT-006 | Automated tests: ≥ 80 % backend line coverage overall; 100 % of pricing, tax, balance, availability and currency-conversion functions. | Coverage thresholds | CI coverage | Must Have |
| NFR-MNT-007 | Centralised error handling maps domain errors to a standard error format (RFC 9457) with codes. | All endpoints comply | API tests | Must Have |
| NFR-MNT-008 | Environment-based configuration; the same build artefact runs in test and production. | As stated | Deployment review | Must Have |
| NFR-MNT-009 | Git with protected main branch, pull-request review and conventional commit messages; technical documentation (architecture, setup, runbooks) kept in the repository. | As stated | Repository review | Must Have |

## 7.8 Compatibility

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-CMP-001 | Supported desktop browsers: latest two major versions of Chrome, Edge and Firefox on Windows 10/11 and macOS; Safari latest two versions on macOS. | Core workflows pass | Cross-browser tests | Must Have |
| NFR-CMP-002 | Tablets (iPadOS Safari, Android Chrome, ≥ 768 px) support housekeeping, maintenance and dashboard screens fully and front-office screens in read/write mode. | Workflows pass | Device tests | Should Have |
| NFR-CMP-003 | Mobile browsers (≥ 360 px) support housekeeping task updates, maintenance updates and portal booking. | Workflows pass | Device tests | Should Have |
| NFR-CMP-004 | Excel exports open in Microsoft Excel 2016+ and LibreOffice without repair prompts, with numeric and date cells typed correctly. | As stated | Open tests | Must Have |
| NFR-CMP-005 | PDF invoices, receipts and reports print correctly on A4 office printers and receipts on 80 mm thermal printers (if configured) via browser printing, with embedded Khmer fonts. | No clipping; Khmer rendered correctly | Print tests | Must Have |

## 7.9 Backup and Disaster Recovery

Final RPO/RTO depend on budget and hosting (D-10). The values below are proposed initial targets.

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-BKP-001 | Automated full database backup at least daily, plus continuous WAL archiving for point-in-time recovery. | Daily success; WAL lag ≤ 15 min | Backup logs | Must Have |
| NFR-BKP-002 | File storage (documents, scans, generated PDFs) backed up daily. | Daily success | Backup logs | Must Have |
| NFR-BKP-003 | Backups encrypted (AES-256 or provider equivalent); at least one copy in a separate location/account not accessible with production credentials. | Verified | Configuration review | Must Have |
| NFR-BKP-004 | Retention: daily 30 days, weekly 12 weeks, monthly 12 months; longer for year-end per V-03. | Inventory matches | Review | Should Have |
| NFR-BKP-005 | Backup failures and missing backups (> 26 h) raise alerts to the administrator. | Alert within 1 h of failure | Alert test | Must Have |
| NFR-BKP-006 | Proposed RPO: 15 minutes with WAL archiving (24 hours if only daily backups are affordable). | Measured in restore test | Restore test | Must Have |
| NFR-BKP-007 | Proposed RTO: 4 hours to restore service on replacement infrastructure. | Measured in restore test | DR exercise | Must Have |
| NFR-BKP-008 | Restore procedures documented and tested at least quarterly; disaster recovery exercise at least annually. | Test reports recorded | Test records | Must Have |

## 7.10 Privacy and Compliance

Applicable Cambodian legal and regulatory requirements (V-03 to V-05, V-09) must be verified; the controls below are good practice and do not claim legal compliance.

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-PRIV-001 | Data minimisation: only configured required guest and employee fields are mandatory; optional sensitive fields can be disabled. | Field-purpose register approved | Review | Must Have |
| NFR-PRIV-002 | Access to guest identification and contact data is restricted by permission and masked elsewhere; full views and exports are audited. | Authorisation tests pass | Tests | Must Have |
| NFR-PRIV-003 | Data exports of personal data are limited to authorised roles, watermarked with user and time, and audited. | As stated | Export tests | Must Have |
| NFR-PRIV-004 | Retention periods are configurable per data category; personal data past retention is anonymised or deleted by an approved, audited process while preserving required financial records. | Retention job test passes | Tests | Should Have |
| NFR-PRIV-005 | Backups containing personal data are encrypted and access-controlled. | Verified | Review | Must Have |
| NFR-PRIV-006 | Non-production environments use synthetic or anonymised data only. | No real guest data outside production | Review | Must Have |

## 7.11 Observability

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-OBS-001 | Structured JSON application logs with timestamp, level, request ID, user ID, module and message; no passwords, card data, tokens or full ID numbers. | Log review passes | Log inspection | Must Have |
| NFR-OBS-002 | API error logs include endpoint, status, error code and request ID; 5xx rate alert above 2 % over 5 minutes. | Alert test | Monitoring test | Must Have |
| NFR-OBS-003 | Database monitoring: connections, slow queries, disk usage (alert at 80 %), replication/backup status. | Dashboards and alerts configured | Review | Should Have |
| NFR-OBS-004 | Performance monitoring: request duration percentiles per endpoint reviewed weekly against NFR-PERF. | Report available | Review | Should Have |
| NFR-OBS-005 | Authentication monitoring: alerts on repeated failed logins (e.g., > 20/min) and lockouts. | Alert test | Test | Must Have |
| NFR-OBS-006 | Integration failure, night audit failure and backup failure alerts are sent to administrators in-app and by email (if configured). | Alert within 15 min | Fault tests | Must Have |
| NFR-OBS-007 | Health endpoints /health/live and /health/ready (database connectivity) monitored every minute. | Monitoring active | Review | Must Have |

## 7.12 Localization

| ID | Requirement | Measurable Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-LOC-001 | All interface text is externalised and available in English and Khmer; users switch language without reloading data. | 100 % of UI strings translated before go-live | Translation coverage check | Must Have |
| NFR-LOC-002 | Unicode (UTF-8) is used end-to-end: frontend, API, PostgreSQL (UTF8 encoding), exports and PDFs; Khmer text is stored NFC-normalised and searchable. | Round-trip and search tests pass | Tests | Must Have |
| NFR-LOC-003 | Khmer text displays with a Khmer-capable web font and prints in PDFs with embedded licensed Khmer fonts and correct complex-script shaping. | Matches approved reference output | Visual tests | Must Have |
| NFR-LOC-004 | USD and KHR supported with configurable exchange rates and currency-specific rounding (USD 0.01; KHR 1, cash rounding configurable). | Calculation tests pass | Unit tests | Must Have |
| NFR-LOC-005 | Date and time formats and the hotel time zone (default Asia/Phnom_Penh) are configurable; timestamps stored in UTC. | No date shifts across time zones | Tests | Must Have |
| NFR-LOC-006 | Telephone numbers stored in E.164 and displayed in local Cambodian format for +855 numbers; international numbers supported. | Formatting tests pass | Tests | Must Have |
| NFR-LOC-007 | Addresses support Cambodian structure (house/street, village, commune/sangkat, district/khan, province/city) and free-form international addresses. | Forms support both | UI tests | Should Have |

# 8. Business Rules

Business rules are policy and integrity constraints independent of implementation. Rules whose parameters depend on hotel policy are configurable, and values marked for verification (Section 5.4) must be confirmed before go-live. No rule has yet been approved by the hotel.

| ID | Rule | Description | Rationale | Modules Affected |
| --- | --- | --- | --- | --- |
| BR-001 | Unique room numbers | A room number is unique within a hotel property (and building, if building-level numbering is configured). Room numbers of deactivated rooms are not reused for different physical rooms. | Prevents ambiguous assignments and billing to the wrong room. | ROOM, RES, FO |
| BR-002 | Valid stay dates | Departure date must be later than arrival date; a new reservation cannot have an arrival date before the current business date (walk-ins arrive on the current business date); stay length must not exceed the configured maximum (proposed default 90 nights). | Prevents impossible or erroneous stays. | RES, FO, PORTAL |
| BR-003 | No conflicting room assignments | A physical room cannot be assigned to two active reservations or stays (statuses Confirmed, Guaranteed, Checked-in, and Tentative if D-07 says so) whose night ranges overlap. Night ranges are half-open: [arrival, departure). Enforced by a database exclusion constraint. | Eliminates double booking (BO-01). | RES, FO, ROOM |
| BR-004 | Availability verified when saving | Room-type availability is re-checked inside the same database transaction that saves or modifies a reservation, using row-level locks on the room-type inventory rows for each affected night; a reservation is saved only if every night has availability. | Frontend checks can be stale under concurrent use. | RES, PORTAL |
| BR-005 | Occupancy limits | Adults ≤ room type maximum adults; children ≤ maximum children; adults + children ≤ maximum occupancy plus permitted extra beds. Infants (age bands configurable) may be excluded from counts by policy. | Safety and pricing accuracy. | ROOM, RES, FO |
| BR-006 | Reservation modification | Changes to dates, room type, room or occupancy re-validate availability (BR-004) and re-price according to the rate rules unless the booked rate is locked; checked-in reservations may change only departure date, room (room move) and guest details; all changes are recorded in status/change history. | Keeps price and inventory consistent. | RES, FO |
| BR-007 | Cancellation | Cancellation requires a reason; the cancellation policy attached at booking determines any fee (by days before arrival); the fee is posted as a charge only when policy and authorisation allow; cancelled reservations release inventory immediately. | Fair and consistent policy application. | RES, BILL, PORTAL |
| BR-008 | Deposits | Deposits are payments linked to a reservation; on check-in they are transferred to the guest folio; on cancellation or no-show they are refunded, retained as a cancellation/no-show fee, or held as credit according to policy and authorisation. | Deposits are not revenue until earned. | RES, BILL |
| BR-009 | No-show processing | A Confirmed or Guaranteed reservation not checked in by the configured cut-off (default: night audit of the arrival date) becomes No-show; inventory for remaining nights is released; any no-show fee is applied per policy with authorisation. | Accurate inventory and policy enforcement. | RES, FO, BILL |
| BR-010 | Room rate determination | The nightly rate for a room type and rate plan is determined by precedence: special-date rate → seasonal rate → weekend rate → standard rate. Extra-person charges apply per configured occupancy thresholds. The rate determined at booking is stored per night on the reservation. | Deterministic pricing. | ROOM, RES, BILL |
| BR-011 | Seasonal and special-date pricing | Within one rate plan and room type, seasonal periods must not overlap; special dates must not overlap; changes apply only to reservations created or re-priced after the change. | Unambiguous rates. | ROOM |
| BR-012 | Discounts and approval limits | Discounts (percentage or amount) require a reason; a user may apply discounts only up to their role limit; larger discounts require approval by an authorised user other than the requester; a discount cannot make a charge negative. | Revenue protection. | RES, BILL |
| BR-013 | Taxes and service charges | Taxes and service charges are configurable definitions (name, rate, applicable charge categories, inclusive or exclusive, calculation order, effective dates). They are calculated per charge line, rounded per line to the currency minor unit, and stored with the rate and definition version used. Actual taxes and rates must be verified (V-01). | Correct invoices; no invented tax rates. | BILL, CFG, RPT |
| BR-014 | Partial and multiple payments | A folio or invoice may receive any number of payments of any configured method until the balance is zero; each payment is allocated to a folio/invoice; overpayments become guest credit to be refunded or applied. | Real-world payment patterns. | BILL |
| BR-015 | Outstanding balance | Folio balance = Σ charges (net of discounts) + Σ taxes and service charges − Σ payments applied (including transferred deposits) + Σ refunds paid ± Σ approved adjustments. Balances are derived from transactions, never edited directly. | Financial accuracy (BO-03). | BILL, FO, RPT |
| BR-016 | Refund approval | Refunds require a reason and approval by an authorised user other than the requester; a refund cannot exceed the net amount paid on the folio/reservation (payments − previous refunds). | Fraud prevention. | BILL |
| BR-017 | Invoice and receipt numbering | Invoice, receipt and credit-note numbers are system-generated, unique, sequential per series and never reused; voided documents remain stored and numbered. Format and legal content must be verified (V-02). | Traceability and tax compliance support. | BILL, CFG |
| BR-018 | Cleaning and inspection | On check-out a room becomes Vacant–Dirty; it becomes sellable for same-day arrival only after cleaning is completed and, if inspection is mandatory (D-14), after supervisor inspection marks it Inspected. | Guests never receive uncleaned rooms (BO-05). | HK, FO, ROOM |
| BR-019 | Maintenance room blocking | A room may be set Out of Order (OOO, removed from inventory) or Out of Service (OOS, sellable with caution) for a date range with a reason; OOO cannot start while the room is occupied unless a room move is completed; existing reservations assigned to the room for affected nights must be reassigned before the block is saved; OOO rooms are excluded from availability and from available-room counts. | Prevents selling unusable rooms. | MNT, ROOM, RES, RPT |
| BR-020 | Role-based financial permissions | Posting charges, applying discounts, recording payments, voids, refunds, adjustments and exchange-rate changes each require a specific permission and, where defined, an amount limit. | Least privilege. | USER, BILL |
| BR-021 | USD and KHR handling | Each hotel has one base currency (provisionally USD). Charges are posted in the base currency. Payments may be received in any enabled currency; the system records the tendered currency, tendered amount, the exchange rate in effect at the time of payment and the base-currency equivalent. Rounding: USD to 0.01; KHR to whole riel, and cash KHR to a configurable unit (e.g., 100 riel) with the difference recorded as a rounding line. Exchange rates never change after a transaction is posted. | Correct mixed-currency settlement. | BILL, CFG, RPT |
| BR-022 | Guest data privacy | Identification numbers and document images are sensitive: encrypted at rest, masked in lists, visible in full only to permitted roles, and every full view or export is audited; collection limited to configured required fields (V-04, V-05). | Protect guests (BO-08). | GUEST, FO, AUD |
| BR-023 | Inventory adjustments | Stock adjustments require a reason; adjustments above a configured value require approval; stock cannot become negative unless negative stock is explicitly enabled. | Stock accuracy. | INV |
| BR-024 | Correction and reversal | Posted financial transactions (charges, payments, refunds, invoices) are never physically deleted or edited. A charge may be voided only before the folio is invoiced and with permission; otherwise corrections are made by reversing entries, adjustments or credit notes, each linked to the original with reason and approver. | Audit trail and integrity. | BILL, SVC, AUD |
| BR-025 | Date and time consistency | Timestamps are stored in UTC and displayed in the hotel time zone; the business date advances only through night audit; transactions are tagged with both timestamp and business date. | Consistent reporting periods. | All |
| BR-026 | Check-in conditions | Check-in is allowed only if: the reservation is Confirmed/Guaranteed and arrival date = business date (earlier arrival needs early check-in rules; later dates not allowed); a specific eligible room is assigned (correct type or approved upgrade, Vacant, Clean/Inspected, not OOO, no conflicting assignment); required guest identification is recorded; deposit/guarantee policy is satisfied or overridden by an authorised user. | Prevents invalid occupancy. | FO, RES, HK |
| BR-027 | Check-out conditions | Check-out is allowed only if all charges (including the final night and late check-out charge) are posted and the folio balance is zero, or the remaining balance is transferred to an approved accounts-receivable (company) account by an authorised user. | No unpaid departures. | FO, BILL |
| BR-028 | Occupancy status transitions | Occupancy changes to Occupied only by check-in and to Vacant only by check-out or room move; housekeeping status changes only through housekeeping actions or check-out. | Separation of status dimensions. | FO, HK, ROOM |
| BR-029 | Night audit | Night audit runs once per business date, posts one room charge (with taxes/service charges) per occupied room per night, processes no-shows, checks open shifts, and advances the business date; re-running for the same date posts nothing twice. | Revenue accuracy and idempotency. | BILL, FO, RES |
| BR-030 | Early check-in and late check-out | Early check-in before the standard time and late check-out after the standard time are subject to availability and configurable charges (none, fixed, percentage of nightly rate, or full night); waivers require permission. | Consistent policy. | FO, BILL |
| BR-031 | Group reservations | A group reservation has a master record with one or more room lines; a group block may hold inventory until a release date, after which unpicked rooms return to inventory; billing may be individual, master folio, or split per configuration. | Group handling. | RES, BILL |
| BR-032 | Room move | A room move requires an eligible target room (BR-026 room conditions), records the move time and reason, keeps the rate unless an authorised rate change is applied, and sets the old room Vacant–Dirty. | Traceable moves. | FO, HK |
| BR-033 | Expense approval | Expenses above the requester’s limit require approval by a different authorised user; rejected expenses keep their history; approved expenses are corrected only by reversal entries. | Cost control (BO-07). | EXP |
| BR-034 | Purchasing controls | Purchase orders require approval above a configured amount; goods received cannot exceed ordered quantities unless approved; receipts update stock and cost. | Purchasing control. | INV |
| BR-035 | Inventory valuation | Inventory is valued using the configured method (proposed weighted average cost, D-13); cost of issues uses the current average cost. | Consistent valuation. | INV, RPT |
| BR-036 | Service charge posting | Service charges can be posted only for enabled outlets/services, to the folio of an in-house guest (or to a configured non-resident/walk-in account), with service staff limited to their outlet. | Prevents mis-posting. | SVC, BILL |
| BR-037 | Separation of duties | The approver of a discount above limit, refund, void after shift close, adjustment, expense, stock adjustment or permission change must differ from the requester. | Fraud prevention (BO-08). | USER, BILL, EXP, INV |
| BR-038 | Audit records | Audit records are written in the same transaction as the audited change, contain actor, timestamp, action, entity, before/after values (masked where sensitive), reason and request ID, and cannot be modified or deleted by any application user. | Accountability. | AUD |
| BR-039 | Password and session policy | Passwords meet the configured policy (proposed minimum 12 characters, breached-password check); accounts lock after 5 consecutive failures for 15 minutes (configurable); sessions expire after configured idle time (proposed 30 minutes, front desk configurable). | Account security. | USER |
| BR-040 | Guest portal access | Portal users can view and modify only their own profile and reservations; online bookings follow the same availability, rate and policy rules as staff bookings; if prepayment is required, the reservation is confirmed only after successful payment confirmation from the gateway. | Public access safety. | PORTAL |
| BR-041 | Cashier shifts | Payments and refunds by front-desk users are recorded within the user’s open cashier shift; closing a shift requires counting cash per currency; differences above tolerance require manager approval. | Cash control. | BILL |
| BR-042 | Complimentary and house-use rooms | Complimentary and house-use stays require approval and a reason; their room revenue is zero; their treatment in occupancy and ADR follows configuration (D-15) and is stated on reports. | Transparent metrics. | RES, RPT |
| BR-043 | Duplicate guest prevention | Before creating a guest, the system searches for matches on ID document number, phone, email, and name + date of birth; exact ID-number matches cannot be duplicated without authorised override. | One profile per guest. | GUEST |
| BR-044 | Exchange-rate maintenance | Only authorised users can enter exchange rates; each rate has an effective date-time; rates are never edited after use—corrections create a new rate effective from the correction time. | Traceable conversions. | CFG, BILL |
| BR-045 | No overbooking by default | Room-type availability may not go below zero unless overbooking is explicitly enabled with a per-type limit (D-08) by the Owner/GM. | Avoid walking guests. | RES |
| BR-046 | Tentative reservations | Tentative reservations have an option (expiry) date-time; if unconfirmed by then they are cancelled automatically; whether they consume inventory is configurable (D-07). | Inventory clarity. | RES |

# 9. Use Cases and User Workflows

## 9.1 Use Case Overview

| ID | Use Case | Primary Actor | Key Requirements |
| --- | --- | --- | --- |
| UC-01 | Administrator creates a user account | SYSADMIN | FR-USER-001 to 009 |
| UC-02 | Manager registers a new room | GM | FR-ROOM-005, 006, 007 |
| UC-03 | Receptionist creates a reservation | RECEPT | FR-RES-001 to 017 |
| UC-04 | Receptionist processes a walk-in guest | RECEPT | FR-RES-003, FR-FO-006 |
| UC-05 | Guest reserves a room online | GUEST | FR-PORTAL-003 to 008 |
| UC-06 | Receptionist modifies a reservation | RECEPT | FR-RES-018, 019 |
| UC-07 | Receptionist cancels a reservation | RECEPT | FR-RES-020, 021 |
| UC-08 | Receptionist checks in a guest | RECEPT | FR-FO-001 to 012 |
| UC-09 | Housekeeping cleans and releases a room | HKSTAFF, HKSUP | FR-HK-002 to 007 |
| UC-10 | Receptionist adds service charges to a guest folio | RECEPT | FR-BILL-003, FR-SVC-006 |
| UC-11 | Accountant records a partial payment | ACCT | FR-BILL-007, 010, 012 |
| UC-12 | Receptionist completes guest checkout | RECEPT | FR-FO-014 to 019, FR-BILL-013 |
| UC-13 | Accountant processes an authorised refund | ACCT, GM | FR-BILL-017 |
| UC-14 | Maintenance staff blocks a room | MAINT, FOM | FR-MNT-005, 006, 007 |
| UC-15 | Manager generates a monthly revenue report | GM | FR-RPT-009, 010, 023 |

## 9.2 End-to-End Guest Stay Workflow

Figure 4. End-to-End Guest Stay Workflow

## 9.3 Use Case Specifications

### UC-01 Administrator Creates a User Account

| Element | Description |
| --- | --- |
| Name | Create a user account |
| Primary actor | System Administrator |
| Supporting actors | Hotel Manager (approves sensitive roles), new user |
| Preconditions | Administrator signed in with user.manage; employee record exists (optional) |
| Trigger | New staff member needs system access |
| Main success scenario | 1. Administrator opens Users → New. 2. Enters username, display name, email, phone, language; links the employee record. 3. Selects role(s) (e.g., Receptionist). 4. System validates uniqueness, prevents self-assignment, saves the account as Pending and writes audit entries. 5. System sends an invitation link (or shows a one-time temporary password). 6. User sets a compliant password and the account becomes Active. |
| Alternative flows | A1: Role is sensitive (Accountant, Manager) — system requires a reason and notifies the Owner/GM. A2: Copy an existing user’s roles. |
| Exception flows | E1: Username exists — error, nothing saved. E2: Invitation expired — administrator re-sends. E3: Weak password — rejected per BR-039. |
| Postconditions | Active account with intended roles; audit trail recorded |
| Related requirements | FR-USER-001, 003, 005, 006, 007, 009, 014; BR-037, BR-039 |
| Acceptance criteria | AT-USER-03, AT-USER-02 |

### UC-02 Manager Registers a New Room

| Element | Description |
| --- | --- |
| Name | Register a new room |
| Primary actor | Hotel Manager |
| Supporting actors | Housekeeping Supervisor (initial status) |
| Preconditions | Room type, building and floor exist |
| Trigger | New or renovated room ready for sale |
| Main success scenario | 1. Manager opens Rooms → New. 2. Enters room number, type, floor, features. 3. System validates uniqueness (BR-001) and saves with inventory Active, housekeeping Dirty, occupancy Vacant. 4. Room inventory rows for future nights are increased. 5. Housekeeping prepares and inspects the room before first sale. |
| Alternative flows | A1: Bulk creation for a floor range. A2: Room created Inactive until opening date. |
| Exception flows | E1: Duplicate number — rejected. E2: Room type inactive — rejected. |
| Postconditions | Room available in inventory and room board |
| Related requirements | FR-ROOM-005, 006, 007, 015, 018 |
| Acceptance criteria | AT-ROOM-01 |

### UC-03 Receptionist Creates a Reservation

| Element | Description |
| --- | --- |
| Name | Create a reservation |
| Primary actor | Receptionist (or Reservation Officer) |
| Supporting actors | Guest (phone/email), FOM (discount approval) |
| Preconditions | Rates and policies configured |
| Trigger | Guest requests a booking |
| Main success scenario | 1. Receptionist enters dates, adults and children. 2. System returns available room types with nightly and total prices. 3. Receptionist selects type and rate plan. 4. Searches and links existing guest (or creates new). 5. Optionally assigns a room. 6. Records deposit if required. 7. Confirms; system re-checks availability under lock, saves, generates booking reference, writes audit and queues confirmation. 8. Confirmation printed or sent. |
| Alternative flows | A1: Group reservation with several room lines. A2: Tentative with option date. A3: Discount above limit sent for approval. |
| Exception flows | E1: Availability taken by another user — 409 with alternatives. E2: Room assignment conflict — room unassigned, reservation kept by type. E3: Network retry — idempotency returns original reservation. |
| Postconditions | Reservation Confirmed (or Guaranteed); inventory reduced; deposit receipt issued |
| Related requirements | FR-RES-001, 002, 006–017, 025; FR-BILL-010 |
| Acceptance criteria | AT-RES-01, AT-RES-02, AT-RES-04, AT-RES-05, AT-RES-06 |

Figure 5. UC-03 Receptionist Creates a Reservation

### UC-04 Receptionist Processes a Walk-in Guest

| Element | Description |
| --- | --- |
| Name | Walk-in check-in |
| Primary actor | Receptionist |
| Supporting actors | Guest |
| Preconditions | Business date open; cashier shift open |
| Trigger | Guest arrives without reservation |
| Main success scenario | 1. Receptionist searches availability for tonight. 2. Selects type and an eligible clean room. 3. Records guest and ID. 4. Collects payment/deposit per policy. 5. Confirms; system creates reservation and check-in in one workflow, sets room Occupied, creates folio. 6. Registration card printed for signature. |
| Alternative flows | A1: Guest is a returning guest — profile linked. |
| Exception flows | E1: No clean room of requested type — offer other types or wait for housekeeping. |
| Postconditions | In-house stay with folio |
| Related requirements | FR-RES-003, FR-FO-004, 005, 006, 008–012 |
| Acceptance criteria | AT-FO-01, AT-FO-03 |

### UC-05 Guest Reserves a Room Online (optional module)

| Element | Description |
| --- | --- |
| Name | Online reservation |
| Primary actor | Guest |
| Supporting actors | Payment gateway; Reservation Officer |
| Preconditions | Portal enabled; public rate plans; gateway integrated if prepayment required |
| Trigger | Guest visits the hotel website |
| Main success scenario | 1. Guest searches dates/occupancy. 2. Selects room type and rate; sees policies. 3. Signs in or enters details. 4. System places a temporary inventory hold. 5. Guest pays via hosted gateway page. 6. Gateway sends signed confirmation. 7. System confirms the reservation and emails confirmation. |
| Alternative flows | A1: Pay at hotel (no prepayment) — confirmed immediately per policy. |
| Exception flows | E1: Payment fails/abandoned — hold released after timeout; no reservation. E2: Duplicate callback — processed once (idempotent). |
| Postconditions | Reservation Confirmed/Guaranteed; payment recorded by gateway reference |
| Related requirements | FR-PORTAL-003 to 009 |
| Acceptance criteria | AT-PORTAL-01, AT-PORTAL-02 |

### UC-06 Receptionist Modifies a Reservation

| Element | Description |
| --- | --- |
| Name | Modify reservation |
| Primary actor | Receptionist |
| Supporting actors | FOM (rate override approval) |
| Preconditions | Reservation Confirmed, Guaranteed or Checked-in |
| Trigger | Guest requests a change |
| Main success scenario | 1. Receptionist opens the reservation. 2. Changes dates/room type/occupancy. 3. System checks availability for new nights under lock and re-prices per BR-006. 4. Shows old vs new total. 5. Receptionist confirms; system saves, adjusts inventory, logs history, queues modification notification. |
| Alternative flows | A1: Locked rate kept. A2: Checked-in guest extends stay (departure change only). |
| Exception flows | E1: No availability for extension — offer room move or other type. |
| Postconditions | Updated reservation and inventory; history recorded |
| Related requirements | FR-RES-018, 019; FR-NOTIF-002 |
| Acceptance criteria | AT-RES-01 (concurrency also applies) |

### UC-07 Receptionist Cancels a Reservation

| Element | Description |
| --- | --- |
| Name | Cancel reservation |
| Primary actor | Receptionist |
| Supporting actors | FOM/GM (fee waiver), Accountant (deposit refund) |
| Preconditions | Reservation Tentative, Confirmed or Guaranteed |
| Trigger | Guest cancels |
| Main success scenario | 1. Receptionist selects Cancel and enters reason. 2. System calculates fee from attached policy. 3. Receptionist confirms; status Cancelled, inventory released. 4. Fee applied against deposit with authorisation; remaining deposit refunded via UC-13 or held as credit. 5. Cancellation notice sent. |
| Alternative flows | A1: Fee waived by authorised user with reason. |
| Exception flows | E1: Reservation already checked in — cancellation not allowed. |
| Postconditions | Cancelled reservation retained with history |
| Related requirements | FR-RES-020, 021; FR-NOTIF-003 |
| Acceptance criteria | AT-RES-07 |

### UC-08 Receptionist Checks In a Guest

| Element | Description |
| --- | --- |
| Name | Check-in |
| Primary actor | Receptionist |
| Supporting actors | Guest, Housekeeping Supervisor |
| Preconditions | Reservation arriving today; shift open |
| Trigger | Guest arrives |
| Main success scenario | 1. Receptionist opens arrival list and selects reservation. 2. Verifies identity; records ID per configuration. 3. Assigns/confirms eligible room. 4. Collects deposit/guarantee. 5. Confirms check-in; system validates BR-026, records timestamp, sets room Occupied, reservation Checked-in, creates folio, transfers deposits — one transaction. 6. Registration card printed. |
| Alternative flows | A1: Early check-in with charge/waiver. A2: Upgrade with approval. |
| Exception flows | E1: Assigned room not ready — choose another eligible room or wait. E2: ID missing — check-in blocked. |
| Postconditions | Guest in-house; folio open |
| Related requirements | FR-FO-001, 003–012 |
| Acceptance criteria | AT-FO-01, AT-FO-02, AT-FO-03 |

Figure 6. UC-08 Receptionist Checks In a Guest

### UC-09 Housekeeping Cleans and Releases a Room

| Element | Description |
| --- | --- |
| Name | Clean and release room |
| Primary actor | Housekeeping Staff |
| Supporting actors | Housekeeping Supervisor, Front Office |
| Preconditions | Departure-cleaning task exists (room Vacant–Dirty) |
| Trigger | Guest check-out |
| Main success scenario | 1. Supervisor assigns the task. 2. Housekeeper starts the task (Cleaning in Progress). 3. Completes cleaning, reports any damage or lost items. 4. Marks complete (Clean). 5. Supervisor inspects and marks Inspected. 6. Room appears as ready on the room board and is eligible for check-in. |
| Alternative flows | A1: Inspection not mandatory — Clean is sufficient. A2: Rush request from front office raises priority. |
| Exception flows | E1: Inspection fails — back to Dirty with notes. E2: Maintenance issue — work order and possible OOO block (UC-14). |
| Postconditions | Room ready for sale |
| Related requirements | FR-HK-002, 004, 005, 006, 007, 009, 010 |
| Acceptance criteria | AT-HK-01, AT-HK-02, AT-HK-03 |

### UC-10 Receptionist Adds Service Charges to a Guest Folio

| Element | Description |
| --- | --- |
| Name | Post service charge |
| Primary actor | Receptionist (or Service Staff for own outlet) |
| Supporting actors | Guest |
| Preconditions | Guest in-house; service enabled |
| Trigger | Guest consumes a service (e.g., laundry) |
| Main success scenario | 1. Open folio or service order. 2. Select service product, quantity. 3. System calculates price, discounts, taxes per BR-013. 4. Confirm; charge posted with business date, user and audit. |
| Alternative flows | A1: Post to split folio (company). |
| Exception flows | E1: Wrong charge — void before invoicing (permission) or credit note after. E2: Guest checked out — late-charge workflow. |
| Postconditions | Folio balance increased |
| Related requirements | FR-BILL-003, 004, 005, 014; FR-SVC-004, 005, 006 |
| Acceptance criteria | AT-SVC-03, AT-BILL-05 |

### UC-11 Accountant Records a Partial Payment

| Element | Description |
| --- | --- |
| Name | Partial payment |
| Primary actor | Accountant (or Receptionist) |
| Supporting actors | Guest or company |
| Preconditions | Folio or invoice with balance; shift open (front desk) |
| Trigger | Payer pays part of the balance |
| Main success scenario | 1. Open folio/invoice. 2. Enter amount, currency, method, reference. 3. System converts using current rate (if non-base currency), shows base equivalent and remaining balance. 4. Confirm (idempotent); payment and allocation saved; receipt issued. |
| Alternative flows | A1: Payment in KHR with cash rounding. A2: Bank transfer recorded with bank reference and value date. |
| Exception flows | E1: Missing exchange rate — blocked. E2: Duplicate submit — single payment. |
| Postconditions | Balance reduced; receipt |
| Related requirements | FR-BILL-007, 008, 010, 011, 012, 021 |
| Acceptance criteria | AT-BILL-02, AT-BILL-03 |

### UC-12 Receptionist Completes Guest Checkout

| Element | Description |
| --- | --- |
| Name | Check-out |
| Primary actor | Receptionist |
| Supporting actors | Guest, Housekeeping |
| Preconditions | Guest in-house |
| Trigger | Guest departs |
| Main success scenario | 1. Open departure. 2. System posts any unposted nights and late check-out charge. 3. Review folio with guest. 4. Record payment(s) to zero balance. 5. Issue invoice and receipt. 6. Complete check-out: timestamp, reservation Checked-out, room Vacant–Dirty, departure-cleaning task created — one transaction. |
| Alternative flows | A1: Balance transferred to company account (authorised). A2: Early departure — policy charges per configuration. |
| Exception flows | E1: Balance not zero — check-out blocked. E2: Printer failure — invoice available for reprint/PDF. |
| Postconditions | Stay closed; room in housekeeping flow |
| Related requirements | FR-FO-014–019; FR-BILL-013, 020 |
| Acceptance criteria | AT-FO-04, AT-FO-05, AT-FO-06 |

Figure 7. UC-12 Receptionist Completes Guest Checkout

### UC-13 Accountant Processes an Authorised Refund

| Element | Description |
| --- | --- |
| Name | Refund |
| Primary actor | Accountant |
| Supporting actors | Hotel Manager (approver), Guest |
| Preconditions | Net paid > 0 on folio/reservation; refund reason (overpayment, cancellation per policy, service failure) |
| Trigger | Refund request |
| Main success scenario | 1. Accountant creates refund request with amount, method, reason. 2. System validates refund ≤ net paid. 3. Manager (different user) approves. 4. Accountant records payout with reference; refund receipt/credit note issued; balances update; audit written. |
| Alternative flows | A1: Card refund via terminal/gateway reference. |
| Exception flows | E1: Amount exceeds net paid — rejected. E2: Self-approval — rejected. |
| Postconditions | Refund recorded and traceable |
| Related requirements | FR-BILL-017; FR-USER-012; FR-AUD-005 |
| Acceptance criteria | AT-BILL-07 |

### UC-14 Maintenance Staff Blocks a Room

| Element | Description |
| --- | --- |
| Name | Block room for maintenance |
| Primary actor | Maintenance Staff (with block permission) or Front Office Manager |
| Supporting actors | Reservation Officer (reassignments) |
| Preconditions | Work order exists |
| Trigger | Room unusable (e.g., air-conditioner failure) |
| Main success scenario | 1. Open work order; select Block room. 2. Enter OOO date range and reason. 3. System checks occupancy and assignments. 4. No conflicts: block saved; inventory reduced; room board shows OOO. 5. On verified completion, block released; room → Dirty for cleaning. |
| Alternative flows | A1: OOS instead of OOO for minor issues. |
| Exception flows | E1: Room occupied — room move required first. E2: Future assignments — listed; reassign then retry. |
| Postconditions | Room excluded from availability for the block |
| Related requirements | FR-MNT-005, 006, 007 |
| Acceptance criteria | AT-MNT-01, AT-MNT-02, AT-MNT-03 |

### UC-15 Manager Generates a Monthly Revenue Report

| Element | Description |
| --- | --- |
| Name | Monthly revenue report |
| Primary actor | Hotel Manager |
| Supporting actors | Accountant |
| Preconditions | Report permission; month closed by night audits |
| Trigger | Month-end review |
| Main success scenario | 1. Open Reports → Total Hotel Revenue (RPT-10). 2. Select month. 3. System shows posted net revenue by category, taxes separately, with occupancy, ADR and RevPAR, and a reconciliation to payments and receivables. 4. Export PDF/Excel (audited). |
| Alternative flows | A1: Background generation for multi-month periods. |
| Exception flows | E1: Night audit missing for a date — report flags incomplete period. |
| Postconditions | Report delivered; export audited |
| Related requirements | FR-RPT-009, 010, 013, 023, 024, 025 |
| Acceptance criteria | AT-RPT-01, AT-RPT-03 |

# 10. Data Requirements and Database Design

## 10.1 Database Choice and Conventions

PostgreSQL is recommended: strong transactional guarantees, exclusion constraints with GiST (needed to prevent overlapping room assignments), daterange types, exact numeric arithmetic, row-level locking, JSONB for flexible attributes, full-text and trigram search for names (including Khmer), mature backup/PITR tooling and wide hosting availability.

| Convention | Rule |
| --- | --- |
| Keys | id uuid primary key (UUIDv7 recommended); business numbers (booking reference, invoice number) as separate unique columns |
| Property scope | hotel_id uuid NOT NULL on all property-owned tables (multi-property readiness) |
| Audit columns | created_at, created_by, updated_at, updated_by; row_version int for optimistic locking on editable records |
| Money | numeric(14,2) for base-currency and USD amounts; numeric(16,0) for KHR tendered amounts; currency char(3); exchange rates numeric(14,6) |
| Dates | date for stay dates/business dates; timestamptz (UTC) for events; stays as half-open daterange(arrival, departure, '[)') |
| Text | UTF-8 database encoding; NFC-normalised; name_en/name_km for bilingual names |
| Status fields | text with CHECK constraints |
| Deletion | Soft deletion (is_active / status) for master data; financial and audit records never deleted by the application |

## 10.2 Entity List (adjusted)

| Group | Entities | Adjustments to the proposed list |
| --- | --- | --- |
| Property | hotels, buildings, floors | — |
| Rooms and rates | room_types, room_type_beds, amenities, room_type_amenities, rooms, rate_plans, room_rates (standard/weekend/season/special-date rows), extra_person_rates, room_blocks, room_type_inventory | RoomRate split into typed rate rows; room_type_inventory added for concurrency-safe availability; room_blocks added for OOO/OOS/holds |
| Guests | guests, guest_identifications, guest_preferences, companies | Companies added for corporate/AR billing |
| Reservations | reservations, reservation_rooms, reservation_room_nights, room_assignments, reservation_guests, reservation_status_history, groups, group_blocks, policies | reservation_room_nights (price per night) and room_assignments (exclusion constraint) added; groups split from reservations |
| Front office | check_ins, check_outs, room_moves | RoomMove added |
| Billing | folios, folio_charges, charge_taxes, invoices, invoice_lines, payments, payment_allocations, refunds, adjustments (credit notes), cashier_shifts, exchange_rates, tax_definitions, numbering_series, night_audits, ar_accounts | Tax detail, credit notes, shifts, night audit, AR accounts added |
| Housekeeping | housekeeping_tasks, room_status_log, inspections, lost_found_items, damage_reports | Status log added for history |
| Maintenance | equipment, maintenance_work_orders, work_order_parts, preventive_schedules | — |
| Services | service_outlets, service_categories, service_products, service_orders, service_order_lines | Outlets added (enable/disable) |
| Inventory | inventory_categories, inventory_items, units, item_locations, suppliers, purchase_requests, purchase_orders, purchase_order_lines, goods_receipts, inventory_transactions | Purchase requests and receipts added |
| Expenses | expense_categories, expenses, expense_attachments | — |
| Staff | departments, positions, employees, shifts, attendance_records | — |
| Security | users, roles, permissions, user_roles, role_permissions, user_sessions, approval_requests | Sessions and approvals added |
| Support | notifications, notification_deliveries, hotel_settings, document_templates, stored_files, jobs (outbox), idempotency_keys, audit_logs | Files, outbox and idempotency added |

## 10.3 Data Dictionary — Core Entities

### hotels

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| id | uuid | Y | PK |  |
| code | varchar(20) | Y | UNIQUE |  |
| name_en / name_km | varchar(200) | Y / N |  | Legal and trading names in settings |
| base_currency | char(3) | Y |  | Provisional USD (A-07) |
| timezone | varchar(50) | Y |  | Asia/Phnom_Penh |
| business_date | date | Y |  | Advanced only by night audit |

### room_types

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| id | uuid | Y | PK |  |
| hotel_id | uuid | Y | FK hotels |  |
| code | varchar(20) | Y | UNIQUE (hotel_id, code) |  |
| name_en / name_km | varchar(100) | Y / N |  |  |
| max_adults, max_children, max_occupancy, max_extra_beds | smallint | Y | CHECK ≥ 0; max_occupancy ≥ max_adults | BR-005 |
| base_occupancy | smallint | Y |  | Occupancy included in rate |
| is_active | boolean | Y |  |  |

### rooms

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| id | uuid | Y | PK |  |
| hotel_id | uuid | Y | FK |  |
| room_number | varchar(10) | Y | UNIQUE (hotel_id, room_number) | BR-001 |
| room_type_id | uuid | Y | FK room_types |  |
| floor_id | uuid | Y | FK floors |  |
| inventory_status | text | Y | CHECK (ACTIVE, OOS, OOO, INACTIVE) | Current derived from blocks; INACTIVE manual |
| housekeeping_status | text | Y | CHECK (DIRTY, CLEANING, CLEAN, INSPECTED) |  |
| occupancy_status | text | Y | CHECK (VACANT, OCCUPIED) | Changed only by FO transactions |
| features | jsonb | N |  | View, connecting, accessible |

### room_blocks

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| id | uuid | Y | PK |  |
| room_id | uuid | Y | FK rooms |  |
| block_type | text | Y | CHECK (OOO, OOS, HOLD, HOUSE_USE) |  |
| block_range | daterange | Y | EXCLUDE (room_id =, block_range &&) WHERE active | No overlapping blocks |
| reason | text | Y |  |  |
| work_order_id | uuid | N | FK maintenance_work_orders |  |
| status | text | Y | ACTIVE, RELEASED |  |

### rate_plans and room_rates

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| rate_plans.id | uuid | Y | PK | Code, names, currency, meal plan, cancellation_policy_id, deposit_policy_id, is_public |
| room_rates.id | uuid | Y | PK |  |
| room_rates.rate_plan_id, room_type_id | uuid | Y | FK |  |
| room_rates.rate_kind | text | Y | CHECK (STANDARD, WEEKEND, SEASON, SPECIAL_DATE) | Precedence BR-010 |
| room_rates.valid_range | daterange | N | EXCLUDE overlap per (plan, type, kind) | BR-011 |
| room_rates.weekdays | smallint[] | N |  | For WEEKEND |
| room_rates.amount | numeric(14,2) | Y | CHECK ≥ 0 | Per night |

### room_type_inventory

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| room_type_id | uuid | Y | PK part |  |
| night | date | Y | PK part |  |
| sellable | smallint | Y | CHECK ≥ 0 | Rooms of type not OOO/held for the night |
| committed | smallint | Y | CHECK committed ≤ sellable + overbook_limit | Room lines holding inventory (assigned or not) |
| overbook_limit | smallint | Y | default 0 | BR-045 |

### guests and guest_identifications

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| guests.id | uuid | Y | PK |  |
| guests.first_name, last_name | varchar(100) | Y | trigram index | Latin; name_km optional |
| guests.date_of_birth | date | N |  |  |
| guests.nationality | char(2) | N | ISO 3166 |  |
| guests.phone_e164, email | varchar | N | index | Duplicate detection |
| guests.preferred_language | text | Y | en / km |  |
| guests.status | text | Y | ACTIVE, MERGED, ANONYMISED | merged_into_id FK self |
| guest_identifications.id_type | text | Y |  | Passport, national ID, other |
| guest_identifications.id_number_enc | bytea | Y |  | Encrypted (BR-022) |
| guest_identifications.id_number_hash | char(64) | Y | UNIQUE (id_type, id_number_hash) WHERE active | Keyed hash for matching |
| guest_identifications.id_last4 | varchar(4) | Y |  | Masked display |
| guest_identifications.issuing_country, expiry_date, scan_file_id |  | N |  |  |

### reservations

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| id | uuid | Y | PK |  |
| hotel_id | uuid | Y | FK |  |
| booking_ref | varchar(12) | Y | UNIQUE | Non-sequential |
| primary_guest_id | uuid | Y | FK guests |  |
| group_id | uuid | N | FK groups |  |
| company_id | uuid | N | FK companies |  |
| status | text | Y | CHECK (TENTATIVE, CONFIRMED, GUARANTEED, CHECKED_IN, CHECKED_OUT, CANCELLED, NO_SHOW) |  |
| source, market_segment | text | N |  |  |
| option_expires_at | timestamptz | N |  | Tentative |
| cancellation_policy_snapshot | jsonb | Y |  | Policy at booking |
| cancel_reason, cancelled_at, cancelled_by |  | N |  |  |

### reservation_rooms (room lines)

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| id | uuid | Y | PK |  |
| reservation_id | uuid | Y | FK |  |
| room_type_id | uuid | Y | FK | Booked type |
| rate_plan_id | uuid | Y | FK |  |
| arrival, departure | date | Y | CHECK departure > arrival | BR-002 |
| adults, children | smallint | Y | CHECK ≥ 0 | BR-005 |
| status | text | Y | mirrors reservation per line (lines can be cancelled individually in groups) |  |
| rate_locked | boolean | Y |  | BR-006 |

### reservation_room_nights

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| reservation_room_id | uuid | Y | PK part, FK |  |
| night | date | Y | PK part |  |
| rate_amount | numeric(14,2) | Y |  | BR-010 result |
| extra_person_amount | numeric(14,2) | Y |  |  |
| discount_amount | numeric(14,2) | Y | CHECK ≤ rate + extra | BR-012 |
| posted_charge_id | uuid | N | FK folio_charges | Set by night audit |

### room_assignments

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| id | uuid | Y | PK |  |
| reservation_room_id | uuid | Y | FK |  |
| room_id | uuid | Y | FK rooms |  |
| stay_range | daterange | Y | EXCLUDE USING gist (room_id WITH =, stay_range WITH &&) WHERE (is_active) | BR-003 |
| is_active | boolean | Y |  | False when unassigned/moved/cancelled |
| assigned_by, assigned_at |  | Y |  |  |

### folios, folio_charges, charge_taxes

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| folios.id | uuid | Y | PK |  |
| folios.folio_type | text | Y | GUEST, MASTER, COMPANY, NON_RESIDENT |  |
| folios.reservation_room_id / reservation_id / company_id | uuid | N | FK | One stay may have several folios (split) |
| folios.status | text | Y | OPEN, CLOSED |  |
| folio_charges.id | uuid | Y | PK | Insert-only |
| folio_charges.folio_id | uuid | Y | FK |  |
| folio_charges.charge_code, category | text | Y |  | ROOM, EXTRA_PERSON, F&B, LAUNDRY, MINIBAR, SPA, FEE, ADJUSTMENT |
| folio_charges.business_date | date | Y |  |  |
| folio_charges.quantity, unit_price, discount_amount, net_amount | numeric | Y | CHECK net_amount = round(quantity × unit_price − discount) |  |
| folio_charges.status | text | Y | POSTED, VOIDED | Void only pre-invoice (BR-024) |
| folio_charges.reverses_charge_id | uuid | N | FK self | Corrections |
| folio_charges.invoice_id | uuid | N | FK invoices | Set when invoiced |
| charge_taxes.charge_id, tax_definition_id, rate, base_amount, tax_amount |  | Y |  | BR-013 |

### invoices and invoice_lines

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| invoices.id | uuid | Y | PK |  |
| invoices.invoice_number | varchar(30) | Y | UNIQUE (hotel_id, series, invoice_number) | BR-017 |
| invoices.invoice_type | text | Y | INVOICE, CREDIT_NOTE | Credit note references original_invoice_id |
| invoices.folio_id | uuid | Y | FK |  |
| invoices.bill_to | jsonb | Y |  | Guest or company snapshot |
| invoices.net_total, tax_total, grand_total | numeric(14,2) | Y | CHECK grand_total = net_total + tax_total |  |
| invoices.status | text | Y | ISSUED, VOID (with reason, only if no payments allocated and permitted) |  |
| invoice_lines |  | Y |  | Snapshot of charges and taxes at issue |

### payments, payment_allocations, refunds

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| payments.id | uuid | Y | PK |  |
| payments.receipt_number | varchar(30) | Y | UNIQUE per series |  |
| payments.method | text | Y | FK payment_methods |  |
| payments.tendered_currency | char(3) | Y |  |  |
| payments.tendered_amount | numeric(16,2) | Y | CHECK > 0 |  |
| payments.exchange_rate_id | uuid | N | FK exchange_rates | Required if currency ≠ base |
| payments.base_amount | numeric(14,2) | Y | CHECK > 0 |  |
| payments.reference, card_last4, approval_code | varchar | N |  | No PAN (A-12) |
| payments.reservation_id / folio_id | uuid | N | FK | Deposit vs folio payment |
| payments.shift_id | uuid | N | FK cashier_shifts |  |
| payments.status | text | Y | POSTED, PENDING (gateway), REVERSED |  |
| payments.idempotency_key | uuid | Y | UNIQUE |  |
| payment_allocations.payment_id, folio_id, invoice_id, amount |  | Y | CHECK amount > 0 | Σ ≤ payment base_amount |
| refunds.id, refund_number, payment_id/folio_id, amount, method, reason, approval_request_id, status |  | Y | CHECK amount > 0 | BR-016 |

### exchange_rates and tax_definitions

| Field | Type | Req. | Key/Constraint | Notes |
| --- | --- | --- | --- | --- |
| exchange_rates.from_currency, to_currency | char(3) | Y |  | e.g., USD→KHR |
| exchange_rates.rate | numeric(14,6) | Y | CHECK > 0 |  |
| exchange_rates.effective_from | timestamptz | Y | UNIQUE (hotel, pair, effective_from) | Immutable after use (BR-044) |
| exchange_rates.source, entered_by |  | Y |  |  |
| tax_definitions.code, name, rate, is_inclusive, applies_to (categories), calc_order, compound_on (codes), effective_from, effective_to |  | Y |  | No preset values (V-01) |

### Other entities (summary)

| Entity | Purpose | Key fields and constraints |
| --- | --- | --- |
| check_ins / check_outs | Actual arrival/departure records | reservation_room_id UNIQUE per active stay; timestamp; user; registration data |
| room_moves | In-stay room changes | from_room, to_room, at, reason; new assignment created, old deactivated |
| reservation_status_history | Status and change log | reservation_id, from_status, to_status, changes jsonb, user, at |
| groups / group_blocks | Group master and inventory holds | release_date; block per type per night |
| cashier_shifts | Cash accountability | user, opened_at, closed_at, opening float per currency (jsonb), counted per currency, difference, approval |
| night_audits | End-of-day run | business_date UNIQUE, status, started/completed, counts |
| housekeeping_tasks | Cleaning work | room_id, type (DEPARTURE, STAYOVER, TOUCH_UP), status, assigned_to, timestamps |
| inspections | Supervisor checks | task_id, result, notes |
| maintenance_work_orders | Repairs | location, priority, status, assignee, costs; work_order_parts link to inventory_transactions |
| service_outlets / service_products / service_orders(+lines) | Additional services | outlet enabled flag; price with effective dates; order lines posting folio charges |
| inventory_items / inventory_transactions | Stock | item, location, quantity (signed), unit_cost, type (RECEIPT, ISSUE, ADJUSTMENT, TRANSFER, RETURN), source; insert-only |
| suppliers / purchase_orders(+lines) / goods_receipts | Purchasing | approval status; received ≤ ordered unless approved |
| expenses / expense_categories / expense_attachments | Operating expenses | amount, currency, rate, status (SUBMITTED, APPROVED, REJECTED, REVERSED), approver ≠ requester |
| employees / departments / positions / shifts | Staff | employee_number UNIQUE; optional user_id UNIQUE |
| users / roles / permissions / user_roles / role_permissions | Security | username UNIQUE; role_permissions.limit_amount/limit_percent |
| approval_requests | Generic approvals | type, entity, amount, requester, approver (CHECK approver ≠ requester), status |
| notifications / notification_deliveries | Messaging | recipient, channel, status, attempts |
| hotel_settings | Typed settings | key, value jsonb, effective_from, version |
| audit_logs | Audit | bigint PK, occurred_at, user, action, entity, entity_id, changes jsonb, reason, request_id, ip; INSERT/SELECT only |

## 10.4 Entity-Relationship Diagrams

### 10.4.1 Rooms, Reservations and Guests

Figure 8. Rooms, Reservations and Guests

### 10.4.2 Folios, Invoices, Payments and Refunds

Figure 9. Folios, Invoices, Payments and Refunds

### 10.4.3 Operations

Figure 10. Operations

### 10.4.4 Staff and Security

Figure 11. Staff and Security

## 10.5 Key Relationships

| Type | Relationship | Explanation |
| --- | --- | --- |
| One-to-one | employees ↔ users (optional) | Staff records exist without logins; a login links to at most one employee |
| One-to-one | reservation_rooms ↔ check_ins (per stay) | Each room line has at most one active check-in |
| One-to-many | guests → reservations; reservations → reservation_rooms → reservation_room_nights; folios → folio_charges; invoices → invoice_lines | Core hierarchy |
| One-to-many | rooms → room_assignments over time | A room serves many stays; exclusion constraint prevents overlaps |
| Many-to-many | guests ↔ reservation_rooms (reservation_guests) | Several guests share a room; a guest has many stays |
| Many-to-many | payments ↔ invoices/folios (payment_allocations) | One payment can settle several invoices; one invoice can be settled by several payments |
| Many-to-many | users ↔ roles; roles ↔ permissions | RBAC |

## 10.6 Reservations, Rooms, Guests, Folios, Invoices, Payments and Refunds

- Group reservations: one reservations row (with optional groups master holding group name, contact and block) and one reservation_rooms row per room booked, each with its own type, dates, occupancy, nightly prices and optional room assignment. Lines can be modified or cancelled individually. Billing arrangement: individual folios per line, a master folio for room charges, or split routing.

- Room-type reservations before allocation: a reservation_rooms row commits room-type inventory (room_type_inventory.committed) without any room_assignments row. Assignment can be made at any time before or at check-in; assignment creates a room_assignments row protected by the exclusion constraint. Unassigned lines still count in availability (Section 6.2).

- Guests: one primary guest per reservation; additional guests per room line via reservation_guests; profiles are reused across stays (no duplication).

- Folios: created at check-in per room line (plus optional master/company folios). Charges are insert-only.

- Invoices: issued from a folio; an invoice snapshots lines and totals; corrections after issue use credit notes.

- Payments: deposits link to the reservation; at check-in an allocation moves them to the folio. Multiple payments against one invoice are multiple payment_allocations rows; partial payments leave a remaining balance.

- Refunds: separate records linked to the original payment(s) and folio; approval required; never negative payments.

- Balance: computed per BR-015 from charges, taxes, allocations, refunds and adjustments.

## 10.7 Indexing Recommendations

| Purpose | Index |
| --- | --- |
| Overlap prevention and availability | GiST on room_assignments (room_id, stay_range); GiST on room_blocks (room_id, block_range); PK on room_type_inventory (room_type_id, night) |
| Arrivals/departures | B-tree on reservation_rooms (arrival), (departure), (status) |
| Guest search | GIN trigram on guests names (Latin and Khmer); B-tree on phone_e164, email; id_number_hash |
| Booking reference and documents | Unique indexes on booking_ref, invoice_number, receipt_number |
| Folios and balances | folio_charges (folio_id, status); payment_allocations (folio_id), (invoice_id) |
| Reporting | folio_charges (business_date, category); payments (business_date, method); BRIN on audit_logs (occurred_at) |
| Operations | housekeeping_tasks (status, assigned_to); maintenance_work_orders (status, priority); inventory_transactions (item_id, created_at) |

## 10.8 Concurrency and Transaction Rules

| Operation | Transaction content and locks |
| --- | --- |
| Create/modify reservation | Lock room_type_inventory rows for affected nights (ordered); check and update committed; insert/update lines and nights; insert assignment (exclusion constraint); status history; audit; outbox |
| Check-in | Lock reservation line and room; verify BR-026; insert check_in; set room OCCUPIED; reservation CHECKED_IN; create folio; deposit allocations; audit |
| Check-out | Lock folio and room; verify BR-027; insert check_out; room VACANT + DIRTY; reservation CHECKED_OUT; housekeeping task; release future inventory if early departure; audit |
| Payment / refund | Idempotency check; lock folio; insert payment/refund and allocations; shift totals; audit |
| Night audit (per room) | Per room: lock line; post room charge and taxes once (unique on reservation_room_id + night); after all rooms, advance business date |
| Room block | Lock room; check occupancy and assignments; insert block; update room_type_inventory.sellable for nights; audit |

## 10.9 Data Retention Considerations

| Data | Proposed retention (to verify — V-03, V-05) |
| --- | --- |
| Financial records (folios, invoices, payments, refunds, expenses) | Per Cambodian accounting/tax requirements (verify); proposed minimum 10 years pending verification |
| Reservations and stays | Linked to financial retention |
| Guest identification scans | Shortest period permitted by applicable requirements (verify); proposed deletion of scans after a configurable period while retaining required registration fields |
| Audit logs | Proposed 7 years (verify) |
| Application logs | 90 days |
| Backups | Per NFR-BKP-004 |

## 10.10 Migration and Schema Versioning

- All schema changes are Alembic migrations stored in Git, reviewed and applied by the deployment pipeline (never manually).

- Migrations are forward-compatible (expand → migrate data → contract) to allow rollback of application versions.

- Each migration is tested against an anonymised production-like copy before release; a backup precedes every production migration.

- Seed data (permissions, default statuses, default roles) is applied idempotently.

- Initial data migration from existing records (rooms, rates, future reservations, guest profiles, open balances) uses validated import templates with dry-run reports and reconciliation of counts and balances before go-live.

# 11. System Integrations

All integrations are optional and accessed through backend adapter modules. External services are never called inside business transactions; requests are queued through the transactional outbox (Section 15.4) so that integration failures cannot corrupt or roll back committed bookings or payments (NFR-REL-006). Credentials are stored in the secret store (NFR-SEC-009). No integration is assumed to exist until a provider is selected and contracted (DP-01, DP-02).

| ID | Integration | Purpose | Direction / Method | Phase | Key Requirements |
| --- | --- | --- | --- | --- | --- |
| INT-01 | Payment gateway (online) | Portal prepayments and deposits | Hosted payment page or tokenisation; signed webhook callbacks | 3 | No card data on HMS servers (NFR-SEC-012); idempotent webhook handling; reconciliation by gateway reference; verify provider availability in Cambodia (V-07) |
| INT-02 | Card terminal (front desk) | Card payments at the desk | Standalone terminal with manual reference entry (Phase 1); integrated terminal API if available (Phase 3) | 1 / 3 | Record terminal reference, last four digits, approval code only |
| INT-03 | Bank transfer / QR payments | Record transfers and QR payments | Manual entry with reference (Phase 1); bank/QR provider API or statement import if available | 1 / 3 | Reference required; duplicate-reference warning |
| INT-04 | Email (SMTP or email API) | Confirmations, invoices, reminders | Outbound via worker | 2 | Templates in English/Khmer; delivery status; bounce handling where supported |
| INT-05 | SMS / messaging apps | Short notifications | Provider API via worker | 2 | Unicode Khmer support and message length rules of the provider; opt-in where required |
| INT-06 | Accounting system | Export of revenue, payments, receivables, expenses | Excel/CSV export in agreed format (Phase 2); API integration if required (Phase 3) | 2 / 3 | Export totals reconcile to reports; mapping of charge codes to accounts configurable |
| INT-07 | Channel manager / OTAs | Distribute availability and rates; receive bookings | Channel manager API | 3 | Inventory push after each change; idempotent booking import; mapping of room types and rate plans |
| INT-08 | Restaurant POS | Post outlet charges to room folios | POS → HMS posting API with outlet credentials | 3 | Room/guest validation; idempotent posting; outlet scope |
| INT-09 | Door lock / key card | Key encoding at check-in | Vendor API | Future | Out of scope for Phases 1–2 |
| INT-10 | Identity/authentication (SSO) | Staff single sign-on | OIDC | Future | Optional |

Integration architecture rules: adapters implement a common interface (send, status, retry); each external call has timeout (proposed 10 s), retry with exponential back-off (max 5), circuit breaker, and logs a correlation ID; inbound webhooks verify signatures, are idempotent by provider event ID, and are processed asynchronously.

# 12. Reporting Requirements

## 12.1 Reporting Matrix

| Report ID | Report Name | Business Purpose | Required Data | Filters | Calculation Rules | Authorised Roles | Export | Priority |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RPT-01 | Daily Occupancy | Monitor tonight’s occupancy | rooms, blocks, assignments, check-ins | Date, room type | Occupancy %, rooms occupied/available/OOO, ADR, RevPAR for the night (12.2) | OWNER, GM, FOM, AUDITOR | PDF, Excel, print | Must |
| RPT-02 | Monthly Occupancy | Trend and month performance | Night-level occupancy history | Month, room type | Σ occupied room nights ÷ Σ available room nights × 100 | OWNER, GM, FOM, ACCT, AUDITOR | PDF, Excel | Must |
| RPT-03 | Room Availability | Plan sales | room_type_inventory | Date range, room type | avail(t, n) per Section 6.2 | GM, FOM, RECEPT, RESV | PDF, Excel | Must |
| RPT-04 | Arrivals | Prepare arrivals | reservation lines | Date, status, room type | Lines with arrival = date | FOM, RECEPT, RESV, HKSUP | PDF, Excel, print | Must |
| RPT-05 | Departures | Prepare departures | in-house lines, folios | Date | Lines with departure = date, with balances | FOM, RECEPT, HKSUP | PDF, Excel, print | Must |
| RPT-06 | Reservations | Booking activity | reservations | Created date or stay date, status, source, room type | Counts, room nights, estimated value (labelled estimate, not revenue) | GM, FOM, RESV | PDF, Excel | Must |
| RPT-07 | Cancellations | Analyse lost business | cancelled reservations | Cancel date, arrival date, reason | Count, room nights, fees charged; cancellation rate (12.2) | GM, FOM, RESV | PDF, Excel | Should |
| RPT-08 | No-shows | Analyse no-shows | no-show reservations | Arrival date | Count, nights, fees; no-show rate (12.2) | GM, FOM | PDF, Excel | Should |
| RPT-09 | Room Revenue | Room performance | posted ROOM and EXTRA_PERSON charges net of discounts and room corrections | Period, room type, rate plan, source | Net room revenue (excl. taxes); ADR; RevPAR | OWNER, GM, ACCT, AUDITOR | PDF, Excel | Must |
| RPT-10 | Total Hotel Revenue | Overall revenue | all posted charges by category | Period, category, outlet | Net revenue by category; taxes and service charges shown separately; gross charges optional column | OWNER, GM, ACCT, AUDITOR | PDF, Excel | Must |
| RPT-11 | Payments | Money collected | payments, refunds | Period, method, currency, user | Collected payments (base equivalents and per tendered currency); refunds; net collected | OWNER, GM, ACCT, AUDITOR | PDF, Excel | Must |
| RPT-12 | Cashier Shift | Cash accountability | shifts, payments, refunds | Shift, user, date | Expected cash per currency = opening float + cash in − cash out; counted; difference | FOM, ACCT, GM, RECEPT (own) | PDF, print | Must |
| RPT-13 | Outstanding Balances | Receivables | folios, AR accounts | As-of date, type (in-house, AR), ageing | Balance per BR-015 as of date; ageing buckets 0–30, 31–60, 61–90, > 90 days | GM, ACCT, FOM, AUDITOR | PDF, Excel | Must |
| RPT-14 | Expenses | Cost monitoring | approved expenses | Period, category, currency | Σ approved expenses (base equivalent); excludes rejected; reversals netted | OWNER, GM, ACCT | PDF, Excel | Should |
| RPT-15 | Inventory | Stock and value | items, transactions | Date, category, location | Quantity on hand; value at average cost; below-reorder list; movements | GM, INVOFF, ACCT | PDF, Excel | Should |
| RPT-16 | Housekeeping | Cleaning performance | tasks, inspections | Date range, staff | Tasks by status, average duration, failed inspections | GM, HKSUP | PDF, Excel | Should |
| RPT-17 | Maintenance | Work order performance and cost | work orders, parts, costs | Period, status, priority, room | Open/closed counts, mean time to resolve, costs, OOO room nights | GM, FOM, MAINT | PDF, Excel | Should |
| RPT-18 | Guest History | Guest relationship | guests, stays, folios | Guest, period | Stays, nights, spend (net revenue) | GM, FOM | PDF, Excel | Should |
| RPT-19 | Staff Activity | Operational activity | audit logs, tasks, postings | Period, user, department | Counts of actions by type | OWNER, GM, SYSADMIN, AUDITOR | PDF, Excel | Could |
| RPT-20 | Tax Summary | Support tax filing preparation | charge_taxes | Period, tax definition | Σ taxable base and Σ tax per definition and rate; credit notes netted (definitions per V-01) | OWNER, ACCT, AUDITOR | PDF, Excel | Must |
| RPT-21 | Profitability (operational estimate) | Management view | revenue, expenses, inventory issues | Period | Net revenue − approved expenses − inventory consumed (if recorded); labelled not an accounting statement | OWNER, GM, ACCT | PDF, Excel | Could |
| RPT-22 | Audit Log | Investigation | audit_logs | Period, user, action, entity | — | OWNER, SYSADMIN, AUDITOR | Excel | Must |

## 12.2 Measure Definitions and Calculation Methods

Reporting-period rules: stay-based measures (occupancy, room nights, ADR, RevPAR) use business dates of nights (a night belongs to the date it starts). Revenue measures use the business date on which charges were posted (night audit date for room charges). Payment measures use the business date of the payment. Refunds use the business date of the refund. Credit notes and reversals are reported in the period they are posted (closed periods are not restated).

| Measure | Definition / Formula | Notes |
| --- | --- | --- |
| Room nights available | Σ over nights in period of (total active rooms − OOO rooms that night) | OOS rooms included (configurable) |
| Room nights occupied (sold) | Σ over nights in the period of rooms occupied by checked-in stays (the departure date itself is not a night) | Complimentary/house-use per D-15 (default: excluded from sold and from ADR, shown separately) |
| Occupancy rate | Room nights occupied ÷ room nights available × 100 | One decimal place |
| Room revenue | Σ posted ROOM + EXTRA_PERSON charges − room discounts − room-charge corrections, excluding taxes and service charges | Net, posted; not reservation value, not payments |
| ADR (Average Daily Rate) | Room revenue ÷ room nights occupied (paid) | Excludes complimentary nights by default |
| RevPAR | Room revenue ÷ room nights available (= ADR × occupancy) |  |
| Total service revenue | Σ posted net charges of non-room categories (F&B, laundry, minibar, spa, other), excluding taxes |  |
| Gross charges | Net charges + taxes and service charges | Shown only where labelled |
| Payments collected | Σ base-currency equivalents of payments with status POSTED in the period (deposits included) − reversals in the period | Cash basis; not revenue |
| Refunds | Σ refunds paid in the period | Reported separately |
| Outstanding receivables | Σ balances (BR-015) of open folios and AR accounts as of the date | Point-in-time |
| Cancellation rate | Reservations (or room nights) cancelled with arrival dates in the period ÷ reservations (or room nights) booked for arrival in the period × 100 | State whether by count or room nights |
| No-show rate | No-show reservations with arrival in period ÷ (reservations due to arrive in period, excluding cancellations) × 100 |  |
| Operating expenses | Σ approved expenses (base equivalents) dated in the period − reversals | Excludes inventory purchases unless configured as expenses |

Illustrative example (illustrative numbers): November, 50 rooms × 30 nights = 1,500 room nights; OOO 60 → available 1,440; occupied paid 1,152; room revenue 69,120.00 USD → occupancy 80.0 %, ADR 60.00, RevPAR 48.00. Payments collected in November 75,300.00 (includes deposits for December stays) — this is not November revenue.

## 12.3 Report Output Requirements

- Every report shows title, measure label (e.g., “Posted net room revenue, excluding taxes”), period and filters, generation time, user, page numbers and currency.

- PDF exports embed Khmer fonts; Excel exports use typed numeric/date cells and a parameters sheet.

- Totals on screen, PDF and Excel are identical (single query/calculation service).

- Exports containing personal or financial data are audited (FR-RPT-024).

# 13. Security and Access Control

## 13.1 Security Principles

- Defence in depth: security is enforced at the network (HTTPS, firewall), application (authentication, RBAC, validation) and database (least-privilege roles, constraints, immutable audit) layers.

- Backend authority: the frontend hides unauthorised features for usability only; every API request is authorised by the backend.

- Least privilege and separation of duties: default roles grant only what is needed; requester and approver differ (BR-037).

- No card data: card payments use terminal references or gateway tokens (A-12).

- Privacy by design: sensitive guest data encrypted, masked and audited (BR-022).

## 13.2 Authentication and Sessions

| Control | Specification |
| --- | --- |
| Credentials | Username/email + password; policy per BR-039; Argon2id hashing (NFR-SEC-003) |
| MFA | TOTP for Owner, GM, Accountant, SysAdmin when enabled (NFR-SEC-001) |
| Session tokens | Short-lived access token (15 min) and rotating refresh token in HttpOnly, Secure, SameSite cookies; server-side session table enabling revocation |
| Timeouts | Idle 30 min (front desk configurable); absolute 12 h |
| Lockout | 5 failures → 15-min lock; alert on unusual patterns |
| Password reset | Single-use token ≤ 30 min; generic responses; other sessions revoked |
| Guest portal | Separate guest identity realm; email verification; guest tokens grant only guest permissions |

## 13.3 Authorisation Model

Figure 12. Authorisation Model

Permission catalogue structure: <resource>.<action> — resources include room, room_type, rate, reservation, guest, guest.id, checkin, checkout, folio, charge, payment, refund, invoice, adjustment, shift, housekeeping, maintenance, room_block, service, inventory, purchase, expense, employee, user, role, report.<id>, setting.<group>, exchange_rate, audit; actions: view, create, edit, approve, export, void, manage. Approval permissions carry limits (e.g., reservation.discount.approve ≤ 20 %, refund.approve ≤ 500.00 USD — illustrative).

## 13.4 Protection of Financial Operations

| Risk | Control |
| --- | --- |
| Unauthorised discount | Role limits; approval workflow; audit (BR-012) |
| Deleting or editing payments/charges | No delete/edit endpoints; DB privileges; void/reversal/credit note with approval (BR-024) |
| Fictitious refunds | Approval by different user; refund ≤ net paid; refund report reviewed daily (BR-016) |
| Duplicate payments | Idempotency keys; duplicate-reference warning (NFR-REL-004) |
| Cash theft | Shift-based accountability, blind counts, approval of differences (BR-041) |
| Exchange-rate manipulation | Restricted permission; immutable used rates; audit (BR-044) |
| Configuration tampering | Financial settings require approval; audited (FR-CFG-015) |

## 13.5 Data Protection

Encryption in transit (TLS 1.2+, HSTS) and at rest (database volume, backups; application-level encryption for ID numbers and scans); key management outside the database; masked display; audited reveal/export; secure file storage without public URLs; logs free of secrets and personal data (NFR-OBS-001).

## 13.6 Security Testing Requirements

SAST (Bandit, Semgrep, ESLint security rules) and secret scanning on every pull request; dependency and image scanning in CI; DAST (OWASP ZAP baseline) against staging for each release; automated authorisation matrix tests; manual penetration test before go-live (NFR-SEC-016); retest of fixed findings.

# 14. UI/UX Requirements

## 14.1 Layout and Navigation

- Sidebar (collapsible) with the sections below, showing only permitted items; header with property name, business date, cashier shift status, global search (booking reference, guest, room), language switch (EN/ខ្មែរ), notifications bell and user profile menu; breadcrumbs on every page.

- Desktop-first for front office (1366 px and above) with keyboard shortcuts; responsive for tablets (housekeeping, maintenance, dashboard) and mobile (task updates, portal).

- Built with Next.js, Tailwind CSS and shadcn/ui components; consistent design tokens; Khmer-capable font stack.

| # | Navigation Section | Main Screens | Primary UI Pattern |
| --- | --- | --- | --- |
| 1 | Dashboard | Role dashboards | Cards (KPIs), charts (trends), short lists |
| 2 | Front Office | Room status board, Arrivals, Departures, In-house, Walk-in, Check-in, Check-out, Room move, Night audit | Board (grid of room tiles), tables, step forms |
| 3 | Reservations | Availability search, New reservation, Reservation detail, Reservation calendar/timeline, Groups, Search | Form wizard, timeline calendar, tables |
| 4 | Rooms | Rooms, Room types, Rate plans and rates, Room blocks, Room history | Tables, forms, rate calendar grid |
| 5 | Guests | Guest search, Guest profile, Companies | Tables, profile page with tabs |
| 6 | Billing and Payments | Folio view, Post charge, Take payment, Invoices, Receipts, Refunds and approvals, Cashier shift, Daily cash summary, AR accounts | Ledger-style tables, dialogs, printable documents |
| 7 | Housekeeping | Task board, My tasks (mobile), Inspections, Lost and found, Damage reports | Kanban/task lists, mobile cards |
| 8 | Maintenance | Work orders, Room blocks, Equipment, Preventive schedules | Tables, forms, status badges |
| 9 | Services | Outlets, Service products, Service orders, Post to folio | Tables, quick-entry forms |
| 10 | Inventory | Items, Stock levels, Purchase requests, Purchase orders, Goods receipts, Issues, Adjustments, Suppliers | Tables, forms |
| 11 | Expenses | Expense list, New expense, Approvals | Tables, forms with attachments |
| 12 | Staff | Employees, Departments, Positions, Shift schedule | Tables, calendar |
| 13 | Reports | Report catalogue, report viewer | Filter forms, tables, charts, export buttons |
| 14 | User Management | Users, Roles and permissions, Sessions, Approvals log | Tables, permission matrix editor |
| 15 | Settings | Hotel profile, Currencies and exchange rates, Taxes and service charges, Policies, Numbering, Languages, Templates, Notifications, Backup status | Grouped forms with change history |

## 14.2 Key Screens

| Screen | Purpose | Key Components | States and Validation |
| --- | --- | --- | --- |
| Room status board | Real-time view of all rooms | Tiles per room showing number, type, occupancy (icon), housekeeping (colour + text), inventory (OOO/OOS badge), guest name, departure; filters by floor/type/status; click opens actions | Live refresh; empty floor shows message; status legend always visible |
| Availability search | Find rooms for dates | Date range picker, adults/children, room type, rate plan; result cards with nightly breakdown and total | Departure > arrival; capacity errors inline |
| Reservation timeline | Visual planning | Rows = rooms (grouped by type) and an “Unassigned” row per type; columns = dates; bars = stays coloured by status; drag to assign/move (validated by backend) | Conflicts rejected with message; loading skeleton |
| Reservation form | Create/modify | Steps: Dates & rooms → Guest → Pricing & discounts → Deposit → Review | Server-side availability and pricing; approval-pending banners |
| Check-in | Arrive guest | Reservation summary, ID capture, eligible-room selector (only eligible rooms enabled), deposit panel, registration card print | Blocking reasons shown (BR-026) |
| Folio | Billing | Ledger table (date, description, amount, tax, user, status), totals panel (charges, taxes, payments, balance), actions: post charge, payment, void (permission), split, invoice | Voided lines struck through with reason |
| Payment dialog | Take payment | Amount, currency selector with live conversion and rounding, method, reference fields; idempotent submit button | Disabled after first click; rate missing error |
| Check-out | Depart guest | Folio review, remaining balance, payment, invoice/receipt print, complete button | Disabled until balance = 0 or AR transfer approved |
| Cashier shift | Cash control | Opening float per currency, live expected totals, blind count form | Difference approval state |
| Housekeeping task board (mobile) | Clean rooms | Card per task with room, type, priority, notes; Start/Complete buttons; report damage/lost item | Offline-tolerant retry indicator |
| Report viewer | Analyse | Filter panel, table, chart, measure label, export PDF/Excel, print | Background-job notice for large reports |

## 14.3 UI Component Standards

| Component | Standard |
| --- | --- |
| Data tables | Server-side search, filters, sorting, pagination (25/50/100), column visibility, sticky header, row actions per permission |
| Forms | Labels above fields, required markers, inline validation (from API 422 errors), unsaved-changes warning |
| Confirmation dialogs | Required for cancel, void, refund, check-out, block room, deactivate; show effect and require reason where applicable |
| Status badges | Text + colour; consistent palette per status dimension |
| Date pickers | Locale-aware (DD/MM/YYYY default), keyboard accessible, range selection, business date highlighted |
| Currency display | Code/symbol with correct minor units (USD 2, KHR 0); dual display for KHR payments |
| Calendars | Reservation timeline, rate calendar, shift schedule |
| Charts | Occupancy and revenue trends (line/bar), housekeeping status (bar); every chart has a table alternative |
| Loading / empty / error states | Skeletons; explanatory empty states with next action; errors with plain-language message and reference ID |
| Notifications | Bell with unread count; toast for success; persistent banner for system alerts |
| Accessibility | WCAG 2.2 AA proposed target (NFR-USA-009) |

# 15. System Architecture Recommendations

## 15.1 Overall Architecture

A three-tier web application organised as a modular monolith: one Next.js frontend, one FastAPI backend (with a background worker using the same codebase) and one PostgreSQL database. This is simpler to operate for a single small or medium hotel than microservices, while module boundaries (Section 6) allow later separation.

Figure 13. Overall Architecture

## 15.2 Layer Responsibilities

| Layer | Responsibilities | Must not |
| --- | --- | --- |
| Frontend (Next.js) | Rendering, navigation, forms, client-side validation for usability, localisation, printing PDFs, calling REST APIs with the user’s session | Access the database; decide authorisation; calculate authoritative prices, taxes or balances |
| API layer (FastAPI routers) | HTTP endpoints, request/response validation (Pydantic), idempotency handling, error mapping, OpenAPI | Contain business rules |
| Security layer | Session validation, RBAC permission checks, record scope, approval limits, separation of duties, rate limiting | Be bypassed |
| Domain services | Business rules (Section 8), workflows, transaction boundaries, audit and outbox writes | Depend on HTTP details |
| Engines | Pricing (BR-010), tax/service charge (BR-013), currency conversion and rounding (BR-021), availability (Section 6.2) — pure, deterministic, unit-tested | Perform I/O directly |
| Repositories (SQLAlchemy) | Queries with property scope, row locks, persistence | Make business decisions |
| Database (PostgreSQL) | Durable storage, constraints (FK, unique, check, exclusion), privileges | Be accessed by anything except the backend and admin tools |
| Worker | Night audit, scheduled jobs, notifications, exports, integration calls via outbox | Run inside user request transactions |

## 15.3 Frontend–Backend Communication

- REST/JSON over HTTPS under /api/v1; typed TypeScript client generated from the FastAPI OpenAPI schema.

- Cookie-based session with CSRF token header on state-changing requests; Next.js server components may call the API server-to-server forwarding the user’s cookies.

- Money as decimal strings with currency codes; dates ISO 8601; errors in RFC 9457 Problem Details format with code and request_id.

- Near-real-time updates (room board, dashboard) by short-interval polling initially (proposed 30–60 s); Server-Sent Events can be added later.

## 15.4 Backend–Database Communication

- SQLAlchemy 2.x with explicit transactions per request (unit of work) managed in the service layer; READ COMMITTED isolation plus explicit row locks for inventory, folios and shifts; REPEATABLE READ snapshots for multi-query reports.

- Connection pooling (SQLAlchemy pool or PgBouncer); separate database roles: hms_app (DML; INSERT/SELECT only on audit_logs), hms_migrate (DDL), hms_readonly (reporting), hms_backup.

- Transactional outbox: services insert job rows (notifications, integration calls, exports) in the same transaction; the worker processes committed jobs with FOR UPDATE SKIP LOCKED.

- Alembic migrations for schema versioning (Section 10.10).

## 15.5 Authentication and Authorisation Flow

Figure 14. Authentication and Authorisation Flow

## 15.6 Report and Document Generation

| Need | Recommended Tool | Trade-offs |
| --- | --- | --- |
| PDF invoices, receipts, confirmations, registration cards, reports | WeasyPrint (HTML/CSS → PDF) with Jinja2 templates | Uses HarfBuzz/Pango shaping — supports Khmer complex script with embedded fonts; templates share HTML/CSS skills; slower than ReportLab for very large documents (mitigated by background jobs) |
| Alternative PDF engine | ReportLab | Fast and precise layout; Khmer shaping requires additional work — not recommended for Khmer documents |
| Alternative | Headless Chromium (Playwright) printing HTML | Excellent rendering fidelity; heavier runtime and memory footprint |
| Excel exports | openpyxl (write-only mode for large data) | Mature; typed cells; formatting support. XlsxWriter is a faster alternative for write-only exports |
| Browser printing | Print-specific CSS for A4 and 80 mm receipts; open generated PDFs in browser print dialog | No printer drivers needed; thermal printers must support driver-based printing |
| Khmer Unicode documents | Embed licensed fonts (e.g., Noto Sans Khmer / Noto Serif Khmer; Khmer OS fonts subject to licence confirmation, DP-04); NFC-normalised text; lang="km" | Visual regression tests against approved samples (NFR-LOC-003) |

Reports are generated by a single reporting service using the same calculation functions as screens; small reports synchronously, large reports as background jobs with file download links that expire.

## 15.7 External Service Integration

Adapters per Section 11 behind interfaces; outbox-driven outbound calls; signed, idempotent inbound webhooks; circuit breakers and alerts; sandbox credentials in test environments.

## 15.8 Infrastructure

| Item | Recommendation |
| --- | --- |
| Source control | Git with GitHub (private repository), protected main branch, pull-request reviews, CODEOWNERS for financial modules |
| Containers | Docker images for frontend, backend/API, worker; Docker Compose for development and small production; reverse proxy (Caddy or Nginx) with automatic TLS |
| Environments | Development, Testing/Staging, Production — separate databases, secrets, storage |
| Configuration | Environment variables for infrastructure; database settings for hotel policy; secrets from a secret manager (cloud) or Docker secrets (on-premises) |
| CI/CD | GitHub Actions: lint, type-check, unit/integration tests (PostgreSQL service container), security scans, build images, deploy to staging, manual approval to production |
| Database | Managed PostgreSQL (cloud) or self-hosted PostgreSQL 15+ with pgBackRest/WAL-G |
| Backups | Per Section 7.9 and 18 |
| Logging and monitoring | Structured JSON logs to a central store; uptime monitor on health endpoints; error tracking; alerts by email/messaging |
| HTTPS | TLS certificates (e.g., Let’s Encrypt) with automatic renewal |

Hosting options (decision D-10): cloud hosting offers easier backups, remote access and availability; a local server keeps operating during internet outages but needs local backups, power protection and off-site copies; a hybrid approach is possible. The containerised design supports all three.

## 15.9 Maintainability and Extensibility

Module-per-domain code structure; shared engines; feature flags for optional modules (Services, Portal); configuration-driven policies; versioned API (/api/v1); OpenAPI documentation; automated tests as a safety net; hotel_id scoping for multi-property; adapter pattern for integrations.

## 15.10 API Requirements

### 15.10.1 Conventions

| Topic | Convention |
| --- | --- |
| Base path / versioning | /api/v1/...; breaking changes in /api/v2 with deprecation period |
| Methods | GET (read), POST (create / actions), PATCH (partial update), DELETE only for non-financial draft data; financial records never deleted |
| Validation | Pydantic schemas: types, lengths, ranges, enumerations, cross-field rules (dates); unknown fields rejected; backend enforces all critical business rules even when the frontend validated the same data |
| Responses | Single resource JSON; lists {items, page, page_size, total}; money as strings with currency |
| Pagination / filtering / sorting | page, page_size (≤ 100); filter query parameters; sort=field,-field whitelist; date filters from, to |
| Errors | RFC 9457: 400, 401, 403, 404 (not found or out of scope), 409 (conflict: ROOM_CONFLICT, NO_AVAILABILITY, STALE_VERSION, INVALID_STATE), 422 (VALIDATION_ERROR, BUSINESS_RULE_VIOLATION with rule_id), 429, 500 (with request_id) |
| Concurrency | row_version / If-Match for edits; database locks for inventory and financial postings |
| Idempotency | Idempotency-Key header required for: reservation create/confirm/modify, check-in, check-out, payments, refunds, reversals, invoice issue, night audit trigger, online booking and gateway webhooks (by provider event ID) |
| Transactions | Each mutating request is one database transaction; multi-step operations listed in Section 10.8 |

### 15.10.2 Endpoint Groups

| API Group | Purpose | Typical Methods and Representative Endpoints | Permissions | Transaction / Idempotency |
| --- | --- | --- | --- | --- |
| /auth | Login, logout, refresh, password, MFA | POST /auth/login, /auth/logout, /auth/refresh, /auth/password/reset-request, /auth/password/reset | Public (rate-limited) / authenticated | Session creation audited |
| /users, /roles, /permissions | Accounts and RBAC | GET/POST /users, PATCH /users/{id}, POST /users/{id}/deactivate, PUT /users/{id}/roles, GET/POST /roles, PUT /roles/{id}/permissions | user.manage, role.manage | Tx; self-assignment blocked |
| /rooms, /room-types, /room-rates, /rate-plans, /room-blocks | Inventory and pricing | GET/POST/PATCH; POST /rooms/{id}/deactivate; GET /room-rates/quote?room_type&plan&from&to&adults&children; POST /room-blocks | room.*, rate.*, room_block.create | Blocks Tx with inventory update |
| /availability | Search | GET /availability?from=2026-11-10&to=2026-11-13&adults=2&children=0&room_type= | reservation.view (or public for portal subset) | Read-only |
| /reservations | Booking lifecycle | GET (search), POST (create), GET /{id}, PATCH /{id}, POST /{id}/confirm, /{id}/cancel, /{id}/assign-room, /{id}/unassign-room, /{id}/reinstate, GET /{id}/history, GET /{id}/confirmation.pdf | reservation.* | Tx with inventory locks; Idempotency-Key on create/confirm/modify/cancel |
| /groups | Group masters and blocks | GET/POST/PATCH; POST /groups/{id}/release | reservation.group.* | Tx |
| /guests, /companies | Profiles | GET (search), POST, PATCH, POST /guests/{id}/merge, GET /guests/{id}/identifications/{iid}/reveal | guest.*, guest.id.view | Reveal audited |
| /check-ins | Arrivals | GET /check-ins/arrivals?date=; POST /check-ins {reservation_room_id, room_id, id data, deposit} | checkin.create | Tx; Idempotency-Key |
| /check-outs | Departures | GET /check-outs/departures?date=; POST /check-outs {reservation_room_id} | checkout.create | Tx; Idempotency-Key; 422 if balance ≠ 0 |
| /room-moves | Move in-house guests | POST | checkin.edit | Tx |
| /folios | Billing ledger | GET /folios/{id}; POST /folios/{id}/charges; POST /folios/{id}/charges/{cid}/void; POST /folios/{id}/split; POST /folios/{id}/transfer-to-ar | folio.*, charge.* | Tx |
| /invoices | Invoices and credit notes | POST /invoices {folio_id, type}; GET /invoices/{id}.pdf; POST /invoices/{id}/credit-notes | invoice.*, adjustment.* | Tx; Idempotency-Key; numbering locked |
| /payments | Payments and receipts | POST /payments {folio_id or reservation_id, method, currency, amount, reference}; GET /payments/{id}/receipt.pdf; POST /payments/{id}/reversal-requests | payment.* | Tx; Idempotency-Key |
| /refunds | Refund workflow | POST /refunds; POST /refunds/{id}/approve; POST /refunds/{id}/complete | refund.create, refund.approve | Tx; SoD; Idempotency-Key |
| /cashier-shifts | Shift control | POST /cashier-shifts (open), POST /{id}/close, POST /{id}/approve-difference | shift.* | Tx |
| /night-audit | End of day | POST /night-audit/run {business_date}; GET status | night_audit.run | Idempotent per business date |
| /housekeeping | Tasks and status | GET /housekeeping/tasks; PATCH /housekeeping/tasks/{id} (start/complete); POST /housekeeping/inspections; POST /housekeeping/lost-found; POST /housekeeping/damage-reports | housekeeping.* | Tx |
| /maintenance | Work orders | GET/POST /maintenance/work-orders; PATCH /{id}; POST /{id}/parts; POST /{id}/verify | maintenance.* | Tx; parts issue with inventory |
| /services | Outlets, products, orders | GET/POST /services/products; POST /services/orders; POST /services/orders/{id}/post | service.* | Tx; Idempotency-Key for POS posting |
| /inventory | Items and stock | GET/POST /inventory/items; POST /inventory/receipts, /inventory/issues, /inventory/adjustments; GET/POST /inventory/purchase-orders | inventory.*, purchase.* | Tx; approvals |
| /expenses | Expenses | GET/POST /expenses; POST /expenses/{id}/approve, /reject, /reverse | expense.* | Tx; SoD |
| /employees | Staff | GET/POST/PATCH /employees; GET/POST /shifts | employee.* | Tx |
| /reports | Reports | GET /reports; POST /reports/{report_id}/run {filters, format} → 200 file or 202 job | report.<id>.view/export | Snapshot reads; export audited |
| /notifications | In-app and delivery | GET /notifications; POST /notifications/{id}/read | Own | — |
| /settings, /exchange-rates, /tax-definitions | Configuration | GET/PATCH /settings/{group}; GET/POST /exchange-rates; GET/POST /tax-definitions | setting.*, exchange_rate.create | Tx; approval for financial settings |
| /audit-logs | Audit | GET /audit-logs?from&to&user&action&entity (cursor pagination); GET /audit-logs/export | audit.view, audit.export | Read-only |
| /portal/* | Guest portal | GET /portal/availability; POST /portal/reservations; GET /portal/me/reservations; POST /portal/payments/webhook | Guest permissions / public rate-limited | Holds and idempotent webhooks |

### 15.10.3 Representative Example — Create Reservation

POST /api/v1/reservations
Idempotency-Key: 5f0c9b2e-8e7a-4c1f-a2a1-6b1d6f3e9c11
Content-Type: application/json

{
  "primary_guest_id": "0193…",
  "rooms": [{"room_type_id": "0193…", "rate_plan_id": "0193…",
             "arrival": "2026-11-10", "departure": "2026-11-13",
             "adults": 2, "children": 0, "room_id": null}],
  "source": "PHONE",
  "deposit": {"method": "BANK_TRANSFER", "currency": "USD", "amount": "50.00", "reference": "ABA-889120"}
}

201 Created → {"id": "…", "booking_ref": "K7Q4M2XT", "status": "GUARANTEED", "rooms": [{"nights": [{"night": "2026-11-10", "rate": "60.00"}, …], "estimated_total": "…"}], "deposit_receipt_number": "R-2026-000412"}; on conflict 409 {"code": "NO_AVAILABILITY", "alternatives": [...]} (values illustrative).

# 16. Acceptance Criteria

Acceptance criteria are written in Given-When-Then form. They are specifications for future tests; none has been executed. Illustrative amounts and rates are not real tax or price values.

## 16.1 Dashboard (DASH)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-DASH-01 | Occupancy calculation | the hotel has 50 active rooms, 2 OOO rooms for tonight and 36 occupied rooms | the manager opens the dashboard | occupancy shows 75.0 % (36 ÷ 48) and available rooms shows 48 | FR-DASH-002, FR-DASH-005 |
| AT-DASH-02 | Revenue vs payments | today posted room revenue is 1,200.00 USD and payments received are 800.00 USD | the owner views the revenue and payments widgets | the revenue widget shows 1,200.00 and the payments widget shows 800.00 as separate figures | FR-DASH-006, FR-DASH-007 |
| AT-DASH-03 | Role-specific widgets | a Housekeeping Supervisor is signed in | the dashboard loads | only housekeeping and room-status widgets are shown and financial widgets are not returned by the API | FR-DASH-001, FR-DASH-003 |
| AT-DASH-04 | Period filter | the user selects “this month” | the filter is applied | all period-based widgets use the first to last day of the current month and show the period on screen | FR-DASH-012 |

## 16.2 Room and Room Type Management (ROOM)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-ROOM-01 | Unique room number | room 101 exists | a manager creates another room 101 | the system rejects the save with message “Room number already exists” and no record is created | FR-ROOM-005, FR-ROOM-006 |
| AT-ROOM-02 | Rate precedence | Deluxe Standard rate 60.00, weekend rate 70.00 (Sat), season 1–30 Dec 80.00, special date 31 Dec 120.00 (all illustrative) | the system prices nights of Sat 5 Dec, Wed 9 Dec and Thu 31 Dec | the nightly rates are 80.00, 80.00 and 120.00 | FR-ROOM-009, FR-ROOM-010, FR-ROOM-011, FR-ROOM-012, FR-ROOM-014 |
| AT-ROOM-03 | Season overlap | a season 1–30 Dec exists for Deluxe/Standard | a manager adds a season 25 Dec–5 Jan for the same plan and type | the save is rejected identifying the overlapping season | FR-ROOM-011 |
| AT-ROOM-04 | Type availability with unassigned bookings | the illustrative example in Section 6.2 | availability for Deluxe on 10 Nov is requested | the system returns 2 available rooms | FR-ROOM-015 |
| AT-ROOM-05 | OOO excluded | room 305 is OOO from 10–12 Nov | a user checks specific-room availability for room 305 for 11–13 Nov | room 305 is not available and the reason “Out of order” is shown | FR-ROOM-016 |
| AT-ROOM-06 | Separate statuses | room 210 is Vacant, Dirty, Active | a receptionist views room 210 | three separate statuses are displayed: inventory Active, housekeeping Dirty, occupancy Vacant | FR-ROOM-018, FR-ROOM-022 |

## 16.3 Reservation Management (RES)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-RES-01 | Concurrent confirmation | one Deluxe room is available for 10–13 Nov | two users confirm Deluxe reservations for 10–13 Nov at the same time | exactly one confirmation succeeds and the other receives NO_AVAILABILITY with alternative types | FR-RES-015, FR-RES-016 |
| AT-RES-02 | Overlapping room assignment | Room 101 has a confirmed reservation from 10 to 13 November | another user attempts to confirm an overlapping reservation for Room 101 (12–14 Nov) | the system rejects the conflicting assignment and requires the user to select a different eligible room | FR-RES-007, FR-RES-016 |
| AT-RES-03 | Back-to-back stays allowed | Room 101 is reserved 10–13 Nov | a user assigns Room 101 for 13–15 Nov | the assignment succeeds because night ranges [10,13) and [13,15) do not overlap | FR-RES-007 |
| AT-RES-04 | Unassigned booking | Deluxe has availability | a reservation is confirmed by room type without a room | it is saved with status Confirmed, no room, and Deluxe inventory is reduced by one for each night | FR-RES-006, FR-RES-015 |
| AT-RES-05 | Idempotent create | a create request with key K succeeded | the client retries with key K after a timeout | the original reservation is returned and no second reservation exists | FR-RES-017 |
| AT-RES-06 | Discount above limit | receptionist limit 10 % | the receptionist applies 20 % | the reservation is saved with the discount pending approval and the price shown excludes the unapproved discount | FR-RES-013 |
| AT-RES-07 | Cancellation | a Confirmed reservation with a 7-day free-cancellation policy, arrival in 3 days, deposit 50.00 (illustrative) | the user cancels with a reason | status becomes Cancelled, inventory is released, the calculated fee per policy is displayed, and the fee is applied only after authorised confirmation | FR-RES-020, FR-RES-021 |
| AT-RES-08 | No-show | a Guaranteed reservation for today is not checked in | night audit runs | the reservation becomes No-show and its future nights are released | FR-RES-022 |
| AT-RES-09 | Invalid dates | today is 10 Nov | a user creates a reservation for 9–11 Nov | the system rejects it under BR-002 | FR-RES-010 |

## 16.4 Guest Management (GUEST)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-GUEST-01 | Masked ID | a guest has passport number N12345678 | a receptionist without ID-view permission opens the profile | the passport number is shown as ••••5678 | FR-GUEST-003 |
| AT-GUEST-02 | Audited reveal | a front office manager has ID-view permission | the manager reveals the full number | the number is shown and an audit entry records user, time and guest | FR-GUEST-004 |
| AT-GUEST-03 | Duplicate detection | a guest with phone +855 12 345 678 exists | a user creates a guest with the same phone | the system shows the existing profile and requires linking or confirming a new profile with reason | FR-GUEST-006, FR-GUEST-007 |
| AT-GUEST-04 | Multiple stays | a guest has three completed stays and one future reservation | the profile is opened | history lists all four reservations under one profile with total nights and spend | FR-GUEST-009 |

## 16.5 Check-in and Check-out (FO)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-FO-01 | Ineligible room blocked | room 205 is Vacant–Dirty | a receptionist tries to check a guest into room 205 | check-in is rejected with “Room not ready” and eligible clean rooms of the same type are suggested | FR-FO-005 |
| AT-FO-02 | Occupied room blocked | room 101 is Occupied | a user attempts to check another guest into room 101 | the system rejects the check-in with ROOM_OCCUPIED | FR-FO-005 |
| AT-FO-03 | Check-in transaction | a valid arrival and eligible room 112 | check-in is confirmed | room 112 becomes Occupied, reservation Checked-in, folio created with deposit 50.00 transferred, all in one transaction | FR-FO-008, FR-FO-009, FR-FO-010 |
| AT-FO-04 | Check-out blocked with balance | folio balance 23.03 USD | the receptionist tries to complete check-out | check-out is blocked until the balance is settled or transferred by an authorised user | FR-FO-016 |
| AT-FO-05 | Room not released early | a guest checks out of room 112 at 11:00 | the reservation officer searches rooms for same-day arrival | room 112 is not offered until cleaning (and inspection if mandatory) is completed | FR-FO-017, FR-FO-018, FR-FO-019 |
| AT-FO-06 | Late check-out charge | standard check-out 12:00 and late fee 50 % of nightly rate after 14:00 (illustrative) | check-out occurs at 15:00 | a late check-out charge of 50 % of the nightly rate is posted unless an authorised waiver is recorded | FR-FO-014 |

## 16.6 Billing, Invoices and Payments (BILL)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-BILL-01 | Invoice calculation | the illustrative example in Section 6.6 | the invoice is generated | net 143.00, service charge 14.30, tax 15.73, total 173.03, deposits 50.00, payments 100.00, balance 23.03 | FR-BILL-002, FR-BILL-003, FR-BILL-004, FR-BILL-005, FR-BILL-013, FR-BILL-018 |
| AT-BILL-02 | KHR settlement | balance 23.03 USD and illustrative rate 4,100 | the guest pays 94,400 KHR cash | the payment stores KHR 94,400, rate 4,100, base 23.02 and a 0.01 rounding line; balance becomes 0.00 | FR-BILL-010, FR-BILL-011 |
| AT-BILL-03 | Payment idempotency | a payment request with key K was processed | the same request with key K is retried | one payment exists and the second response is identical to the first | FR-BILL-021 |
| AT-BILL-04 | No card data | a card payment is recorded | the payment record is inspected | it contains only terminal reference, last four digits and approval code | FR-BILL-009 |
| AT-BILL-05 | Void before invoicing | a minibar charge is posted in error | a user with void permission voids it with reason | the line remains visible as Voided and is excluded from totals | FR-BILL-014 |
| AT-BILL-06 | Correction after invoicing | an invoice has been issued | a user attempts to edit an invoiced charge | editing is rejected and the user is directed to create a credit note requiring approval | FR-BILL-015 |
| AT-BILL-07 | Refund limit and approval | net paid 150.00 | a receptionist requests a refund of 200.00 | the request is rejected; a request of 50.00 requires approval by a different authorised user | FR-BILL-017 |
| AT-BILL-08 | Night audit idempotent | night audit for 10 Nov completed | night audit is triggered again for 10 Nov | no additional room charges are posted | FR-BILL-016 |
| AT-BILL-09 | Shift reconciliation | opening float 100.00 USD and 400,000 KHR; cash payments 250.00 USD and 94,400 KHR | the cashier closes the shift | expected cash is 350.00 USD and 494,400 KHR; counted amounts and differences are recorded | FR-BILL-022, FR-BILL-023 |

## 16.7 Housekeeping (HK)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-HK-01 | Departure task creation | a guest checks out of room 307 | check-out completes | a departure-cleaning task for room 307 exists with status Pending and room status Vacant–Dirty | FR-HK-002 |
| AT-HK-02 | Inspection gate | inspection is mandatory and room 307 is Clean | a receptionist tries to check in a guest to 307 | check-in is blocked until the supervisor marks 307 Inspected | FR-HK-006, FR-HK-007 |
| AT-HK-03 | Failed inspection | room 307 is Clean | the supervisor fails the inspection with a note | room 307 returns to Dirty and a rework task is created | FR-HK-006 |
| AT-HK-04 | Damage report | a housekeeper finds a broken lamp | the damage is reported | a damage record and a linked maintenance work order are created | FR-HK-009 |

## 16.8 Maintenance Management (MNT)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-MNT-01 | Block with conflicting reservation | room 410 is assigned to a reservation 12–14 Nov | a manager sets 410 OOO 11–15 Nov | the block is rejected listing the reservation to reassign | FR-MNT-006 |
| AT-MNT-02 | Availability reduced | Deluxe has 10 rooms and none OOO | room 410 (Deluxe) is set OOO 11–15 Nov | Deluxe sellable inventory is 9 for nights 11–14 Nov | FR-MNT-005 |
| AT-MNT-03 | Completion returns to housekeeping | room 410 work order verified | the block is released | room 410 inventory becomes Active and housekeeping status Dirty | FR-MNT-007 |

## 16.9 Additional Services and Restaurant Charges (SVC)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-SVC-01 | Outlet restriction | a restaurant staff member is assigned to Restaurant only | the user tries to post a spa charge | the request is rejected with 403 | FR-SVC-005 |
| AT-SVC-02 | Disabled outlet hidden | spa is disabled | a user opens service posting | spa products are not shown and cannot be posted via API | FR-SVC-001 |
| AT-SVC-03 | Posting to folio | room 112 is in-house | a restaurant order of 2 × 8.00 is posted | folio 112 shows a 16.00 restaurant charge with configured taxes | FR-SVC-004, FR-SVC-006 |

## 16.10 Inventory and Purchasing (INV)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-INV-01 | Reorder alert | toothbrush kits reorder level 100, stock 105 | an issue of 10 is recorded | stock becomes 95 and a low-stock notification is created | FR-INV-006, FR-INV-010 |
| AT-INV-02 | Over-receipt | PO for 50 units | goods receipt of 60 is entered | the receipt is blocked pending approval | FR-INV-007 |
| AT-INV-03 | Weighted average cost | stock 100 at 1.00; receipt 100 at 1.20 (illustrative) | average cost is computed | average cost is 1.10 and an issue of 10 is valued at 11.00 | FR-INV-012 |

## 16.11 Expense Management (EXP)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-EXP-01 | Approval limit | FOM limit 100.00 | FOM registers an expense of 250.00 | the expense requires GM approval | FR-EXP-004 |
| AT-EXP-02 | Self approval | GM registers an expense | the GM tries to approve it | approval is rejected with SELF_APPROVAL_NOT_ALLOWED | FR-EXP-005 |

## 16.12 Staff and Employee Management (STAFF)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-STAFF-01 | Separate records | an employee profile exists without a user account | the employee is viewed | the profile is valid and no login is possible for that employee | FR-STAFF-004 |
| AT-STAFF-02 | Deactivation alert | an employee linked to an active account becomes Resigned | status is saved | SYSADMIN receives a notification to deactivate the account | FR-STAFF-005 |

## 16.13 User and Role Management (USER)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-USER-01 | API enforcement | a receptionist lacks refund-approve permission | the receptionist calls the refund approval endpoint directly | the API returns 403 and no refund is approved | FR-USER-008 |
| AT-USER-02 | Lockout | lockout after 5 failures | a user enters a wrong password 5 times | the account is locked for 15 minutes and an audit entry is recorded | FR-USER-010, FR-USER-014 |
| AT-USER-03 | Self-assignment | an administrator | the administrator assigns the Owner role to themself | the request is rejected and logged | FR-USER-009 |
| AT-USER-04 | Deactivation | a user is signed in on two devices | an administrator deactivates the user | both sessions are rejected on the next request | FR-USER-003, FR-USER-004 |

## 16.14 Reporting and Analytics (RPT)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-RPT-01 | Revenue vs payments not mixed | a period with posted room revenue 3,000.00 and payments 2,600.00 | the user runs RPT-09 and RPT-11 | RPT-09 shows 3,000.00 net room revenue and RPT-11 shows 2,600.00 collected payments, each with its measure label | FR-RPT-009, FR-RPT-011, FR-RPT-025 |
| AT-RPT-02 | Occupancy formula | a month of 30 nights, 50 rooms, 60 OOO room nights, 1,200 occupied room nights | RPT-02 is run | occupancy = 1,200 ÷ (1,500 − 60) = 83.3 % | FR-RPT-002 |
| AT-RPT-03 | Export audit | a user exports RPT-18 to Excel | export completes | an audit entry records report, filters and row count | FR-RPT-023, FR-RPT-024 |
| AT-RPT-04 | Role restriction | a receptionist | the user requests RPT-21 | the API returns 403 | FR-RPT-024 |

## 16.15 Notifications (NOTIF)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-NOTIF-01 | Failure isolation | the SMS provider is down | a reservation is confirmed | the reservation is saved; the SMS is marked Failed after retries and an alert is shown to administrators | FR-NOTIF-012, FR-NOTIF-010 |
| AT-NOTIF-02 | Language | a guest prefers Khmer | a confirmation is sent | the Khmer template is used | FR-NOTIF-011 |

## 16.16 Guest Portal and Online Booking (Optional) (PORTAL)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-PORTAL-01 | Own data only | guest A is signed in | guest A requests guest B’s reservation by ID | the API returns 404 | FR-PORTAL-009 |
| AT-PORTAL-02 | Payment before confirmation | prepayment required | the gateway callback reports failure | the reservation is not confirmed and the inventory hold is released after timeout | FR-PORTAL-006, FR-PORTAL-008 |

## 16.17 System Configuration (CFG)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-CFG-01 | Tax change effective date | a tax definition at 10 % (illustrative) effective 1 Jan | a new rate 12 % (illustrative) is added effective 1 Mar | charges posted before 1 Mar keep 10 %; charges from 1 Mar use 12 % | FR-CFG-005 |
| AT-CFG-02 | Exchange rate immutable | a rate was used for a payment | a user tries to edit it | the edit is rejected; a new rate with a new effective time must be entered | FR-CFG-004 |
| AT-CFG-03 | Audited change | GM changes check-out time from 12:00 to 11:00 | the setting is saved | an audit entry records old and new values, user and time | FR-CFG-008, FR-CFG-015 |

## 16.18 Audit Trail (AUD)

| Test ID | Scenario | Given | When | Then | Requirements |
| --- | --- | --- | --- | --- | --- |
| AT-AUD-01 | Immutable audit | the application database role | an UPDATE or DELETE is executed on the audit table | the database rejects it | FR-AUD-010 |
| AT-AUD-02 | Payment correction audited | a payment is reversed with approval | the audit log is searched for the payment | entries show request, approval, reversal, users, timestamps and reason | FR-AUD-004 |
| AT-AUD-03 | Transaction coupling | a reservation update fails after validation | the transaction rolls back | no audit entry for that update exists | FR-AUD-009 |

# 17. Testing Requirements

No testing has been performed. All test cases in this document are specifications with status “Not run”.

## 17.1 Test Types

| Test Type | Scope | Proposed Tools | Entry Criteria | Exit Criteria |
| --- | --- | --- | --- | --- |
| Unit testing | Pricing, tax/service charge, currency conversion and rounding, availability, balance calculation, state machines, permission evaluation | pytest, Hypothesis; Vitest for frontend utilities | Code compiles; requirements for the unit approved | ≥ 80 % backend coverage; 100 % of engines (NFR-MNT-006); all pass |
| API testing | Every endpoint: success, validation (422), auth (401/403/404), conflicts (409), idempotency | pytest + HTTPX; schema validation against OpenAPI | Endpoint implemented; test data seeded | All contract and negative tests pass |
| Integration testing | Services with PostgreSQL, outbox, file storage, PDF generation, adapters with sandboxes | pytest with PostgreSQL container; provider sandboxes | Unit tests pass | No partial writes in fault-injection tests (NFR-REL-002) |
| Database integrity testing | Constraints (FK, unique, check, exclusion), privileges (audit immutability), migrations up/down | pytest; Alembic | Migrations available | Every constraint has a violating test; migrations reversible where designed |
| Concurrent reservation testing | Parallel bookings, assignments, room moves, blocks | Python asyncio/threads; k6 | Inventory locking implemented | 0 overlaps and 0 over-commitments in 1,000-iteration runs (NFR-INT-004) |
| Payment idempotency testing | Replays, double clicks, network retries, webhook duplicates | API test harness | Idempotency implemented | One effect per key in all scenarios |
| Report accuracy testing | All RPT measures against independently calculated expected values on a fixed dataset | pytest; spreadsheet oracle | Reports implemented; dataset frozen | 100 % match to minor unit; screen = PDF = Excel |
| Security testing | Per Section 13.6 | Bandit, Semgrep, ZAP, gitleaks, pip-audit, npm audit; penetration test | Staging deployed | No unresolved critical/high findings |
| Performance testing | NFR-PERF targets | k6 / Locust; synthetic data generator | Feature-complete release candidate | Targets met or variances approved |
| Backup and recovery testing | Restore DB + files; PITR to timestamp | pgBackRest/WAL-G scripts | Backups configured | RPO/RTO met (proposed); integrity job zero differences |
| Browser compatibility testing | NFR-CMP-001 to 003 browsers/devices | Playwright cross-browser; manual on devices | UI complete | Core workflows pass on all supported browsers |
| Localization testing | Khmer UI, PDFs, search, formats | Manual + visual regression | Translations loaded | NFR-LOC criteria pass |
| User acceptance testing (UAT) | Use cases UC-01 to UC-15 with hotel staff on staging with realistic synthetic data | UAT scripts from Section 16 | System test exit met; training done | All Must requirements accepted; no open severity 1–2 defects; sign-off by Owner/GM |

Defect severity: 1 Critical (double booking, wrong financial amounts, data loss, security breach); 2 High (core workflow blocked); 3 Medium (workaround exists); 4 Low (cosmetic).

## 17.2 Critical Test Scenarios (additional to Section 16)

| ID | Scenario | Expected Result |
| --- | --- | --- |
| TS-01 | 50 parallel requests book the last 5 Deluxe rooms for the same nights | Exactly 5 succeed; 45 receive NO_AVAILABILITY; inventory committed = sellable |
| TS-02 | Two users assign Room 101 to overlapping stays simultaneously | One succeeds; the other receives ROOM_CONFLICT |
| TS-03 | Payment request timeout followed by retry with same key | One payment; receipt number unchanged |
| TS-04 | Gateway sends the same success webhook three times | One payment and one confirmation |
| TS-05 | Database failure injected during check-out after payment insert | Payment and check-out both absent or both present (single transaction per operation); no Vacant room with open stay |
| TS-06 | Night audit interrupted midway and re-run | Every in-house room has exactly one room charge for the date |
| TS-07 | Exchange rate changed after a KHR payment | Historical payment keeps original rate and base amount |
| TS-08 | Report dataset: known room revenue, payments, refunds, OOO nights | RPT-01, 02, 09, 10, 11, 13 match oracle values exactly |
| TS-09 | Restore backup to a time 10 minutes before a deliberate deletion of test data | Data restored; loss ≤ RPO |
| TS-10 | Receptionist role calls every financial approval endpoint | All return 403 |

# 18. Deployment and Operational Requirements

## 18.1 Environments

| Environment | Purpose | Data | Deployment |
| --- | --- | --- | --- |
| Development | Developer machines (Docker Compose) | Synthetic | Local |
| Testing / Staging | QA, UAT, performance, security tests | Synthetic or approved anonymised | Automatic from main branch |
| Production | Live hotel operations | Live | Manual approval in CI/CD after staging validation |

## 18.2 Deployment Requirements

| ID | Requirement |
| --- | --- |
| DEP-01 | Versioned Docker images built once in CI and promoted unchanged from staging to production |
| DEP-02 | Database migrations run as a separate pipeline step after a pre-deployment backup |
| DEP-03 | Zero or minimal downtime deployments outside peak front-desk hours; maintenance announced 48 hours in advance |
| DEP-04 | Health checks must pass before traffic is switched; automatic rollback to previous image on failure |
| DEP-05 | Production smoke tests after each release (login, availability search, folio view, report run) |
| DEP-06 | Release notes and change log maintained for every release |
| DEP-07 | Secrets injected at runtime; separate per environment; rotated at least annually and on staff changes |

## 18.3 Operational Requirements

| ID | Requirement | Owner |
| --- | --- | --- |
| OPS-01 | Night audit executed daily (manual trigger by FOM or scheduled), with failure alerts | FOM / System |
| OPS-02 | Daily review of cashier shift reports and refund/void exceptions | Accountant |
| OPS-03 | Daily backup success check (automated alert) and quarterly restore test | SysAdmin |
| OPS-04 | Weekly review of failed notifications and integration errors | SysAdmin |
| OPS-05 | Monthly user-access review (active users, roles, sensitive permissions) | GM / Owner |
| OPS-06 | Exchange-rate update per hotel policy (D-06) | Accountant |
| OPS-07 | Security patching: critical within 7 days, high within 30 days | SysAdmin |
| OPS-08 | Manual fallback procedure for outages (printed arrivals/departures and room board generated each night; paper receipts with controlled re-entry) | FOM |
| OPS-09 | Incident response procedure, including personal-data incidents | Owner / SysAdmin |
| OPS-10 | User training and bilingual user guides before go-live and for new staff | Project / GM |

## 18.4 Rollback and Recovery

Application rollback: redeploy the previous image (migrations are backward-compatible). Data recovery: point-in-time restore to an isolated environment, verification, then controlled switch-over with Owner approval; transactions recorded during the outage on paper are re-entered and reconciled.

# 19. Future Enhancements and Implementation Roadmap

## 19.1 Implementation Phases

No delivery dates or durations are committed (C-05). Milestones are defined by completed scope and acceptance.

Figure 15. Implementation Phases

### Phase 1 — Core Hotel Operations (launch-essential)

| Aspect | Detail |
| --- | --- |
| Scope | USER, AUD, CFG (core settings, currencies, exchange rates, taxes, policies, numbering, languages); ROOM (room types, rooms, standard/weekend rates, availability, statuses); GUEST; RES (individual and walk-in, assignment, modification, cancellation, no-show, calendar); FO (check-in, check-out, room move); BILL (folios, night audit, charges, discounts, taxes, payments incl. USD/KHR, receipts, invoices, voids, credit notes, refunds, shifts, daily cash summary); HK room status (basic); DASH core indicators; RPT-01 to RPT-06, RPT-09 to RPT-13, RPT-20, RPT-22 |
| Dependencies | Decisions D-02 to D-06, D-14, D-15; verifications V-01, V-02, V-04, V-06; hosting decision D-10 |
| Milestones | M1 Architecture and CI/CD ready; M2 Rooms, rates, guests and reservations accepted; M3 Front office and billing accepted (including concurrency and idempotency tests); M4 UAT sign-off and go-live with data migration |
| Acceptance | All Phase 1 Must requirements pass acceptance tests; TS-01 to TS-08 pass; security assessment complete; restore test passed |
| Major risks | Unverified tax/invoice rules; data migration quality; staff adoption |

### Phase 2 — Operational Expansion

| Aspect | Detail |
| --- | --- |
| Scope | HK tasks, inspection, lost and found; MNT; seasonal/special-date pricing and groups; SVC; EXP; INV and purchasing; STAFF; NOTIF (email/SMS); remaining reports (RPT-07, 08, 14–19); dashboard trends; accounting export |
| Dependencies | Phase 1 stable; D-09, D-11, D-13; provider contracts (DP-02) |
| Milestones | M5 Housekeeping and maintenance; M6 Services, expenses and inventory; M7 Notifications and advanced reports |
| Acceptance | Module acceptance tests pass; report accuracy tests pass |

### Phase 3 — Advanced Capabilities

| Aspect | Detail |
| --- | --- |
| Scope | PORTAL with online payment; multi-property management; restaurant POS integration; accounting system integration; channel manager; customer loyalty; advanced revenue analytics; mobile-specific capabilities |
| Dependencies | Phase 2; provider availability and contracts (V-07); D-12 |
| Acceptance | Defined per enhancement in change requests |

Phase dependency notes: BILL depends on RES and FO; HK readiness gating depends on FO check-out; MNT blocking depends on ROOM inventory; SVC and INV depend on BILL and CFG; PORTAL depends on stable availability, pricing and payment gateway integration; multi-property depends on hotel_id scoping built in Phase 1.

## 19.2 Future Enhancements (not in Phases 1–2)

| ID | Enhancement | Notes |
| --- | --- | --- |
| FE-01 | Channel manager / OTA connectivity | Real-time inventory and rate distribution |
| FE-02 | Multi-property management with consolidated reporting | Group-level roles and dashboards |
| FE-03 | Restaurant POS integration | Automated folio posting |
| FE-04 | Accounting system integration | Journal export/API |
| FE-05 | Loyalty programme | Points, tiers, member rates |
| FE-06 | Revenue management analytics | Pickup, pace, forecasting, rate recommendations |
| FE-07 | Door lock / key card integration | Vendor-specific |
| FE-08 | Self check-in kiosk / mobile check-in | Requires identity verification design |
| FE-09 | Native or PWA mobile apps for housekeeping and managers | Offline support |
| FE-10 | Day-use and hourly rates | Rate model extension (A-18) |

# 20. Requirements Traceability Matrix

The matrix traces every functional requirement from business objective and user role to module, business rule, acceptance test and priority. Non-functional requirements are traced to their verification methods in Appendix B. All test statuses are “Not run”.

| Req. ID | Description | Business Objective | User Role(s) | Module | Business Rule | Acceptance Test | Priority |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FR-DASH-001 | The system shall display role-specific dashboard widgets based on the user’s permissions. | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | — | AT-DASH-03 | Must |
| FR-DASH-002 | The system shall display total rooms, available rooms, occupied rooms, out-of-order rooms and rooms reserved… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | BR-019 | AT-DASH-01 | Must |
| FR-DASH-003 | The system shall display counts of rooms by housekeeping status (Dirty, Cleaning in Progress, Clean,… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | BR-018 | AT-DASH-03 | Must |
| FR-DASH-004 | The system shall display expected and completed arrivals and departures for the business date with links to… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | — | AT-DASH-101 | Must |
| FR-DASH-005 | The system shall calculate and display the occupancy rate for the business date as occupied rooms ÷ available… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | BR-042 | AT-DASH-01 | Must |
| FR-DASH-006 | The system shall display posted room revenue, service revenue and total revenue for a selected period,… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | BR-013 | AT-DASH-02 | Must |
| FR-DASH-007 | The system shall display payments collected for a selected period by payment method and currency, separately… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | BR-021 | AT-DASH-02 | Must |
| FR-DASH-008 | The system shall display total outstanding in-house folio balances and accounts-receivable balances as of the… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | BR-015 | AT-DASH-102 | Must |
| FR-DASH-009 | The system shall display booking-trend charts (reservations created and room nights on the books) for a… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | — | AT-DASH-103 | Should |
| FR-DASH-010 | The system shall display daily revenue-trend charts for a selected period. | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | — | AT-DASH-104 | Should |
| FR-DASH-011 | The system shall display housekeeping task counts by status for the business date. | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | — | AT-DASH-105 | Should |
| FR-DASH-012 | The system shall provide date and period filters (today, yesterday, this week, this month, custom range)… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | BR-025 | AT-DASH-04 | Must |
| FR-DASH-013 | The system shall allow the user to click an indicator to open the underlying filtered list. | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | — | AT-DASH-106 | Should |
| FR-DASH-014 | The system shall show the time at which dashboard values were calculated and refresh them automatically at a… | BO-02, BO-06 | OWNER, GM, FOM, RECEPT, RESV, ACCT, HKSUP, MAINT, INVOFF,… | DASH | — | AT-DASH-107 | Should |
| FR-ROOM-001 | The system shall allow authorised users to create, update, view and deactivate room types with code, names… | BO-01, BO-02, BO-06 | GM | ROOM | — | AT-ROOM-101 | Must |
| FR-ROOM-002 | The system shall record for each room type the maximum adults, maximum children, maximum occupancy and… | BO-01, BO-02, BO-06 | GM | ROOM | BR-005 | AT-ROOM-102 | Must |
| FR-ROOM-003 | The system shall record bed configurations (bed type and quantity) for each room type. | BO-01, BO-02, BO-06 | GM | ROOM | — | AT-ROOM-103 | Must |
| FR-ROOM-004 | The system shall maintain a configurable amenity list and allow amenities to be assigned to room types and… | BO-01, BO-02, BO-06 | GM | ROOM | — | AT-ROOM-104 | Should |
| FR-ROOM-005 | The system shall allow authorised users to create, update, view and deactivate individual rooms with room… | BO-01, BO-02, BO-06 | GM | ROOM | BR-001 | AT-ROOM-01 | Must |
| FR-ROOM-006 | The system shall reject a room number that already exists in the same property. | BO-01, BO-02, BO-06 | GM | ROOM | BR-001 | AT-ROOM-01 | Must |
| FR-ROOM-007 | The system shall maintain buildings and floors for the property and require each room to reference one floor. | BO-01, BO-02, BO-06 | GM | ROOM | — | AT-ROOM-105 | Should |
| FR-ROOM-008 | The system shall allow rate plans (e.g., Standard, Breakfast Included, Corporate, Long Stay) to be defined… | BO-01, BO-02, BO-06 | GM | ROOM | BR-010 | AT-ROOM-106 | Must |
| FR-ROOM-009 | The system shall store a standard nightly rate per rate plan and room type. | BO-01, BO-02, BO-06 | GM | ROOM | BR-010 | AT-ROOM-02 | Must |
| FR-ROOM-010 | The system shall store weekend rates for configurable weekend days per rate plan and room type. | BO-01, BO-02, BO-06 | GM | ROOM | BR-010 | AT-ROOM-02 | Should |
| FR-ROOM-011 | The system shall store seasonal rates for date ranges and reject overlapping seasons for the same rate plan… | BO-01, BO-02, BO-06 | GM | ROOM | BR-011 | AT-ROOM-02, AT-ROOM-03 | Should |
| FR-ROOM-012 | The system shall store special-date rates (e.g., holidays, events) that take precedence over seasonal and… | BO-01, BO-02, BO-06 | GM | ROOM | BR-010 | AT-ROOM-02 | Should |
| FR-ROOM-013 | The system shall store extra-person charges per night for adults and children above the base occupancy. | BO-01, BO-02, BO-06 | GM | ROOM | BR-005 | AT-ROOM-107 | Must |
| FR-ROOM-014 | The system shall calculate the nightly rate for a given room type, rate plan, date and occupancy using the… | BO-01, BO-02, BO-06 | GM | ROOM | BR-010 | AT-ROOM-02 | Must |
| FR-ROOM-015 | The system shall calculate room-type availability for a date range using the method in Section 6.2. | BO-01, BO-02, BO-06 | GM | ROOM | BR-004, BR-045 | AT-ROOM-04 | Must |
| FR-ROOM-016 | The system shall calculate specific-room availability for a date range, excluding rooms with overlapping… | BO-01, BO-02, BO-06 | GM | ROOM | BR-003, BR-019 | AT-ROOM-05 | Must |
| FR-ROOM-017 | The system shall allow authorised users to block rooms for house use or holds for a date range with a reason,… | BO-01, BO-02, BO-06 | GM | ROOM | BR-019 | AT-ROOM-108 | Should |
| FR-ROOM-018 | The system shall display each room’s current inventory status, housekeeping status and occupancy status as… | BO-01, BO-02, BO-06 | GM | ROOM | BR-028 | AT-ROOM-06 | Must |
| FR-ROOM-019 | The system shall display a room history showing stays, room moves, housekeeping tasks, maintenance work… | BO-01, BO-02, BO-06 | GM | ROOM | — | AT-ROOM-109 | Should |
| FR-ROOM-020 | The system shall search and filter rooms by number, type, floor, building, inventory status, housekeeping… | BO-01, BO-02, BO-06 | GM | ROOM | — | AT-ROOM-110 | Must |
| FR-ROOM-021 | The system shall prevent deactivation of a room type or room that has future reservations or assignments and… | BO-01, BO-02, BO-06 | GM | ROOM | — | AT-ROOM-111 | Must |
| FR-ROOM-022 | The system shall display a room-status board showing all rooms with colour-coded statuses and text labels. | BO-01, BO-02, BO-06 | GM | ROOM | — | AT-ROOM-06 | Must |
| FR-RES-001 | The system shall search availability by arrival date, departure date, adults, children and optional room type… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-004, BR-010 | AT-RES-101 | Must |
| FR-RES-002 | The system shall create an individual reservation with one or more room lines, each with room type, rate… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-002, BR-005 | AT-RES-102 | Must |
| FR-RES-003 | The system shall create a walk-in reservation with arrival on the current business date for immediate… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-002 | AT-RES-103 | Must |
| FR-RES-004 | The system shall create a group reservation with a master record, group name, contact, multiple room lines… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-031 | AT-RES-104 | Should |
| FR-RES-005 | The system shall support group blocks that hold a number of rooms per type and night until a release date,… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-031 | AT-RES-105 | Could |
| FR-RES-006 | The system shall allow a reservation room line to be booked by room type without a specific room assigned. | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | — | AT-RES-04 | Must |
| FR-RES-007 | The system shall allow assignment of a specific eligible room to a room line and reject assignments that… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-003 | AT-RES-02, AT-RES-03 | Must |
| FR-RES-008 | The system shall generate a unique, non-sequential-guessable booking reference for each reservation (e.g., 8… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | — | AT-RES-106 | Must |
| FR-RES-009 | The system shall link each reservation to a primary guest profile and allow additional guests to be recorded… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | — | AT-RES-107 | Must |
| FR-RES-010 | The system shall record arrival and departure dates and expected arrival time. | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-002 | AT-RES-09 | Must |
| FR-RES-011 | The system shall record adult and child counts per room line and validate them against room-type capacity. | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-005 | AT-RES-108 | Must |
| FR-RES-012 | The system shall calculate the estimated reservation cost per night and in total, including extra-person… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-010, BR-013 | AT-RES-109 | Must |
| FR-RES-013 | The system shall apply discounts within the user’s limit and create an approval request for discounts above… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-012 | AT-RES-06 | Must |
| FR-RES-014 | The system shall record deposits received against a reservation as payments with method, currency and… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-008, BR-021 | AT-RES-110 | Must |
| FR-RES-015 | The system shall confirm a reservation only after re-validating availability inside the save transaction. | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-004 | AT-RES-01, AT-RES-04 | Must |
| FR-RES-016 | The system shall prevent two users from successfully reserving inventory or a specific room for overlapping… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-003, BR-004, BR-045 | AT-RES-01, AT-RES-02 | Must |
| FR-RES-017 | The system shall require an idempotency key for create and confirm requests and return the original result… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | — | AT-RES-05 | Must |
| FR-RES-018 | The system shall allow modification of dates, room types, rooms, occupancy, rate plan and guest details,… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-006 | AT-RES-111 | Must |
| FR-RES-019 | The system shall record every reservation status change and modification with user, time and before/after… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-038 | AT-RES-112 | Must |
| FR-RES-020 | The system shall cancel a reservation with a mandatory reason, release its inventory immediately and… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-007 | AT-RES-07 | Must |
| FR-RES-021 | The system shall apply a calculated cancellation or no-show fee to the reservation’s deposit or as a charge… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-007, BR-008, BR-009 | AT-RES-07 | Should |
| FR-RES-022 | The system shall mark unarrived Confirmed or Guaranteed reservations as No-show during night audit and… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-009 | AT-RES-08 | Must |
| FR-RES-023 | The system shall record early-arrival and late-departure requests on a reservation for later processing at… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-030 | AT-RES-113 | Should |
| FR-RES-024 | The system shall support tentative reservations with an option date-time and cancel them automatically when… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-046 | AT-RES-114 | Should |
| FR-RES-025 | The system shall generate a booking confirmation document (PDF and printable) in English or Khmer showing… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | — | AT-RES-115 | Must |
| FR-RES-026 | The system shall provide a reservation calendar (timeline) showing rooms and room types against dates with… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | — | AT-RES-116 | Must |
| FR-RES-027 | The system shall search reservations by booking reference, guest name, phone, email, dates, status, room type… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | — | AT-RES-117 | Must |
| FR-RES-028 | The system shall support complimentary and house-use reservations with approval and reason. | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-042 | AT-RES-118 | Should |
| FR-RES-029 | The system shall record the booking source (walk-in, phone, email, website, OTA, travel agent) and market… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | — | AT-RES-119 | Should |
| FR-RES-030 | The system shall prevent check-in, modification of past nights, or cancellation of reservations that are… | BO-01, BO-04 | RECEPT, RESV, FOM, GM | RES | BR-006 | AT-RES-120 | Must |
| FR-GUEST-001 | The system shall create guest profiles with title, first and last name (Latin and optional Khmer script),… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | — | AT-GUEST-101 | Must |
| FR-GUEST-002 | The system shall record guest identification documents (type, number, issuing country, expiry, scan) where… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | BR-022 | AT-GUEST-102 | Must |
| FR-GUEST-003 | The system shall encrypt identification numbers at rest and display them masked except to users with the… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | BR-022 | AT-GUEST-01 | Must |
| FR-GUEST-004 | The system shall record an audit entry each time a full identification number or document image is viewed or… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | BR-022 | AT-GUEST-02 | Must |
| FR-GUEST-005 | The system shall search guests by name (partial, Latin or Khmer), phone, email, ID number (permission… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | — | AT-GUEST-103 | Must |
| FR-GUEST-006 | The system shall check for possible duplicate guests on creation using ID number, phone, email and name +… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | BR-043 | AT-GUEST-03 | Must |
| FR-GUEST-007 | The system shall allow a user to link a reservation to an existing guest instead of creating a new profile. | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | BR-043 | AT-GUEST-03 | Must |
| FR-GUEST-008 | The system shall allow authorised users to merge two guest profiles, moving reservations, stays and folios to… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | BR-043 | AT-GUEST-104 | Should |
| FR-GUEST-009 | The system shall display guest history: reservations, completed stays, nights, total spend and last stay date. | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | — | AT-GUEST-04 | Must |
| FR-GUEST-010 | The system shall record guest preferences (e.g., room location, bed type, pillow, dietary) visible at… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | — | AT-GUEST-105 | Should |
| FR-GUEST-011 | The system shall record guest notes with author and timestamp, including internal flags such as VIP or… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | — | AT-GUEST-106 | Should |
| FR-GUEST-012 | The system shall allow profile updates with change history. | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | BR-038 | AT-GUEST-107 | Must |
| FR-GUEST-013 | The system shall maintain company and travel-agent profiles that can be linked to guests and reservations. | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | — | AT-GUEST-108 | Could |
| FR-GUEST-014 | The system shall support a guest’s request for profile anonymisation by authorised users, retaining financial… | BO-04, BO-08 | RECEPT, RESV, FOM, GM | GUEST | BR-022 | AT-GUEST-109 | Could |
| FR-FO-001 | The system shall display the arrival list for a selected date with reservation status, room assignment, room… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | — | AT-FO-101 | Must |
| FR-FO-002 | The system shall display the departure list for a selected date with room, folio balance and late check-out… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | — | AT-FO-102 | Must |
| FR-FO-003 | The system shall verify at check-in that the reservation is Confirmed or Guaranteed and that the arrival date… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-026 | AT-FO-103 | Must |
| FR-FO-004 | The system shall require the configured guest identification data to be recorded before completing check-in. | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-022, BR-026 | AT-FO-104 | Must |
| FR-FO-005 | The system shall allow only eligible rooms (correct type or approved upgrade, Active, not OOO, Vacant, Clean… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-026, BR-018, BR-019 | AT-FO-01, AT-FO-02 | Must |
| FR-FO-006 | The system shall process a walk-in by creating the reservation, assigning an eligible room and checking in… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-026 | AT-FO-105 | Must |
| FR-FO-007 | The system shall apply the early check-in policy (charge or waiver with permission) when check-in occurs… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-030 | AT-FO-106 | Should |
| FR-FO-008 | The system shall record the actual check-in timestamp and the user who performed it. | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-025 | AT-FO-03 | Must |
| FR-FO-009 | The system shall set the room occupancy to Occupied and the reservation status to Checked-in in the same… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-028 | AT-FO-03 | Must |
| FR-FO-010 | The system shall create a guest folio at check-in and transfer reservation deposits to it. | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-008 | AT-FO-03 | Must |
| FR-FO-011 | The system shall check deposit/guarantee requirements at check-in and allow authorised override with reason. | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-026 | AT-FO-107 | Should |
| FR-FO-012 | The system shall print or display a guest registration card in English or Khmer for signature. | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | — | AT-FO-108 | Should |
| FR-FO-013 | The system shall support room moves for in-house guests to eligible rooms, recording time and reason and… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-032 | AT-FO-109 | Must |
| FR-FO-014 | The system shall apply the late check-out policy (charge or waiver with permission) when check-out occurs… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-030 | AT-FO-06 | Should |
| FR-FO-015 | The system shall calculate the final bill at check-out, including any room nights not yet posted by night… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-015, BR-029 | AT-FO-110 | Must |
| FR-FO-016 | The system shall prevent completion of check-out while the folio balance is not zero, unless the balance is… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-027 | AT-FO-04 | Must |
| FR-FO-017 | The system shall record the actual check-out timestamp and user, set the reservation to Checked-out, set the… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-027, BR-028, BR-018 | AT-FO-05 | Must |
| FR-FO-018 | The system shall create a departure-cleaning task automatically on check-out. | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-018 | AT-FO-05 | Must |
| FR-FO-019 | The system shall not mark a checked-out room as available for same-day sale until housekeeping completes the… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-018 | AT-FO-05 | Must |
| FR-FO-020 | The system shall allow an authorised user to undo a check-in or check-out performed in error within a… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | BR-024 | AT-FO-111 | Should |
| FR-FO-021 | The system shall be idempotent for check-in and check-out requests so that a retried request does not… | BO-01, BO-02, BO-03, BO-04 | RECEPT, FOM, GM | FO | — | AT-FO-112 | Must |
| FR-BILL-001 | The system shall maintain a guest folio per stay (and optional additional folios for split billing) listing… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-015 | AT-BILL-101 | Must |
| FR-BILL-002 | The system shall post room charges per night through night audit with the stored nightly rate, extra-person… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-010, BR-029 | AT-BILL-01 | Must |
| FR-BILL-003 | The system shall allow authorised users to post additional charges (service code, quantity, unit price,… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-036 | AT-BILL-01 | Must |
| FR-BILL-004 | The system shall apply discounts to charge lines within the user’s limit and route larger discounts for… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-012, BR-037 | AT-BILL-01 | Must |
| FR-BILL-005 | The system shall calculate taxes and service charges per line using the configured definitions, calculation… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-013 | AT-BILL-01 | Must |
| FR-BILL-006 | The system shall transfer reservation deposits to the folio at check-in as payment allocations. | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-008 | AT-BILL-102 | Must |
| FR-BILL-007 | The system shall record partial payments and multiple payments against a folio or invoice until the balance… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-014 | AT-BILL-103 | Must |
| FR-BILL-008 | The system shall support configurable payment methods (cash, bank transfer, card via terminal reference,… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-020 | AT-BILL-104 | Must |
| FR-BILL-009 | The system shall record card payments only by terminal/gateway reference, last four digits and approval code,… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | A-12 | AT-BILL-04 | Must |
| FR-BILL-010 | The system shall record for each payment the tendered currency and amount, exchange rate used, base-currency… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-021 | AT-BILL-02 | Must |
| FR-BILL-011 | The system shall apply configurable cash rounding for KHR payments and record any rounding difference as a… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-021 | AT-BILL-02 | Should |
| FR-BILL-012 | The system shall issue a numbered payment receipt for every payment, printable and exportable to PDF in… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-017 | AT-BILL-105 | Must |
| FR-BILL-013 | The system shall issue numbered invoices from a folio (final or interim) showing hotel and payer details,… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-017 | AT-BILL-01 | Must |
| FR-BILL-014 | The system shall allow a charge to be voided before the folio is invoiced by a user with void permission,… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-024 | AT-BILL-05 | Must |
| FR-BILL-015 | The system shall correct invoiced charges only through credit notes or adjustment entries linked to the… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-024, BR-037 | AT-BILL-06 | Must |
| FR-BILL-016 | The system shall run night audit once per business date: post room charges for in-house guests, process… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-029, BR-009 | AT-BILL-08 | Must |
| FR-BILL-017 | The system shall process refunds with reason, method and reference after approval by a different authorised… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-016, BR-037 | AT-BILL-07 | Must |
| FR-BILL-018 | The system shall calculate the outstanding balance of each folio, invoice and guest from transactions, never… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-015 | AT-BILL-01 | Must |
| FR-BILL-019 | The system shall reverse an erroneous payment through an approved reversal record linked to the original,… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-024 | AT-BILL-106 | Must |
| FR-BILL-020 | The system shall transfer a folio balance to a company or accounts-receivable account with authorisation, and… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-027 | AT-BILL-107 | Should |
| FR-BILL-021 | The system shall require an idempotency key for payment, refund and reversal requests and prevent duplicate… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | — | AT-BILL-03 | Must |
| FR-BILL-022 | The system shall open and close cashier shifts per user, recording opening float per currency, and computing… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-041 | AT-BILL-09 | Must |
| FR-BILL-023 | The system shall produce a shift report showing payments and refunds by method and currency, expected versus… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-041 | AT-BILL-09 | Must |
| FR-BILL-024 | The system shall produce a daily cash summary and payment reconciliation per business date, matching payments… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | — | AT-BILL-108 | Must |
| FR-BILL-025 | The system shall export invoices and receipts to PDF with embedded Khmer-capable fonts and support browser… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | — | AT-BILL-109 | Must |
| FR-BILL-026 | The system shall support split folios, allowing charges to be routed by category (e.g., room to company… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | — | AT-BILL-110 | Should |
| FR-BILL-027 | The system shall prevent posting to folios of checked-out stays except by authorised late-charge posting with… | BO-03, BO-08, BO-09 | RECEPT, FOM, ACCT, GM, OWNER | BILL | BR-024 | AT-BILL-111 | Should |
| FR-HK-001 | The system shall maintain a housekeeping status for each room (Dirty, Cleaning in Progress, Clean, Inspected)… | BO-02, BO-05 | HKSUP, HKSTAFF | HK | BR-028 | AT-HK-101 | Must |
| FR-HK-002 | The system shall create departure-cleaning tasks automatically on check-out and room move. | BO-02, BO-05 | HKSUP, HKSTAFF | HK | BR-018 | AT-HK-01 | Must |
| FR-HK-003 | The system shall generate daily stayover-cleaning tasks for occupied rooms according to a configurable… | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-102 | Should |
| FR-HK-004 | The system shall allow supervisors to assign and reassign tasks to housekeeping staff. | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-103 | Should |
| FR-HK-005 | The system shall allow assigned staff to start, pause and complete tasks, recording timestamps. | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-104 | Should |
| FR-HK-006 | The system shall allow supervisors to inspect cleaned rooms and mark them Inspected or return them to Dirty… | BO-02, BO-05 | HKSUP, HKSTAFF | HK | BR-018 | AT-HK-02, AT-HK-03 | Should |
| FR-HK-007 | The system shall make a vacant room eligible for check-in only when its housekeeping status is Clean (or… | BO-02, BO-05 | HKSUP, HKSTAFF | HK | BR-018 | AT-HK-02 | Must |
| FR-HK-008 | The system shall record Do Not Disturb and Refused Service flags on occupied rooms for the day. | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-105 | Should |
| FR-HK-009 | The system shall record room damage reports with description and photos, optionally creating a maintenance… | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-04 | Should |
| FR-HK-010 | The system shall record lost-and-found items with room, date, finder, description, storage location and… | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-106 | Should |
| FR-HK-011 | The system shall show housekeeping history per room and per staff member. | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-107 | Should |
| FR-HK-012 | The system shall display staff workload (assigned, completed, average duration) for the day. | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-108 | Could |
| FR-HK-013 | The system shall allow housekeeping tasks and statuses to be updated from mobile and tablet browsers. | BO-02, BO-05 | HKSUP, HKSTAFF | HK | — | AT-HK-109 | Should |
| FR-MNT-001 | The system shall allow any staff user to report a maintenance issue with location (room or area),… | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-101 | Should |
| FR-MNT-002 | The system shall create work orders with priority (Critical, High, Medium, Low), category, location and due… | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-102 | Should |
| FR-MNT-003 | The system shall allow assignment of work orders to maintenance staff or external contractors. | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-103 | Should |
| FR-MNT-004 | The system shall track work order status (Open, Assigned, In Progress, On Hold, Completed, Verified,… | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-104 | Should |
| FR-MNT-005 | The system shall allow authorised users to place a room Out of Order or Out of Service for a date range with… | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | BR-019 | AT-MNT-02 | Must |
| FR-MNT-006 | The system shall prevent saving an OOO block while the room is occupied or while active reservation… | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | BR-019, BR-003 | AT-MNT-01 | Must |
| FR-MNT-007 | The system shall release the room block when the work order is verified and set the room housekeeping status… | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | BR-018, BR-019 | AT-MNT-03 | Should |
| FR-MNT-008 | The system shall maintain equipment records (asset tag, type, location, supplier, warranty, service interval). | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-105 | Could |
| FR-MNT-009 | The system shall generate preventive maintenance work orders from schedules. | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-106 | Could |
| FR-MNT-010 | The system shall record labour and contractor costs on work orders. | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-107 | Should |
| FR-MNT-011 | The system shall record spare parts used on work orders and issue them from inventory. | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | BR-023 | AT-MNT-108 | Should |
| FR-MNT-012 | The system shall require completion notes and verification by a supervisor or front office manager for High… | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-109 | Should |
| FR-MNT-013 | The system shall show maintenance history per room and equipment. | BO-05, BO-07 | MAINT, FOM, GM, HKSUP | MNT | — | AT-MNT-110 | Should |
| FR-SVC-001 | The system shall allow enabling or disabling service outlets (restaurant, bar, laundry, minibar, spa,… | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | BR-036 | AT-SVC-02 | Must |
| FR-SVC-002 | The system shall maintain service categories and service products with code, names (English/Khmer), unit,… | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | BR-013 | AT-SVC-101 | Should |
| FR-SVC-003 | The system shall maintain price changes with effective dates without altering previously posted charges. | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | — | AT-SVC-102 | Should |
| FR-SVC-004 | The system shall record service orders with outlet, guest/folio or non-resident customer, items, quantities… | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | — | AT-SVC-03 | Should |
| FR-SVC-005 | The system shall limit service staff to posting for their assigned outlet(s). | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | BR-036 | AT-SVC-01 | Should |
| FR-SVC-006 | The system shall post service order lines as folio charges with taxes and service charges calculated per… | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | BR-013 | AT-SVC-03 | Should |
| FR-SVC-007 | The system shall record minibar consumption per room and post it to the occupying guest’s folio. | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | — | AT-SVC-103 | Could |
| FR-SVC-008 | The system shall record laundry items and post charges on completion. | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | — | AT-SVC-104 | Could |
| FR-SVC-009 | The system shall allow authorised correction of posted service charges through void (before invoicing) or… | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | BR-024 | AT-SVC-105 | Should |
| FR-SVC-010 | The system shall produce service revenue by outlet, category and product. | BO-03 | SVCSTAFF, RECEPT, FOM, GM, ACCT | SVC | — | AT-SVC-106 | Should |
| FR-INV-001 | The system shall maintain inventory categories and items with code, name, unit of measure, reorder level,… | BO-07 | INVOFF, HKSUP, MAINT | INV | — | AT-INV-101 | Should |
| FR-INV-002 | The system shall maintain units of measurement and conversions (e.g., box = 12 pieces). | BO-07 | INVOFF, HKSUP, MAINT | INV | — | AT-INV-102 | Should |
| FR-INV-003 | The system shall maintain suppliers with contact details, tax identification (if applicable) and payment… | BO-07 | INVOFF, HKSUP, MAINT | INV | — | AT-INV-103 | Should |
| FR-INV-004 | The system shall record purchase requests and route them for approval. | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-034 | AT-INV-104 | Should |
| FR-INV-005 | The system shall create purchase orders from approved requests and require approval above a configured amount. | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-034 | AT-INV-105 | Should |
| FR-INV-006 | The system shall record stock issues to departments or work orders, reducing stock at current average cost. | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-035 | AT-INV-01 | Should |
| FR-INV-007 | The system shall record goods receipts against purchase orders, supporting partial deliveries and blocking… | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-034 | AT-INV-02 | Should |
| FR-INV-008 | The system shall record stock adjustments with reason and require approval above a configured value. | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-023 | AT-INV-106 | Should |
| FR-INV-009 | The system shall prevent negative stock unless negative stock is enabled. | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-023 | AT-INV-107 | Should |
| FR-INV-010 | The system shall alert inventory users when stock falls to or below the reorder level. | BO-07 | INVOFF, HKSUP, MAINT | INV | — | AT-INV-01 | Should |
| FR-INV-011 | The system shall keep an immutable stock movement history per item and location. | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-024 | AT-INV-108 | Should |
| FR-INV-012 | The system shall value inventory using weighted average cost (or the method chosen in D-13). | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-035 | AT-INV-03 | Should |
| FR-INV-013 | The system shall support physical stock counts with variance reports. | BO-07 | INVOFF, HKSUP, MAINT | INV | BR-023 | AT-INV-109 | Could |
| FR-EXP-001 | The system shall maintain expense categories (e.g., utilities, salaries advance, repairs, supplies,… | BO-07 | ACCT, GM, OWNER | EXP | — | AT-EXP-101 | Should |
| FR-EXP-002 | The system shall register expenses with date, category, description, amount, currency, exchange rate, payment… | BO-07 | ACCT, GM, OWNER | EXP | BR-021 | AT-EXP-102 | Should |
| FR-EXP-003 | The system shall attach supporting documents (PDF/JPEG/PNG) to expenses and require an attachment above a… | BO-07 | ACCT, GM, OWNER | EXP | — | AT-EXP-103 | Should |
| FR-EXP-004 | The system shall route expenses for approval according to role-based limits. | BO-07 | ACCT, GM, OWNER | EXP | BR-033 | AT-EXP-01 | Should |
| FR-EXP-005 | The system shall prevent a user from approving their own expense. | BO-07 | ACCT, GM, OWNER | EXP | BR-037 | AT-EXP-02 | Should |
| FR-EXP-006 | The system shall record rejection with reason and keep rejected expenses visible. | BO-07 | ACCT, GM, OWNER | EXP | BR-033 | AT-EXP-104 | Should |
| FR-EXP-007 | The system shall correct approved expenses only by reversal and re-entry, linked to the original. | BO-07 | ACCT, GM, OWNER | EXP | BR-024 | AT-EXP-105 | Should |
| FR-EXP-008 | The system shall produce daily and monthly expense summaries by category, currency and payment method. | BO-07 | ACCT, GM, OWNER | EXP | — | AT-EXP-106 | Should |
| FR-STAFF-001 | The system shall maintain employee profiles with employee number, names (Latin/Khmer), contact, department,… | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-101 | Should |
| FR-STAFF-002 | The system shall maintain departments and job positions. | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-102 | Should |
| FR-STAFF-003 | The system shall record employment status changes with effective dates. | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-103 | Should |
| FR-STAFF-004 | The system shall keep employee records separate from user accounts and allow an optional one-to-one link. | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-01 | Must |
| FR-STAFF-005 | The system shall notify the System Administrator when an employee linked to an active user account becomes… | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-02 | Should |
| FR-STAFF-006 | The system shall maintain shift schedules per department and employee. | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-104 | Should |
| FR-STAFF-007 | The system shall record attendance (clock-in/out or manual) if the attendance option is enabled. | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-105 | Could |
| FR-STAFF-008 | The system shall assign housekeeping and maintenance staff to tasks only if they are active employees of the… | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-106 | Should |
| FR-STAFF-009 | The system shall provide staff activity summaries from operational records (tasks completed, check-ins… | BO-05 | GM, FOM, HKSUP | STAFF | — | AT-STAFF-107 | Could |
| FR-USER-001 | The system shall allow administrators to create user accounts with username, display name, email, phone,… | BO-08 | SYSADMIN | USER | — | AT-USER-101 | Must |
| FR-USER-002 | The system shall allow administrators to update user account details with change history. | BO-08 | SYSADMIN | USER | BR-038 | AT-USER-102 | Must |
| FR-USER-003 | The system shall allow activation (via invitation or temporary password) and deactivation of accounts. | BO-08 | SYSADMIN | USER | — | AT-USER-04 | Must |
| FR-USER-004 | The system shall revoke all active sessions immediately when an account is deactivated. | BO-08 | SYSADMIN | USER | — | AT-USER-04 | Must |
| FR-USER-005 | The system shall enforce the password policy in BR-039 and store passwords using Argon2id or bcrypt. | BO-08 | SYSADMIN | USER | BR-039 | AT-USER-103 | Must |
| FR-USER-006 | The system shall support administrator-initiated and self-service password reset using single-use,… | BO-08 | SYSADMIN | USER | BR-039 | AT-USER-104 | Must |
| FR-USER-007 | The system shall allow roles to be created, copied, edited and deactivated, and permissions to be assigned to… | BO-08 | SYSADMIN | USER | BR-020 | AT-USER-105 | Must |
| FR-USER-008 | The system shall enforce permissions at the API level for every endpoint (view, create, edit, approve,… | BO-08 | SYSADMIN | USER | BR-020 | AT-USER-01 | Must |
| FR-USER-009 | The system shall allow assignment of one or more roles to a user and prevent users from assigning roles or… | BO-08 | SYSADMIN | USER | BR-037 | AT-USER-03 | Must |
| FR-USER-010 | The system shall lock an account after the configured number of consecutive failed logins and allow… | BO-08 | SYSADMIN | USER | BR-039 | AT-USER-02 | Must |
| FR-USER-011 | The system shall support approval permissions with configurable amount/percentage limits (discounts, refunds,… | BO-08 | SYSADMIN | USER | BR-012, BR-020 | AT-USER-106 | Must |
| FR-USER-012 | The system shall enforce separation of duties so that requester and approver of controlled actions are… | BO-08 | SYSADMIN | USER | BR-037 | AT-USER-107 | Must |
| FR-USER-013 | The system shall expire idle sessions after the configured timeout and allow users and administrators to view… | BO-08 | SYSADMIN | USER | BR-039 | AT-USER-108 | Must |
| FR-USER-014 | The system shall log user activity (logins, logouts, failed logins, permission changes) to the audit trail. | BO-08 | SYSADMIN | USER | BR-038 | AT-USER-02 | Must |
| FR-USER-015 | The system shall require multi-factor authentication for Owner, Hotel Manager, Accountant and System… | BO-08 | SYSADMIN | USER | — | AT-USER-109 | Should |
| FR-USER-016 | The system shall prevent deactivation of the last active System Administrator. | BO-08 | SYSADMIN | USER | — | AT-USER-110 | Must |
| FR-RPT-001 | The system shall produce the Daily Occupancy Report (RPT-01). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-042 | AT-RPT-101 | Must |
| FR-RPT-002 | The system shall produce the Monthly Occupancy Report (RPT-02). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-042 | AT-RPT-02 | Must |
| FR-RPT-003 | The system shall produce the Room Availability Report (RPT-03). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-019 | AT-RPT-102 | Must |
| FR-RPT-004 | The system shall produce the Arrivals Report (RPT-04). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-103 | Must |
| FR-RPT-005 | The system shall produce the Departures Report (RPT-05). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-104 | Must |
| FR-RPT-006 | The system shall produce the Reservation Report (RPT-06). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-105 | Must |
| FR-RPT-007 | The system shall produce the Cancellation Report (RPT-07). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-106 | Should |
| FR-RPT-008 | The system shall produce the No-show Report (RPT-08). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-107 | Should |
| FR-RPT-009 | The system shall produce the Room Revenue Report (RPT-09), labelled as posted net room revenue. | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-013 | AT-RPT-01 | Must |
| FR-RPT-010 | The system shall produce the Total Hotel Revenue Report (RPT-10). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-108 | Must |
| FR-RPT-011 | The system shall produce the Payment Report (RPT-11) by method and currency, labelled as collected payments. | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-021 | AT-RPT-01 | Must |
| FR-RPT-012 | The system shall produce the Cashier Shift Report (RPT-12). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-041 | AT-RPT-109 | Must |
| FR-RPT-013 | The system shall produce the Outstanding Balance Report (RPT-13) as receivables at a point in time. | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-015 | AT-RPT-110 | Must |
| FR-RPT-014 | The system shall produce the Expense Report (RPT-14). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-111 | Should |
| FR-RPT-015 | The system shall produce the Inventory Report (RPT-15). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-112 | Should |
| FR-RPT-016 | The system shall produce the Housekeeping Report (RPT-16). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-113 | Should |
| FR-RPT-017 | The system shall produce the Maintenance Report (RPT-17). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-114 | Should |
| FR-RPT-018 | The system shall produce the Guest History Report (RPT-18). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-022 | AT-RPT-115 | Should |
| FR-RPT-019 | The system shall produce the Staff Activity Report (RPT-19). | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-116 | Could |
| FR-RPT-020 | The system shall produce the Tax Summary Report (RPT-20) by tax definition and period. | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-013 | AT-RPT-117 | Must |
| FR-RPT-021 | The system shall produce the Profitability Report (RPT-21) labelled as an operational estimate based on… | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-118 | Could |
| FR-RPT-022 | The system shall support date, status, room type and other report-specific filters. | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-119 | Must |
| FR-RPT-023 | The system shall export reports to PDF and Excel and support browser printing. | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-03 | Must |
| FR-RPT-024 | The system shall restrict each report to authorised roles and audit exports containing personal or financial… | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | BR-020, BR-038 | AT-RPT-03, AT-RPT-04 | Must |
| FR-RPT-025 | The system shall state on every financial report which measure it shows (gross charges, net revenue,… | BO-06, BO-03 | OWNER, GM, FOM, ACCT, RECEPT | RPT | — | AT-RPT-01 | Must |
| FR-NOTIF-001 | The system shall send reservation confirmation notifications to the guest through enabled channels after… | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-101 | Should |
| FR-NOTIF-002 | The system shall send modification notifications when reservation dates, rooms or prices change. | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-102 | Should |
| FR-NOTIF-003 | The system shall send cancellation notifications including any fee applied. | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-103 | Should |
| FR-NOTIF-004 | The system shall send upcoming arrival reminders a configurable number of days before arrival. | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-104 | Could |
| FR-NOTIF-005 | The system shall create in-app departure reminders for front office for today’s departures with outstanding… | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-105 | Should |
| FR-NOTIF-006 | The system shall send payment reminders for outstanding company/receivable balances per configuration. | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-106 | Could |
| FR-NOTIF-007 | The system shall create in-app notifications for housekeeping task assignments and changes. | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-107 | Should |
| FR-NOTIF-008 | The system shall create maintenance alerts for new Critical/High work orders and overdue work orders. | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-108 | Should |
| FR-NOTIF-009 | The system shall create low-stock notifications for items at or below reorder level. | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-109 | Should |
| FR-NOTIF-010 | The system shall create system alerts for failed backups, failed night audit, integration failures and… | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-01 | Must |
| FR-NOTIF-011 | The system shall manage notification templates per event, channel and language (English/Khmer). | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-02 | Should |
| FR-NOTIF-012 | The system shall send external messages only through configured integrations (email, SMS, messaging) and… | BO-04, BO-05 | System | NOTIF | — | AT-NOTIF-01 | Should |
| FR-PORTAL-001 | The system shall allow guests to register and verify an account by email. | BO-04, BO-10 | GUEST | PORTAL | — | AT-PORTAL-101 | Could |
| FR-PORTAL-002 | The system shall authenticate guests separately from staff, with guest-only permissions. | BO-04, BO-10 | GUEST | PORTAL | BR-040 | AT-PORTAL-102 | Could |
| FR-PORTAL-003 | The system shall provide public availability search for public rate plans without exposing other guests’ data. | BO-04, BO-10 | GUEST | PORTAL | BR-040 | AT-PORTAL-103 | Could |
| FR-PORTAL-004 | The system shall display room type descriptions, photos, amenities, rates and policies in English and Khmer. | BO-04, BO-10 | GUEST | PORTAL | — | AT-PORTAL-104 | Could |
| FR-PORTAL-005 | The system shall create online reservations using the same availability and pricing rules as staff… | BO-04, BO-10 | GUEST | PORTAL | BR-004, BR-040 | AT-PORTAL-105 | Could |
| FR-PORTAL-006 | The system shall hold inventory during online checkout for a configurable time (proposed 10 minutes) and… | BO-04, BO-10 | GUEST | PORTAL | BR-040 | AT-PORTAL-02 | Could |
| FR-PORTAL-007 | The system shall integrate with a payment gateway using hosted payment pages or tokenisation so that card… | BO-04, BO-10 | GUEST | PORTAL | A-12 | AT-PORTAL-106 | Could |
| FR-PORTAL-008 | The system shall confirm prepaid online reservations only after verified gateway confirmation (signed… | BO-04, BO-10 | GUEST | PORTAL | BR-040 | AT-PORTAL-02 | Could |
| FR-PORTAL-009 | The system shall show the guest only their own reservations and allow modification or cancellation according… | BO-04, BO-10 | GUEST | PORTAL | BR-040, BR-007 | AT-PORTAL-01 | Could |
| FR-PORTAL-010 | The system shall allow guests to update their own profile and communication preferences. | BO-04, BO-10 | GUEST | PORTAL | — | AT-PORTAL-107 | Could |
| FR-PORTAL-011 | The system shall apply rate limiting and bot protection to public endpoints. | BO-04, BO-10 | GUEST | PORTAL | — | AT-PORTAL-108 | Could |
| FR-CFG-001 | The system shall store the hotel profile: legal and trading names (English/Khmer), address in local format,… | BO-08, BO-09 | SYSADMIN | CFG | — | AT-CFG-101 | Must |
| FR-CFG-002 | The system shall manage buildings, floors and room numbering conventions. | BO-08, BO-09 | SYSADMIN | CFG | BR-001 | AT-CFG-102 | Should |
| FR-CFG-003 | The system shall configure the base currency and enabled currencies with minor units and cash rounding rules. | BO-08, BO-09 | SYSADMIN | CFG | BR-021 | AT-CFG-103 | Must |
| FR-CFG-004 | The system shall maintain exchange rates with effective date-time, source and entering user, restricted to… | BO-08, BO-09 | SYSADMIN | CFG | BR-044 | AT-CFG-02 | Must |
| FR-CFG-005 | The system shall configure tax and service-charge definitions (name, rate, inclusive/exclusive, applicable… | BO-08, BO-09 | SYSADMIN | CFG | BR-013 | AT-CFG-01 | Must |
| FR-CFG-006 | The system shall configure payment methods and their required reference fields. | BO-08, BO-09 | SYSADMIN | CFG | — | AT-CFG-104 | Must |
| FR-CFG-007 | The system shall configure required guest data fields and identification types. | BO-08, BO-09 | SYSADMIN | CFG | BR-022 | AT-CFG-105 | Must |
| FR-CFG-008 | The system shall configure standard check-in and check-out times and early/late policies. | BO-08, BO-09 | SYSADMIN | CFG | BR-030 | AT-CFG-03 | Must |
| FR-CFG-009 | The system shall configure reservation, deposit, cancellation and no-show policies and attach them to rate… | BO-08, BO-09 | SYSADMIN | CFG | BR-007, BR-008, BR-009 | AT-CFG-106 | Must |
| FR-CFG-010 | The system shall configure invoice, receipt, credit-note and booking-reference numbering series. | BO-08, BO-09 | SYSADMIN | CFG | BR-017 | AT-CFG-107 | Must |
| FR-CFG-011 | The system shall configure languages (English, Khmer), default language, date/time formats and the hotel time… | BO-08, BO-09 | SYSADMIN | CFG | BR-025 | AT-CFG-108 | Must |
| FR-CFG-012 | The system shall manage document templates (invoice, receipt, confirmation, registration card) per language… | BO-08, BO-09 | SYSADMIN | CFG | — | AT-CFG-109 | Should |
| FR-CFG-013 | The system shall configure notification settings and provider connections, storing credentials only in the… | BO-08, BO-09 | SYSADMIN | CFG | — | AT-CFG-110 | Should |
| FR-CFG-014 | The system shall display backup configuration status (schedule, last success) to administrators; backup… | BO-08, BO-09 | SYSADMIN | CFG | — | AT-CFG-111 | Should |
| FR-CFG-015 | The system shall audit every configuration change with before/after values and require approval for financial… | BO-08, BO-09 | SYSADMIN | CFG | BR-038 | AT-CFG-03 | Must |
| FR-AUD-001 | The system shall record login, logout and failed login events with user/attempted username, timestamp, IP… | BO-08 | System | AUD | BR-038 | AT-AUD-101 | Must |
| FR-AUD-002 | The system shall record creation and updates of business records (reservations, guests, rooms, rates, folios,… | BO-08 | System | AUD | BR-038 | AT-AUD-102 | Must |
| FR-AUD-003 | The system shall record reservation modifications and cancellations with reasons. | BO-08 | System | AUD | BR-006, BR-007 | AT-AUD-103 | Must |
| FR-AUD-004 | The system shall record invoice adjustments, voids, credit notes, payment corrections and reversals with… | BO-08 | System | AUD | BR-024 | AT-AUD-02 | Must |
| FR-AUD-005 | The system shall record refund requests and approvals. | BO-08 | System | AUD | BR-016 | AT-AUD-104 | Must |
| FR-AUD-006 | The system shall record user, role and permission changes. | BO-08 | System | AUD | BR-037 | AT-AUD-105 | Must |
| FR-AUD-007 | The system shall record configuration changes. | BO-08 | System | AUD | — | AT-AUD-106 | Must |
| FR-AUD-008 | The system shall record exports of personal or financial data and full views of guest identification numbers. | BO-08 | System | AUD | BR-022 | AT-AUD-107 | Must |
| FR-AUD-009 | The system shall write audit entries in the same database transaction as the audited change. | BO-08 | System | AUD | BR-038 | AT-AUD-03 | Must |
| FR-AUD-010 | The system shall prevent any application user from modifying or deleting audit entries (database role has… | BO-08 | System | AUD | BR-038 | AT-AUD-01 | Must |
| FR-AUD-011 | The system shall provide audit search by date range, user, action, entity type and record, with export. | BO-08 | System | AUD | — | AT-AUD-108 | Must |
| FR-AUD-012 | The system shall mask sensitive values (e.g., identification numbers) in audit before/after data. | BO-08 | System | AUD | BR-022 | AT-AUD-109 | Must |

# 21. Glossary

| Term | Definition |
| --- | --- |
| ADR | Average Daily Rate: room revenue ÷ paid room nights occupied |
| AR (accounts receivable) | Amounts owed by companies or guests after departure, tracked outside in-house folios |
| Availability | Number of rooms of a type (or a specific room) that can be sold for every night of a requested range |
| Base currency | The currency in which charges and financial reports are kept (provisionally USD) |
| Business date | The hotel’s operating date, advanced by night audit; may differ from calendar date after midnight |
| Cashier shift | A user’s accountable period for payments and cash, from opening float to closing count |
| Credit note | A numbered document reversing all or part of an issued invoice |
| Deposit | Advance payment linked to a reservation, transferred to the folio at check-in |
| Folio | The running account of a stay listing charges, taxes, payments and adjustments |
| Group block | Rooms held for a group until a release date |
| House use | A room occupied for hotel purposes without revenue |
| Idempotency key | A client-generated key ensuring an operation is processed at most once |
| Inspection | Supervisor verification that a cleaned room meets standards |
| Invoice | A numbered billing document issued to a payer from a folio |
| Night | A stay date; a reservation from 10 to 13 November has the nights 10, 11 and 12 |
| Night audit | End-of-day process posting room charges, processing no-shows and advancing the business date |
| No-show | A guaranteed/confirmed reservation whose guest did not arrive |
| Occupancy rate | Occupied room nights ÷ available room nights × 100 |
| OOO / OOS | Out of Order (not sellable, removed from inventory) / Out of Service (sellable with caution) |
| Outbox | Database table used to queue work for the background worker in the same transaction as a business change |
| Payment allocation | The application of all or part of a payment to a folio or invoice |
| Rate plan | A named set of pricing and conditions (meal plan, cancellation, deposit) |
| RBAC | Role-Based Access Control |
| RevPAR | Revenue per Available Room: room revenue ÷ available room nights |
| Room line | One booked room within a reservation (reservation_rooms) |
| RPO / RTO | Recovery Point Objective (maximum data loss) / Recovery Time Objective (maximum restoration time) |
| Separation of duties (SoD) | Requirement that requester and approver of a controlled action are different people |
| Walk-in | A guest arriving without a reservation |

# Appendix A. Functional Requirements Catalogue

Consolidated list of all functional requirements (Deliverable 2). Full context for each module is in Section 6.

| ID | Module | Priority | Requirement | Acceptance Test |
| --- | --- | --- | --- | --- |
| FR-DASH-001 | DASH | Must | The system shall display role-specific dashboard widgets based on the user’s permissions. | AT-DASH-03 |
| FR-DASH-002 | DASH | Must | The system shall display total rooms, available rooms, occupied rooms, out-of-order rooms and rooms reserved for arrival for the selected business date using the definitions in Section 6.1. | AT-DASH-01 |
| FR-DASH-003 | DASH | Must | The system shall display counts of rooms by housekeeping status (Dirty, Cleaning in Progress, Clean, Inspected). | AT-DASH-03 |
| FR-DASH-004 | DASH | Must | The system shall display expected and completed arrivals and departures for the business date with links to the arrival and departure lists. | AT-DASH-101 |
| FR-DASH-005 | DASH | Must | The system shall calculate and display the occupancy rate for the business date as occupied rooms ÷ available rooms × 100, rounded to one decimal place. | AT-DASH-01 |
| FR-DASH-006 | DASH | Must | The system shall display posted room revenue, service revenue and total revenue for a selected period, labelled as posted net revenue excluding taxes. | AT-DASH-02 |
| FR-DASH-007 | DASH | Must | The system shall display payments collected for a selected period by payment method and currency, separately from revenue. | AT-DASH-02 |
| FR-DASH-008 | DASH | Must | The system shall display total outstanding in-house folio balances and accounts-receivable balances as of the current time. | AT-DASH-102 |
| FR-DASH-009 | DASH | Should | The system shall display booking-trend charts (reservations created and room nights on the books) for a selected period. | AT-DASH-103 |
| FR-DASH-010 | DASH | Should | The system shall display daily revenue-trend charts for a selected period. | AT-DASH-104 |
| FR-DASH-011 | DASH | Should | The system shall display housekeeping task counts by status for the business date. | AT-DASH-105 |
| FR-DASH-012 | DASH | Must | The system shall provide date and period filters (today, yesterday, this week, this month, custom range) applied to all period-based widgets. | AT-DASH-04 |
| FR-DASH-013 | DASH | Should | The system shall allow the user to click an indicator to open the underlying filtered list. | AT-DASH-106 |
| FR-DASH-014 | DASH | Should | The system shall show the time at which dashboard values were calculated and refresh them automatically at a configurable interval (proposed 5 minutes). | AT-DASH-107 |
| FR-ROOM-001 | ROOM | Must | The system shall allow authorised users to create, update, view and deactivate room types with code, names (English/Khmer), description and category. | AT-ROOM-101 |
| FR-ROOM-002 | ROOM | Must | The system shall record for each room type the maximum adults, maximum children, maximum occupancy and maximum extra beds. | AT-ROOM-102 |
| FR-ROOM-003 | ROOM | Must | The system shall record bed configurations (bed type and quantity) for each room type. | AT-ROOM-103 |
| FR-ROOM-004 | ROOM | Should | The system shall maintain a configurable amenity list and allow amenities to be assigned to room types and overridden per room. | AT-ROOM-104 |
| FR-ROOM-005 | ROOM | Must | The system shall allow authorised users to create, update, view and deactivate individual rooms with room number, room type, floor, building, view/features and notes. | AT-ROOM-01 |
| FR-ROOM-006 | ROOM | Must | The system shall reject a room number that already exists in the same property. | AT-ROOM-01 |
| FR-ROOM-007 | ROOM | Should | The system shall maintain buildings and floors for the property and require each room to reference one floor. | AT-ROOM-105 |
| FR-ROOM-008 | ROOM | Must | The system shall allow rate plans (e.g., Standard, Breakfast Included, Corporate, Long Stay) to be defined with currency, meal inclusion, cancellation policy and deposit policy. | AT-ROOM-106 |
| FR-ROOM-009 | ROOM | Must | The system shall store a standard nightly rate per rate plan and room type. | AT-ROOM-02 |
| FR-ROOM-010 | ROOM | Should | The system shall store weekend rates for configurable weekend days per rate plan and room type. | AT-ROOM-02 |
| FR-ROOM-011 | ROOM | Should | The system shall store seasonal rates for date ranges and reject overlapping seasons for the same rate plan and room type. | AT-ROOM-02, AT-ROOM-03 |
| FR-ROOM-012 | ROOM | Should | The system shall store special-date rates (e.g., holidays, events) that take precedence over seasonal and weekend rates. | AT-ROOM-02 |
| FR-ROOM-013 | ROOM | Must | The system shall store extra-person charges per night for adults and children above the base occupancy. | AT-ROOM-107 |
| FR-ROOM-014 | ROOM | Must | The system shall calculate the nightly rate for a given room type, rate plan, date and occupancy using the precedence in BR-010. | AT-ROOM-02 |
| FR-ROOM-015 | ROOM | Must | The system shall calculate room-type availability for a date range using the method in Section 6.2. | AT-ROOM-04 |
| FR-ROOM-016 | ROOM | Must | The system shall calculate specific-room availability for a date range, excluding rooms with overlapping assignments or OOO blocks. | AT-ROOM-05 |
| FR-ROOM-017 | ROOM | Should | The system shall allow authorised users to block rooms for house use or holds for a date range with a reason, removing them from sellable inventory. | AT-ROOM-108 |
| FR-ROOM-018 | ROOM | Must | The system shall display each room’s current inventory status, housekeeping status and occupancy status as separate fields. | AT-ROOM-06 |
| FR-ROOM-019 | ROOM | Should | The system shall display a room history showing stays, room moves, housekeeping tasks, maintenance work orders and status changes. | AT-ROOM-109 |
| FR-ROOM-020 | ROOM | Must | The system shall search and filter rooms by number, type, floor, building, inventory status, housekeeping status, occupancy and features. | AT-ROOM-110 |
| FR-ROOM-021 | ROOM | Must | The system shall prevent deactivation of a room type or room that has future reservations or assignments and list the affected reservations. | AT-ROOM-111 |
| FR-ROOM-022 | ROOM | Must | The system shall display a room-status board showing all rooms with colour-coded statuses and text labels. | AT-ROOM-06 |
| FR-RES-001 | RES | Must | The system shall search availability by arrival date, departure date, adults, children and optional room type and rate plan, returning available room types with nightly and total prices. | AT-RES-101 |
| FR-RES-002 | RES | Must | The system shall create an individual reservation with one or more room lines, each with room type, rate plan, occupancy and nightly rates. | AT-RES-102 |
| FR-RES-003 | RES | Must | The system shall create a walk-in reservation with arrival on the current business date for immediate check-in. | AT-RES-103 |
| FR-RES-004 | RES | Should | The system shall create a group reservation with a master record, group name, contact, multiple room lines and a billing arrangement (individual, master, split). | AT-RES-104 |
| FR-RES-005 | RES | Could | The system shall support group blocks that hold a number of rooms per type and night until a release date, after which unpicked rooms are released automatically. | AT-RES-105 |
| FR-RES-006 | RES | Must | The system shall allow a reservation room line to be booked by room type without a specific room assigned. | AT-RES-04 |
| FR-RES-007 | RES | Must | The system shall allow assignment of a specific eligible room to a room line and reject assignments that conflict with another active assignment. | AT-RES-02, AT-RES-03 |
| FR-RES-008 | RES | Must | The system shall generate a unique, non-sequential-guessable booking reference for each reservation (e.g., 8 alphanumeric characters excluding ambiguous characters). | AT-RES-106 |
| FR-RES-009 | RES | Must | The system shall link each reservation to a primary guest profile and allow additional guests to be recorded per room line. | AT-RES-107 |
| FR-RES-010 | RES | Must | The system shall record arrival and departure dates and expected arrival time. | AT-RES-09 |
| FR-RES-011 | RES | Must | The system shall record adult and child counts per room line and validate them against room-type capacity. | AT-RES-108 |
| FR-RES-012 | RES | Must | The system shall calculate the estimated reservation cost per night and in total, including extra-person charges, discounts, service charges and taxes, labelled as an estimate. | AT-RES-109 |
| FR-RES-013 | RES | Must | The system shall apply discounts within the user’s limit and create an approval request for discounts above the limit. | AT-RES-06 |
| FR-RES-014 | RES | Must | The system shall record deposits received against a reservation as payments with method, currency and reference, and issue a deposit receipt. | AT-RES-110 |
| FR-RES-015 | RES | Must | The system shall confirm a reservation only after re-validating availability inside the save transaction. | AT-RES-01, AT-RES-04 |
| FR-RES-016 | RES | Must | The system shall prevent two users from successfully reserving inventory or a specific room for overlapping nights beyond availability, using database locking and constraints as described in Section 6.3. | AT-RES-01, AT-RES-02 |
| FR-RES-017 | RES | Must | The system shall require an idempotency key for create and confirm requests and return the original result for duplicate requests. | AT-RES-05 |
| FR-RES-018 | RES | Must | The system shall allow modification of dates, room types, rooms, occupancy, rate plan and guest details, re-validating availability and re-pricing according to BR-006. | AT-RES-111 |
| FR-RES-019 | RES | Must | The system shall record every reservation status change and modification with user, time and before/after values. | AT-RES-112 |
| FR-RES-020 | RES | Must | The system shall cancel a reservation with a mandatory reason, release its inventory immediately and calculate any cancellation fee from the attached policy. | AT-RES-07 |
| FR-RES-021 | RES | Should | The system shall apply a calculated cancellation or no-show fee to the reservation’s deposit or as a charge only after confirmation by an authorised user. | AT-RES-07 |
| FR-RES-022 | RES | Must | The system shall mark unarrived Confirmed or Guaranteed reservations as No-show during night audit and release remaining nights. | AT-RES-08 |
| FR-RES-023 | RES | Should | The system shall record early-arrival and late-departure requests on a reservation for later processing at check-in/check-out. | AT-RES-113 |
| FR-RES-024 | RES | Should | The system shall support tentative reservations with an option date-time and cancel them automatically when the option expires. | AT-RES-114 |
| FR-RES-025 | RES | Must | The system shall generate a booking confirmation document (PDF and printable) in English or Khmer showing reference, dates, rooms, rates, policies and deposit. | AT-RES-115 |
| FR-RES-026 | RES | Must | The system shall provide a reservation calendar (timeline) showing rooms and room types against dates with reservations as bars. | AT-RES-116 |
| FR-RES-027 | RES | Must | The system shall search reservations by booking reference, guest name, phone, email, dates, status, room type and group. | AT-RES-117 |
| FR-RES-028 | RES | Should | The system shall support complimentary and house-use reservations with approval and reason. | AT-RES-118 |
| FR-RES-029 | RES | Should | The system shall record the booking source (walk-in, phone, email, website, OTA, travel agent) and market segment for each reservation. | AT-RES-119 |
| FR-RES-030 | RES | Must | The system shall prevent check-in, modification of past nights, or cancellation of reservations that are Checked-out, Cancelled or No-show, except through an authorised reinstatement. | AT-RES-120 |
| FR-GUEST-001 | GUEST | Must | The system shall create guest profiles with title, first and last name (Latin and optional Khmer script), gender, date of birth, nationality, phone, email, address and preferred language. | AT-GUEST-101 |
| FR-GUEST-002 | GUEST | Must | The system shall record guest identification documents (type, number, issuing country, expiry, scan) where required by configuration. | AT-GUEST-102 |
| FR-GUEST-003 | GUEST | Must | The system shall encrypt identification numbers at rest and display them masked except to users with the ID-view permission. | AT-GUEST-01 |
| FR-GUEST-004 | GUEST | Must | The system shall record an audit entry each time a full identification number or document image is viewed or exported. | AT-GUEST-02 |
| FR-GUEST-005 | GUEST | Must | The system shall search guests by name (partial, Latin or Khmer), phone, email, ID number (permission required), booking reference and company. | AT-GUEST-103 |
| FR-GUEST-006 | GUEST | Must | The system shall check for possible duplicate guests on creation using ID number, phone, email and name + date of birth, and present matches before saving. | AT-GUEST-03 |
| FR-GUEST-007 | GUEST | Must | The system shall allow a user to link a reservation to an existing guest instead of creating a new profile. | AT-GUEST-03 |
| FR-GUEST-008 | GUEST | Should | The system shall allow authorised users to merge two guest profiles, moving reservations, stays and folios to the surviving profile and recording the merge. | AT-GUEST-104 |
| FR-GUEST-009 | GUEST | Must | The system shall display guest history: reservations, completed stays, nights, total spend and last stay date. | AT-GUEST-04 |
| FR-GUEST-010 | GUEST | Should | The system shall record guest preferences (e.g., room location, bed type, pillow, dietary) visible at reservation and check-in. | AT-GUEST-105 |
| FR-GUEST-011 | GUEST | Should | The system shall record guest notes with author and timestamp, including internal flags such as VIP or restricted guest. | AT-GUEST-106 |
| FR-GUEST-012 | GUEST | Must | The system shall allow profile updates with change history. | AT-GUEST-107 |
| FR-GUEST-013 | GUEST | Could | The system shall maintain company and travel-agent profiles that can be linked to guests and reservations. | AT-GUEST-108 |
| FR-GUEST-014 | GUEST | Could | The system shall support a guest’s request for profile anonymisation by authorised users, retaining financial records as required by retention rules (V-03, V-05). | AT-GUEST-109 |
| FR-FO-001 | FO | Must | The system shall display the arrival list for a selected date with reservation status, room assignment, room readiness, deposit status and special requests. | AT-FO-101 |
| FR-FO-002 | FO | Must | The system shall display the departure list for a selected date with room, folio balance and late check-out requests. | AT-FO-102 |
| FR-FO-003 | FO | Must | The system shall verify at check-in that the reservation is Confirmed or Guaranteed and that the arrival date equals the business date, or apply early check-in rules. | AT-FO-103 |
| FR-FO-004 | FO | Must | The system shall require the configured guest identification data to be recorded before completing check-in. | AT-FO-104 |
| FR-FO-005 | FO | Must | The system shall allow only eligible rooms (correct type or approved upgrade, Active, not OOO, Vacant, Clean or Inspected per D-14, no conflicting assignment) to be assigned at check-in. | AT-FO-01, AT-FO-02 |
| FR-FO-006 | FO | Must | The system shall process a walk-in by creating the reservation, assigning an eligible room and checking in within one workflow. | AT-FO-105 |
| FR-FO-007 | FO | Should | The system shall apply the early check-in policy (charge or waiver with permission) when check-in occurs before the standard check-in time. | AT-FO-106 |
| FR-FO-008 | FO | Must | The system shall record the actual check-in timestamp and the user who performed it. | AT-FO-03 |
| FR-FO-009 | FO | Must | The system shall set the room occupancy to Occupied and the reservation status to Checked-in in the same transaction as the check-in record. | AT-FO-03 |
| FR-FO-010 | FO | Must | The system shall create a guest folio at check-in and transfer reservation deposits to it. | AT-FO-03 |
| FR-FO-011 | FO | Should | The system shall check deposit/guarantee requirements at check-in and allow authorised override with reason. | AT-FO-107 |
| FR-FO-012 | FO | Should | The system shall print or display a guest registration card in English or Khmer for signature. | AT-FO-108 |
| FR-FO-013 | FO | Must | The system shall support room moves for in-house guests to eligible rooms, recording time and reason and setting the previous room Vacant–Dirty. | AT-FO-109 |
| FR-FO-014 | FO | Should | The system shall apply the late check-out policy (charge or waiver with permission) when check-out occurs after the standard time. | AT-FO-06 |
| FR-FO-015 | FO | Must | The system shall calculate the final bill at check-out, including any room nights not yet posted by night audit, early-departure policy effects and late check-out charges. | AT-FO-110 |
| FR-FO-016 | FO | Must | The system shall prevent completion of check-out while the folio balance is not zero, unless the balance is transferred to an approved accounts-receivable account by an authorised user. | AT-FO-04 |
| FR-FO-017 | FO | Must | The system shall record the actual check-out timestamp and user, set the reservation to Checked-out, set the room to Vacant and housekeeping status to Dirty in one transaction. | AT-FO-05 |
| FR-FO-018 | FO | Must | The system shall create a departure-cleaning task automatically on check-out. | AT-FO-05 |
| FR-FO-019 | FO | Must | The system shall not mark a checked-out room as available for same-day sale until housekeeping completes the readiness flow. | AT-FO-05 |
| FR-FO-020 | FO | Should | The system shall allow an authorised user to undo a check-in or check-out performed in error within a configurable window (proposed 30 minutes) if no subsequent dependent transactions exist, recording the reason. | AT-FO-111 |
| FR-FO-021 | FO | Must | The system shall be idempotent for check-in and check-out requests so that a retried request does not duplicate records. | AT-FO-112 |
| FR-BILL-001 | BILL | Must | The system shall maintain a guest folio per stay (and optional additional folios for split billing) listing all charges, taxes, discounts, payments, refunds and adjustments with running balance. | AT-BILL-101 |
| FR-BILL-002 | BILL | Must | The system shall post room charges per night through night audit with the stored nightly rate, extra-person charges and room discounts. | AT-BILL-01 |
| FR-BILL-003 | BILL | Must | The system shall allow authorised users to post additional charges (service code, quantity, unit price, description) to a folio. | AT-BILL-01 |
| FR-BILL-004 | BILL | Must | The system shall apply discounts to charge lines within the user’s limit and route larger discounts for approval. | AT-BILL-01 |
| FR-BILL-005 | BILL | Must | The system shall calculate taxes and service charges per line using the configured definitions, calculation order and rounding, and store the definition version and amounts on each line. | AT-BILL-01 |
| FR-BILL-006 | BILL | Must | The system shall transfer reservation deposits to the folio at check-in as payment allocations. | AT-BILL-102 |
| FR-BILL-007 | BILL | Must | The system shall record partial payments and multiple payments against a folio or invoice until the balance is zero. | AT-BILL-103 |
| FR-BILL-008 | BILL | Must | The system shall support configurable payment methods (cash, bank transfer, card via terminal reference, mobile wallet/QR reference, company account) with required reference fields per method. | AT-BILL-104 |
| FR-BILL-009 | BILL | Must | The system shall record card payments only by terminal/gateway reference, last four digits and approval code, never storing full card numbers or security codes. | AT-BILL-04 |
| FR-BILL-010 | BILL | Must | The system shall record for each payment the tendered currency and amount, exchange rate used, base-currency equivalent, method, reference, cashier, shift and timestamp. | AT-BILL-02 |
| FR-BILL-011 | BILL | Should | The system shall apply configurable cash rounding for KHR payments and record any rounding difference as a separate line. | AT-BILL-02 |
| FR-BILL-012 | BILL | Must | The system shall issue a numbered payment receipt for every payment, printable and exportable to PDF in English or Khmer. | AT-BILL-105 |
| FR-BILL-013 | BILL | Must | The system shall issue numbered invoices from a folio (final or interim) showing hotel and payer details, line items, taxes, totals, payments and balance, in English and/or Khmer. | AT-BILL-01 |
| FR-BILL-014 | BILL | Must | The system shall allow a charge to be voided before the folio is invoiced by a user with void permission, with mandatory reason, keeping the voided line visible. | AT-BILL-05 |
| FR-BILL-015 | BILL | Must | The system shall correct invoiced charges only through credit notes or adjustment entries linked to the original, with reason and approval. | AT-BILL-06 |
| FR-BILL-016 | BILL | Must | The system shall run night audit once per business date: post room charges for in-house guests, process no-shows, flag open shifts and unbalanced folios, and advance the business date; re-running for the same date posts nothing twice. | AT-BILL-08 |
| FR-BILL-017 | BILL | Must | The system shall process refunds with reason, method and reference after approval by a different authorised user, limited to the net amount paid. | AT-BILL-07 |
| FR-BILL-018 | BILL | Must | The system shall calculate the outstanding balance of each folio, invoice and guest from transactions, never from an editable field. | AT-BILL-01 |
| FR-BILL-019 | BILL | Must | The system shall reverse an erroneous payment through an approved reversal record linked to the original, restoring the balance, without deleting the original. | AT-BILL-106 |
| FR-BILL-020 | BILL | Should | The system shall transfer a folio balance to a company or accounts-receivable account with authorisation, and track its later settlement. | AT-BILL-107 |
| FR-BILL-021 | BILL | Must | The system shall require an idempotency key for payment, refund and reversal requests and prevent duplicate postings. | AT-BILL-03 |
| FR-BILL-022 | BILL | Must | The system shall open and close cashier shifts per user, recording opening float per currency, and computing expected cash per currency at closing. | AT-BILL-09 |
| FR-BILL-023 | BILL | Must | The system shall produce a shift report showing payments and refunds by method and currency, expected versus counted cash, and differences requiring approval above tolerance. | AT-BILL-09 |
| FR-BILL-024 | BILL | Must | The system shall produce a daily cash summary and payment reconciliation per business date, matching payments by method to folios and receipts. | AT-BILL-108 |
| FR-BILL-025 | BILL | Must | The system shall export invoices and receipts to PDF with embedded Khmer-capable fonts and support browser printing on A4 and, if configured, 80 mm receipt printers. | AT-BILL-109 |
| FR-BILL-026 | BILL | Should | The system shall support split folios, allowing charges to be routed by category (e.g., room to company folio, extras to guest folio). | AT-BILL-110 |
| FR-BILL-027 | BILL | Should | The system shall prevent posting to folios of checked-out stays except by authorised late-charge posting with reason. | AT-BILL-111 |
| FR-HK-001 | HK | Must | The system shall maintain a housekeeping status for each room (Dirty, Cleaning in Progress, Clean, Inspected) independent of occupancy and inventory status. | AT-HK-101 |
| FR-HK-002 | HK | Must | The system shall create departure-cleaning tasks automatically on check-out and room move. | AT-HK-01 |
| FR-HK-003 | HK | Should | The system shall generate daily stayover-cleaning tasks for occupied rooms according to a configurable schedule. | AT-HK-102 |
| FR-HK-004 | HK | Should | The system shall allow supervisors to assign and reassign tasks to housekeeping staff. | AT-HK-103 |
| FR-HK-005 | HK | Should | The system shall allow assigned staff to start, pause and complete tasks, recording timestamps. | AT-HK-104 |
| FR-HK-006 | HK | Should | The system shall allow supervisors to inspect cleaned rooms and mark them Inspected or return them to Dirty with notes. | AT-HK-02, AT-HK-03 |
| FR-HK-007 | HK | Must | The system shall make a vacant room eligible for check-in only when its housekeeping status is Clean (or Inspected if inspection is mandatory). | AT-HK-02 |
| FR-HK-008 | HK | Should | The system shall record Do Not Disturb and Refused Service flags on occupied rooms for the day. | AT-HK-105 |
| FR-HK-009 | HK | Should | The system shall record room damage reports with description and photos, optionally creating a maintenance work order and a guest-charge request. | AT-HK-04 |
| FR-HK-010 | HK | Should | The system shall record lost-and-found items with room, date, finder, description, storage location and return/disposal status. | AT-HK-106 |
| FR-HK-011 | HK | Should | The system shall show housekeeping history per room and per staff member. | AT-HK-107 |
| FR-HK-012 | HK | Could | The system shall display staff workload (assigned, completed, average duration) for the day. | AT-HK-108 |
| FR-HK-013 | HK | Should | The system shall allow housekeeping tasks and statuses to be updated from mobile and tablet browsers. | AT-HK-109 |
| FR-MNT-001 | MNT | Should | The system shall allow any staff user to report a maintenance issue with location (room or area), description, photos and suggested priority. | AT-MNT-101 |
| FR-MNT-002 | MNT | Should | The system shall create work orders with priority (Critical, High, Medium, Low), category, location and due date. | AT-MNT-102 |
| FR-MNT-003 | MNT | Should | The system shall allow assignment of work orders to maintenance staff or external contractors. | AT-MNT-103 |
| FR-MNT-004 | MNT | Should | The system shall track work order status (Open, Assigned, In Progress, On Hold, Completed, Verified, Cancelled) with timestamps. | AT-MNT-104 |
| FR-MNT-005 | MNT | Must | The system shall allow authorised users to place a room Out of Order or Out of Service for a date range with reason, linked to a work order. | AT-MNT-02 |
| FR-MNT-006 | MNT | Must | The system shall prevent saving an OOO block while the room is occupied or while active reservation assignments exist for the block range, listing them for reassignment. | AT-MNT-01 |
| FR-MNT-007 | MNT | Should | The system shall release the room block when the work order is verified and set the room housekeeping status to Dirty. | AT-MNT-03 |
| FR-MNT-008 | MNT | Could | The system shall maintain equipment records (asset tag, type, location, supplier, warranty, service interval). | AT-MNT-105 |
| FR-MNT-009 | MNT | Could | The system shall generate preventive maintenance work orders from schedules. | AT-MNT-106 |
| FR-MNT-010 | MNT | Should | The system shall record labour and contractor costs on work orders. | AT-MNT-107 |
| FR-MNT-011 | MNT | Should | The system shall record spare parts used on work orders and issue them from inventory. | AT-MNT-108 |
| FR-MNT-012 | MNT | Should | The system shall require completion notes and verification by a supervisor or front office manager for High and Critical work orders. | AT-MNT-109 |
| FR-MNT-013 | MNT | Should | The system shall show maintenance history per room and equipment. | AT-MNT-110 |
| FR-SVC-001 | SVC | Must | The system shall allow enabling or disabling service outlets (restaurant, bar, laundry, minibar, spa, transport, other) per hotel. | AT-SVC-02 |
| FR-SVC-002 | SVC | Should | The system shall maintain service categories and service products with code, names (English/Khmer), unit, price, tax category and active flag. | AT-SVC-101 |
| FR-SVC-003 | SVC | Should | The system shall maintain price changes with effective dates without altering previously posted charges. | AT-SVC-102 |
| FR-SVC-004 | SVC | Should | The system shall record service orders with outlet, guest/folio or non-resident customer, items, quantities and status. | AT-SVC-03 |
| FR-SVC-005 | SVC | Should | The system shall limit service staff to posting for their assigned outlet(s). | AT-SVC-01 |
| FR-SVC-006 | SVC | Should | The system shall post service order lines as folio charges with taxes and service charges calculated per BR-013. | AT-SVC-03 |
| FR-SVC-007 | SVC | Could | The system shall record minibar consumption per room and post it to the occupying guest’s folio. | AT-SVC-103 |
| FR-SVC-008 | SVC | Could | The system shall record laundry items and post charges on completion. | AT-SVC-104 |
| FR-SVC-009 | SVC | Should | The system shall allow authorised correction of posted service charges through void (before invoicing) or credit note. | AT-SVC-105 |
| FR-SVC-010 | SVC | Should | The system shall produce service revenue by outlet, category and product. | AT-SVC-106 |
| FR-INV-001 | INV | Should | The system shall maintain inventory categories and items with code, name, unit of measure, reorder level, storage location and active flag. | AT-INV-101 |
| FR-INV-002 | INV | Should | The system shall maintain units of measurement and conversions (e.g., box = 12 pieces). | AT-INV-102 |
| FR-INV-003 | INV | Should | The system shall maintain suppliers with contact details, tax identification (if applicable) and payment terms. | AT-INV-103 |
| FR-INV-004 | INV | Should | The system shall record purchase requests and route them for approval. | AT-INV-104 |
| FR-INV-005 | INV | Should | The system shall create purchase orders from approved requests and require approval above a configured amount. | AT-INV-105 |
| FR-INV-006 | INV | Should | The system shall record stock issues to departments or work orders, reducing stock at current average cost. | AT-INV-01 |
| FR-INV-007 | INV | Should | The system shall record goods receipts against purchase orders, supporting partial deliveries and blocking over-receipt without approval. | AT-INV-02 |
| FR-INV-008 | INV | Should | The system shall record stock adjustments with reason and require approval above a configured value. | AT-INV-106 |
| FR-INV-009 | INV | Should | The system shall prevent negative stock unless negative stock is enabled. | AT-INV-107 |
| FR-INV-010 | INV | Should | The system shall alert inventory users when stock falls to or below the reorder level. | AT-INV-01 |
| FR-INV-011 | INV | Should | The system shall keep an immutable stock movement history per item and location. | AT-INV-108 |
| FR-INV-012 | INV | Should | The system shall value inventory using weighted average cost (or the method chosen in D-13). | AT-INV-03 |
| FR-INV-013 | INV | Could | The system shall support physical stock counts with variance reports. | AT-INV-109 |
| FR-EXP-001 | EXP | Should | The system shall maintain expense categories (e.g., utilities, salaries advance, repairs, supplies, marketing). | AT-EXP-101 |
| FR-EXP-002 | EXP | Should | The system shall register expenses with date, category, description, amount, currency, exchange rate, payment method, payee and reference. | AT-EXP-102 |
| FR-EXP-003 | EXP | Should | The system shall attach supporting documents (PDF/JPEG/PNG) to expenses and require an attachment above a configurable amount. | AT-EXP-103 |
| FR-EXP-004 | EXP | Should | The system shall route expenses for approval according to role-based limits. | AT-EXP-01 |
| FR-EXP-005 | EXP | Should | The system shall prevent a user from approving their own expense. | AT-EXP-02 |
| FR-EXP-006 | EXP | Should | The system shall record rejection with reason and keep rejected expenses visible. | AT-EXP-104 |
| FR-EXP-007 | EXP | Should | The system shall correct approved expenses only by reversal and re-entry, linked to the original. | AT-EXP-105 |
| FR-EXP-008 | EXP | Should | The system shall produce daily and monthly expense summaries by category, currency and payment method. | AT-EXP-106 |
| FR-STAFF-001 | STAFF | Should | The system shall maintain employee profiles with employee number, names (Latin/Khmer), contact, department, position, start date and employment status. | AT-STAFF-101 |
| FR-STAFF-002 | STAFF | Should | The system shall maintain departments and job positions. | AT-STAFF-102 |
| FR-STAFF-003 | STAFF | Should | The system shall record employment status changes with effective dates. | AT-STAFF-103 |
| FR-STAFF-004 | STAFF | Must | The system shall keep employee records separate from user accounts and allow an optional one-to-one link. | AT-STAFF-01 |
| FR-STAFF-005 | STAFF | Should | The system shall notify the System Administrator when an employee linked to an active user account becomes inactive. | AT-STAFF-02 |
| FR-STAFF-006 | STAFF | Should | The system shall maintain shift schedules per department and employee. | AT-STAFF-104 |
| FR-STAFF-007 | STAFF | Could | The system shall record attendance (clock-in/out or manual) if the attendance option is enabled. | AT-STAFF-105 |
| FR-STAFF-008 | STAFF | Should | The system shall assign housekeeping and maintenance staff to tasks only if they are active employees of the relevant department. | AT-STAFF-106 |
| FR-STAFF-009 | STAFF | Could | The system shall provide staff activity summaries from operational records (tasks completed, check-ins processed, postings). | AT-STAFF-107 |
| FR-USER-001 | USER | Must | The system shall allow administrators to create user accounts with username, display name, email, phone, language and optional employee link. | AT-USER-101 |
| FR-USER-002 | USER | Must | The system shall allow administrators to update user account details with change history. | AT-USER-102 |
| FR-USER-003 | USER | Must | The system shall allow activation (via invitation or temporary password) and deactivation of accounts. | AT-USER-04 |
| FR-USER-004 | USER | Must | The system shall revoke all active sessions immediately when an account is deactivated. | AT-USER-04 |
| FR-USER-005 | USER | Must | The system shall enforce the password policy in BR-039 and store passwords using Argon2id or bcrypt. | AT-USER-103 |
| FR-USER-006 | USER | Must | The system shall support administrator-initiated and self-service password reset using single-use, time-limited tokens. | AT-USER-104 |
| FR-USER-007 | USER | Must | The system shall allow roles to be created, copied, edited and deactivated, and permissions to be assigned to roles. | AT-USER-105 |
| FR-USER-008 | USER | Must | The system shall enforce permissions at the API level for every endpoint (view, create, edit, approve, export, void/delete) and hide unauthorised pages and actions in the user interface. | AT-USER-01 |
| FR-USER-009 | USER | Must | The system shall allow assignment of one or more roles to a user and prevent users from assigning roles or permissions to themselves. | AT-USER-03 |
| FR-USER-010 | USER | Must | The system shall lock an account after the configured number of consecutive failed logins and allow authorised unlock. | AT-USER-02 |
| FR-USER-011 | USER | Must | The system shall support approval permissions with configurable amount/percentage limits (discounts, refunds, voids, adjustments, expenses, stock adjustments). | AT-USER-106 |
| FR-USER-012 | USER | Must | The system shall enforce separation of duties so that requester and approver of controlled actions are different users. | AT-USER-107 |
| FR-USER-013 | USER | Must | The system shall expire idle sessions after the configured timeout and allow users and administrators to view and revoke sessions. | AT-USER-108 |
| FR-USER-014 | USER | Must | The system shall log user activity (logins, logouts, failed logins, permission changes) to the audit trail. | AT-USER-02 |
| FR-USER-015 | USER | Should | The system shall require multi-factor authentication for Owner, Hotel Manager, Accountant and System Administrator roles when MFA is enabled. | AT-USER-109 |
| FR-USER-016 | USER | Must | The system shall prevent deactivation of the last active System Administrator. | AT-USER-110 |
| FR-RPT-001 | RPT | Must | The system shall produce the Daily Occupancy Report (RPT-01). | AT-RPT-101 |
| FR-RPT-002 | RPT | Must | The system shall produce the Monthly Occupancy Report (RPT-02). | AT-RPT-02 |
| FR-RPT-003 | RPT | Must | The system shall produce the Room Availability Report (RPT-03). | AT-RPT-102 |
| FR-RPT-004 | RPT | Must | The system shall produce the Arrivals Report (RPT-04). | AT-RPT-103 |
| FR-RPT-005 | RPT | Must | The system shall produce the Departures Report (RPT-05). | AT-RPT-104 |
| FR-RPT-006 | RPT | Must | The system shall produce the Reservation Report (RPT-06). | AT-RPT-105 |
| FR-RPT-007 | RPT | Should | The system shall produce the Cancellation Report (RPT-07). | AT-RPT-106 |
| FR-RPT-008 | RPT | Should | The system shall produce the No-show Report (RPT-08). | AT-RPT-107 |
| FR-RPT-009 | RPT | Must | The system shall produce the Room Revenue Report (RPT-09), labelled as posted net room revenue. | AT-RPT-01 |
| FR-RPT-010 | RPT | Must | The system shall produce the Total Hotel Revenue Report (RPT-10). | AT-RPT-108 |
| FR-RPT-011 | RPT | Must | The system shall produce the Payment Report (RPT-11) by method and currency, labelled as collected payments. | AT-RPT-01 |
| FR-RPT-012 | RPT | Must | The system shall produce the Cashier Shift Report (RPT-12). | AT-RPT-109 |
| FR-RPT-013 | RPT | Must | The system shall produce the Outstanding Balance Report (RPT-13) as receivables at a point in time. | AT-RPT-110 |
| FR-RPT-014 | RPT | Should | The system shall produce the Expense Report (RPT-14). | AT-RPT-111 |
| FR-RPT-015 | RPT | Should | The system shall produce the Inventory Report (RPT-15). | AT-RPT-112 |
| FR-RPT-016 | RPT | Should | The system shall produce the Housekeeping Report (RPT-16). | AT-RPT-113 |
| FR-RPT-017 | RPT | Should | The system shall produce the Maintenance Report (RPT-17). | AT-RPT-114 |
| FR-RPT-018 | RPT | Should | The system shall produce the Guest History Report (RPT-18). | AT-RPT-115 |
| FR-RPT-019 | RPT | Could | The system shall produce the Staff Activity Report (RPT-19). | AT-RPT-116 |
| FR-RPT-020 | RPT | Must | The system shall produce the Tax Summary Report (RPT-20) by tax definition and period. | AT-RPT-117 |
| FR-RPT-021 | RPT | Could | The system shall produce the Profitability Report (RPT-21) labelled as an operational estimate based on recorded revenue and expenses. | AT-RPT-118 |
| FR-RPT-022 | RPT | Must | The system shall support date, status, room type and other report-specific filters. | AT-RPT-119 |
| FR-RPT-023 | RPT | Must | The system shall export reports to PDF and Excel and support browser printing. | AT-RPT-03 |
| FR-RPT-024 | RPT | Must | The system shall restrict each report to authorised roles and audit exports containing personal or financial data. | AT-RPT-03, AT-RPT-04 |
| FR-RPT-025 | RPT | Must | The system shall state on every financial report which measure it shows (gross charges, net revenue, collected payments, receivables, refunds or expenses) and the period rule used. | AT-RPT-01 |
| FR-NOTIF-001 | NOTIF | Should | The system shall send reservation confirmation notifications to the guest through enabled channels after confirmation. | AT-NOTIF-101 |
| FR-NOTIF-002 | NOTIF | Should | The system shall send modification notifications when reservation dates, rooms or prices change. | AT-NOTIF-102 |
| FR-NOTIF-003 | NOTIF | Should | The system shall send cancellation notifications including any fee applied. | AT-NOTIF-103 |
| FR-NOTIF-004 | NOTIF | Could | The system shall send upcoming arrival reminders a configurable number of days before arrival. | AT-NOTIF-104 |
| FR-NOTIF-005 | NOTIF | Should | The system shall create in-app departure reminders for front office for today’s departures with outstanding balances. | AT-NOTIF-105 |
| FR-NOTIF-006 | NOTIF | Could | The system shall send payment reminders for outstanding company/receivable balances per configuration. | AT-NOTIF-106 |
| FR-NOTIF-007 | NOTIF | Should | The system shall create in-app notifications for housekeeping task assignments and changes. | AT-NOTIF-107 |
| FR-NOTIF-008 | NOTIF | Should | The system shall create maintenance alerts for new Critical/High work orders and overdue work orders. | AT-NOTIF-108 |
| FR-NOTIF-009 | NOTIF | Should | The system shall create low-stock notifications for items at or below reorder level. | AT-NOTIF-109 |
| FR-NOTIF-010 | NOTIF | Must | The system shall create system alerts for failed backups, failed night audit, integration failures and repeated failed logins. | AT-NOTIF-01 |
| FR-NOTIF-011 | NOTIF | Should | The system shall manage notification templates per event, channel and language (English/Khmer). | AT-NOTIF-02 |
| FR-NOTIF-012 | NOTIF | Should | The system shall send external messages only through configured integrations (email, SMS, messaging) and record delivery status and retries. | AT-NOTIF-01 |
| FR-PORTAL-001 | PORTAL | Could | The system shall allow guests to register and verify an account by email. | AT-PORTAL-101 |
| FR-PORTAL-002 | PORTAL | Could | The system shall authenticate guests separately from staff, with guest-only permissions. | AT-PORTAL-102 |
| FR-PORTAL-003 | PORTAL | Could | The system shall provide public availability search for public rate plans without exposing other guests’ data. | AT-PORTAL-103 |
| FR-PORTAL-004 | PORTAL | Could | The system shall display room type descriptions, photos, amenities, rates and policies in English and Khmer. | AT-PORTAL-104 |
| FR-PORTAL-005 | PORTAL | Could | The system shall create online reservations using the same availability and pricing rules as staff reservations. | AT-PORTAL-105 |
| FR-PORTAL-006 | PORTAL | Could | The system shall hold inventory during online checkout for a configurable time (proposed 10 minutes) and release it if payment is not completed. | AT-PORTAL-02 |
| FR-PORTAL-007 | PORTAL | Could | The system shall integrate with a payment gateway using hosted payment pages or tokenisation so that card data never reaches HMS servers. | AT-PORTAL-106 |
| FR-PORTAL-008 | PORTAL | Could | The system shall confirm prepaid online reservations only after verified gateway confirmation (signed callback). | AT-PORTAL-02 |
| FR-PORTAL-009 | PORTAL | Could | The system shall show the guest only their own reservations and allow modification or cancellation according to policy. | AT-PORTAL-01 |
| FR-PORTAL-010 | PORTAL | Could | The system shall allow guests to update their own profile and communication preferences. | AT-PORTAL-107 |
| FR-PORTAL-011 | PORTAL | Could | The system shall apply rate limiting and bot protection to public endpoints. | AT-PORTAL-108 |
| FR-CFG-001 | CFG | Must | The system shall store the hotel profile: legal and trading names (English/Khmer), address in local format, phone, email, website, tax identification (if applicable, V-02), logo and branding colours. | AT-CFG-101 |
| FR-CFG-002 | CFG | Should | The system shall manage buildings, floors and room numbering conventions. | AT-CFG-102 |
| FR-CFG-003 | CFG | Must | The system shall configure the base currency and enabled currencies with minor units and cash rounding rules. | AT-CFG-103 |
| FR-CFG-004 | CFG | Must | The system shall maintain exchange rates with effective date-time, source and entering user, restricted to authorised users, never editing a rate once used. | AT-CFG-02 |
| FR-CFG-005 | CFG | Must | The system shall configure tax and service-charge definitions (name, rate, inclusive/exclusive, applicable categories, calculation order, effective dates) without hard-coded values. | AT-CFG-01 |
| FR-CFG-006 | CFG | Must | The system shall configure payment methods and their required reference fields. | AT-CFG-104 |
| FR-CFG-007 | CFG | Must | The system shall configure required guest data fields and identification types. | AT-CFG-105 |
| FR-CFG-008 | CFG | Must | The system shall configure standard check-in and check-out times and early/late policies. | AT-CFG-03 |
| FR-CFG-009 | CFG | Must | The system shall configure reservation, deposit, cancellation and no-show policies and attach them to rate plans. | AT-CFG-106 |
| FR-CFG-010 | CFG | Must | The system shall configure invoice, receipt, credit-note and booking-reference numbering series. | AT-CFG-107 |
| FR-CFG-011 | CFG | Must | The system shall configure languages (English, Khmer), default language, date/time formats and the hotel time zone. | AT-CFG-108 |
| FR-CFG-012 | CFG | Should | The system shall manage document templates (invoice, receipt, confirmation, registration card) per language with preview. | AT-CFG-109 |
| FR-CFG-013 | CFG | Should | The system shall configure notification settings and provider connections, storing credentials only in the secret store. | AT-CFG-110 |
| FR-CFG-014 | CFG | Should | The system shall display backup configuration status (schedule, last success) to administrators; backup execution is handled by infrastructure. | AT-CFG-111 |
| FR-CFG-015 | CFG | Must | The system shall audit every configuration change with before/after values and require approval for financial settings (taxes, exchange rates if configured, numbering, discount limits). | AT-CFG-03 |
| FR-AUD-001 | AUD | Must | The system shall record login, logout and failed login events with user/attempted username, timestamp, IP address and user agent. | AT-AUD-101 |
| FR-AUD-002 | AUD | Must | The system shall record creation and updates of business records (reservations, guests, rooms, rates, folios, invoices, payments, refunds, expenses, inventory transactions, work orders) with before/after values of changed fields. | AT-AUD-102 |
| FR-AUD-003 | AUD | Must | The system shall record reservation modifications and cancellations with reasons. | AT-AUD-103 |
| FR-AUD-004 | AUD | Must | The system shall record invoice adjustments, voids, credit notes, payment corrections and reversals with reason and approver. | AT-AUD-02 |
| FR-AUD-005 | AUD | Must | The system shall record refund requests and approvals. | AT-AUD-104 |
| FR-AUD-006 | AUD | Must | The system shall record user, role and permission changes. | AT-AUD-105 |
| FR-AUD-007 | AUD | Must | The system shall record configuration changes. | AT-AUD-106 |
| FR-AUD-008 | AUD | Must | The system shall record exports of personal or financial data and full views of guest identification numbers. | AT-AUD-107 |
| FR-AUD-009 | AUD | Must | The system shall write audit entries in the same database transaction as the audited change. | AT-AUD-03 |
| FR-AUD-010 | AUD | Must | The system shall prevent any application user from modifying or deleting audit entries (database role has INSERT and SELECT only). | AT-AUD-01 |
| FR-AUD-011 | AUD | Must | The system shall provide audit search by date range, user, action, entity type and record, with export. | AT-AUD-108 |
| FR-AUD-012 | AUD | Must | The system shall mask sensitive values (e.g., identification numbers) in audit before/after data. | AT-AUD-109 |

# Appendix B. Non-Functional Requirements Catalogue

Consolidated list (Deliverable 3) with measurable targets, verification methods and priorities. All targets are proposed.

| ID | Category | Target | Verification | Priority |
| --- | --- | --- | --- | --- |
| NFR-PERF-001 | Performance | p95 ≤ 2.0 s | Browser-based load test (e.g., Playwright + k6 browser) under the test assumptions | Must |
| NFR-PERF-002 | Performance | p95 ≤ 500 ms; error rate < 0.5 % | API load test (k6 or Locust) | Must |
| NFR-PERF-003 | Performance | p95 ≤ 3.0 s | Load test | Should |
| NFR-PERF-004 | Performance | p95 ≤ 1.0 s | Load test with concurrent searches and bookings | Must |
| NFR-PERF-005 | Performance | p95 ≤ 1.5 s at 10 concurrent confirmations | Concurrency load test | Must |
| NFR-PERF-006 | Performance | p95 ≤ 1.0 s | Load test | Must |
| NFR-PERF-007 | Performance | p95 ≤ 5 s; background completion ≤ 2 min for 1-year reports | Timed report tests | Should |
| NFR-PERF-008 | Performance | Max 300 ms per query | Query plan review; slow-query log | Should |
| NFR-PERF-009 | Performance | Requests > 100 capped | API tests | Must |
| NFR-PERF-010 | Performance | ≤ 5 min | Timed batch test | Must |
| NFR-SEC-001 | Security | MFA enforceable per role | Security tests | Must |
| NFR-SEC-002 | Security | 100 % of role × endpoint matrix outcomes as expected | Automated authorisation test matrix | Must |
| NFR-SEC-003 | Security | No reversible storage | Code review; DB inspection | Must |
| NFR-SEC-004 | Security | As stated | Security tests | Must |
| NFR-SEC-005 | Security | As stated | Header inspection; session tests | Must |
| NFR-SEC-006 | Security | No high/critical findings | SAST (Bandit, Semgrep), DAST (OWASP ZAP) | Must |
| NFR-SEC-007 | Security | Invalid input → 422 with field errors | Negative API tests | Must |
| NFR-SEC-008 | Security | Excess → 429 | Automated tests | Must |
| NFR-SEC-009 | Security | No secrets in repository | gitleaks in CI; review | Must |
| NFR-SEC-010 | Security | As stated | Configuration review; TLS scan | Must |
| NFR-SEC-011 | Security | No such endpoints; DB privileges restrict UPDATE/DELETE on posted amounts | API and DB tests | Must |
| NFR-SEC-012 | Security | Zero card data in DB/logs | Data scan; code review | Must |
| NFR-SEC-013 | Security | As stated | Fault-injection tests | Must |
| NFR-SEC-014 | Security | No open critical at release | CI reports | Must |
| NFR-SEC-015 | Security | Disallowed files rejected | Upload tests | Must |
| NFR-SEC-016 | Security | No unresolved critical/high findings | Assessment report | Should |
| NFR-REL-001 | Reliability and Availability | ≥ 99.5 % per month (≈ 3.6 h maximum unplanned downtime) | External uptime monitoring | Should |
| NFR-REL-002 | Reliability and Availability | No partial records after injected failures | Fault-injection integration tests | Must |
| NFR-REL-003 | Reliability and Availability | ≤ 5 min | Restart tests | Should |
| NFR-REL-004 | Reliability and Availability | Single effect per key | Replay tests | Must |
| NFR-REL-005 | Reliability and Availability | No data loss on brief disconnects (≤ 60 s) | Network-throttling tests | Should |
| NFR-REL-006 | Reliability and Availability | Business records intact | Integration fault tests | Must |
| NFR-REL-007 | Reliability and Availability | Procedure approved and rehearsed | Drill | Should |
| NFR-INT-001 | Data Integrity | Schema review | DB tests | Must |
| NFR-INT-002 | Data Integrity | Violations rejected | Constraint tests | Must |
| NFR-INT-003 | Data Integrity | Violations rejected | Constraint tests | Must |
| NFR-INT-004 | Data Integrity | Zero overlaps in 1,000-iteration concurrency test | Concurrency tests | Must |
| NFR-INT-005 | Data Integrity | No float in money paths | Code review; static checks | Must |
| NFR-INT-006 | Data Integrity | Zero unexplained differences | Injected discrepancy test | Must |
| NFR-INT-007 | Data Integrity | No inconsistent states | Integration tests | Must |
| NFR-INT-008 | Data Integrity | UPDATE/DELETE denied | DB privilege test | Must |
| NFR-INT-009 | Data Integrity | As stated | API tests | Must |
| NFR-USA-001 | Usability | Heuristic review: no major inconsistencies | UX review; UAT | Must |
| NFR-USA-002 | Usability | Median times in UAT with ≥ 3 users | Timed UAT | Should |
| NFR-USA-003 | Usability | Median ≤ 2 min | Timed UAT | Should |
| NFR-USA-004 | Usability | All forms comply | UI tests | Must |
| NFR-USA-005 | Usability | All outputs comply | UI and document tests | Must |
| NFR-USA-006 | Usability | All such actions comply | UI review | Must |
| NFR-USA-007 | Usability | All badges comply | UI review | Must |
| NFR-USA-008 | Usability | Keyboard-only completion of core tasks | Manual test | Should |
| NFR-USA-009 | Usability | No critical axe-core violations | Automated scan + manual review | Should |
| NFR-SCL-001 | Scalability | Targets met | Load test | Must |
| NFR-SCL-002 | Scalability | Two-instance test passes | Deployment test | Should |
| NFR-SCL-003 | Scalability | Design review; test with two properties | DB and API tests | Should |
| NFR-SCL-004 | Scalability | Partition keys present | Design review | Could |
| NFR-SCL-005 | Scalability | Configuration switch | Test | Could |
| NFR-MNT-001 | Maintainability | Code review | Architecture review | Must |
| NFR-MNT-002 | Maintainability | Component inventory | Code review | Must |
| NFR-MNT-003 | Maintainability | Zero lint/type errors on main | CI | Must |
| NFR-MNT-004 | Maintainability | All endpoints documented | Review | Must |
| NFR-MNT-005 | Maintainability | Release checklist | Audit of releases | Must |
| NFR-MNT-006 | Maintainability | Coverage thresholds | CI coverage | Must |
| NFR-MNT-007 | Maintainability | All endpoints comply | API tests | Must |
| NFR-MNT-008 | Maintainability | As stated | Deployment review | Must |
| NFR-MNT-009 | Maintainability | As stated | Repository review | Must |
| NFR-CMP-001 | Compatibility | Core workflows pass | Cross-browser tests | Must |
| NFR-CMP-002 | Compatibility | Workflows pass | Device tests | Should |
| NFR-CMP-003 | Compatibility | Workflows pass | Device tests | Should |
| NFR-CMP-004 | Compatibility | As stated | Open tests | Must |
| NFR-CMP-005 | Compatibility | No clipping; Khmer rendered correctly | Print tests | Must |
| NFR-BKP-001 | Backup and Disaster Recovery | Daily success; WAL lag ≤ 15 min | Backup logs | Must |
| NFR-BKP-002 | Backup and Disaster Recovery | Daily success | Backup logs | Must |
| NFR-BKP-003 | Backup and Disaster Recovery | Verified | Configuration review | Must |
| NFR-BKP-004 | Backup and Disaster Recovery | Inventory matches | Review | Should |
| NFR-BKP-005 | Backup and Disaster Recovery | Alert within 1 h of failure | Alert test | Must |
| NFR-BKP-006 | Backup and Disaster Recovery | Measured in restore test | Restore test | Must |
| NFR-BKP-007 | Backup and Disaster Recovery | Measured in restore test | DR exercise | Must |
| NFR-BKP-008 | Backup and Disaster Recovery | Test reports recorded | Test records | Must |
| NFR-PRIV-001 | Privacy and Compliance | Field-purpose register approved | Review | Must |
| NFR-PRIV-002 | Privacy and Compliance | Authorisation tests pass | Tests | Must |
| NFR-PRIV-003 | Privacy and Compliance | As stated | Export tests | Must |
| NFR-PRIV-004 | Privacy and Compliance | Retention job test passes | Tests | Should |
| NFR-PRIV-005 | Privacy and Compliance | Verified | Review | Must |
| NFR-PRIV-006 | Privacy and Compliance | No real guest data outside production | Review | Must |
| NFR-OBS-001 | Observability | Log review passes | Log inspection | Must |
| NFR-OBS-002 | Observability | Alert test | Monitoring test | Must |
| NFR-OBS-003 | Observability | Dashboards and alerts configured | Review | Should |
| NFR-OBS-004 | Observability | Report available | Review | Should |
| NFR-OBS-005 | Observability | Alert test | Test | Must |
| NFR-OBS-006 | Observability | Alert within 15 min | Fault tests | Must |
| NFR-OBS-007 | Observability | Monitoring active | Review | Must |
| NFR-LOC-001 | Localization | 100 % of UI strings translated before go-live | Translation coverage check | Must |
| NFR-LOC-002 | Localization | Round-trip and search tests pass | Tests | Must |
| NFR-LOC-003 | Localization | Matches approved reference output | Visual tests | Must |
| NFR-LOC-004 | Localization | Calculation tests pass | Unit tests | Must |
| NFR-LOC-005 | Localization | No date shifts across time zones | Tests | Must |
| NFR-LOC-006 | Localization | Formatting tests pass | Tests | Must |
| NFR-LOC-007 | Localization | Forms support both | UI tests | Should |
