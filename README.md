# SolarCRM — Renewable Energy Customer & Installation Management
**Ilham Khan | Computer Science guided portfolio prototype**

A small database-driven application for the operational side of a renewable-energy installation business. It brings together customer records, quotations, project lifecycle tracking and payment receipts. The public demo uses fictional records and local browser storage; the local mode runs against a relational SQLite database.

## Try the project
- Interactive browser demo: [SolarCRM](https://ilham-khan.github.io/solarcrm/)
- Companion analytics prototype: [SolarOps Intelligence](https://github.com/ilham-khan/solarops-intelligence)

## What it demonstrates
- Customer and project creation/editing with input validation
- State-machine workflow: Lead → Quoted → Approved → Installing → Completed; cancellation restrictions
- Approved project payments with overpayment protection and computed outstanding balances
- Search and stage filters, a dashboard, CSV export (including protection from spreadsheet formula injection) and a downloadable sample quotation
- Relational schema with primary/foreign keys, constraints, indexes and a balance view
- Transactional SQLite updates, a local JSON API, and reproducible tests in Python and JavaScript

## Run locally
Requires Python 3.10+; Node.js 18+ is needed only for JavaScript tests. No Python package installation is required.

```bash
python server.py
```

Open **http://127.0.0.1:8000/?mode=sqlite** for the SQLite-backed workspace. The initial database seeds 12 customers, 12 installation projects and 7 payments. The plain URL, or the GitHub Pages demo, uses browser storage and does not transmit edits to a server.

```bash
python -m unittest -v test_solarcrm
node --test test_domain.js
```

## Data model
```mermaid
erDiagram
    CUSTOMERS ||--o{ PROJECTS : commissions
    PROJECTS ||--o{ PAYMENTS : receives
    CUSTOMERS {
        string id PK
        string name
        string city
        string type
    }
    PROJECTS {
        string id PK
        string customer_id FK
        string name
        float capacity
        integer quote
        string stage
        string due
    }
    PAYMENTS {
        string id PK
        string project_id FK
        integer amount
        string date
    }
```

The project balance SQL view aggregates receipts by project. Monetary values are integer PKR. Dates use ISO format. Customer and project IDs are generated in the data service. SQLite enables foreign-key checks on every connection and serializes writes with BEGIN IMMEDIATE. Validation in the domain service rejects invalid stage transitions, closed-project edits, cancellation with receipts, and payments larger than balance.

## Repository map
| File | Purpose |
|---|---|
| index.html, styles.css | Accessible responsive dashboard and record forms |
| domain.js, app.js | Browser state machine, validation, persistence and interface |
| database.py, schema.sql | SQLite relational data layer |
| server.py | Local-only HTTP/JSON API |
| sample_data.json | Fictional seed data |
| test_domain.js, test_solarcrm.py | Automated unit and integrity tests |
| LEARNING_GUIDE.md | Individual learning and extension plan |

## Academic relevance
This guided portfolio prototype is intended for practice in database systems, object-oriented software design, web engineering, software testing, data integrity and information systems. It is prepared as a learning resource for Ilham Khan; independent implementation and extensions should be documented through his own commits and demonstrations. It does not claim actual employment deployment or independently completed coursework.

## Limitations
This is an educational prototype, not production accounting or business software. The browser version stores sample edits in the browser; the SQLite server is local-only and deliberately lacks multi-user authentication, authorisation, refund accounting, tax accounting and production security. Never enter real customer or employer records. Quotes and receipts are for demonstration only. Independent review and extension are expected before any real-world adaptation.

