# PARC–DSV Cloud Platform
## End-to-End Flow — Start to End
### High-Level Design Reference (Stage 3 Presentation)

**Context:** Migration of the PARC Inventory Optimisation Tool (VBA prototype) to a secure, maintainable, scalable cloud operational solution for repair, refurbishment, and remanufacturing spare-parts planning — in partnership with Cardiff PARC Institute and DSV.

---

## Opening (How to Start the Story)

> "I'll walk through the platform in five layers — from data origination at customer and DSV systems, through ingestion and analytics, to the three report packs and order-up-to calculations planners use in Simulation or Planning mode."

**Design START:** Data originates outside the platform (customer ERP, DSV repair ops, returns).  
**Design END:** Planners receive Classification, Forecasting, and Inventory reports plus order-up-to / replenishment recommendations (and ERP/IMS export in Planning mode).

---

## START — Data Origination (Outside the Platform)

Data is created in operational systems, not inside the analytics platform.

| Source | Data | Used for |
|--------|------|----------|
| Customer ERP / WMS | Sales, issues, service events | Forward demand |
| DSV repair / refurb operations | Jobs, parts consumed, stock movements | Planning context |
| Reverse logistics | Returns, RMA, cores | Returns forecast |
| Master data | SKU, part, location, lead time, BOM | All stages |
| Business rules | Service levels, inclusion criteria, horizons | Inventory control |
| Serial linkage (when available) | Unit-level return traceability | Best returns method (track to past sale) |

**Inclusion criteria (from PARC tool):** Not every SKU enters every run. Planners apply rules — minimum history, active in repair programme, in-scope location — before analytics starts.

---

## Layer 1 — Integration & Ingestion

**Purpose:** Extract, validate, apply inclusion rules, land raw data per tenant.

```
Customer ERP / DSV systems / file drops
              ↓
        Extract & schedule
              ↓
        Validate (schema, completeness)
              ↓
        Apply inclusion criteria (which SKUs/parts enter the run)
              ↓
        Land in tenant-scoped raw zone
```

**Output:** Raw but validated files/events per customer / site / run.

**Reference stack:**

| Role | Suggested | Alternative |
|------|-----------|-------------|
| Batch extract | Azure Data Factory / AWS Glue | Airbyte / Fivetran |
| File drops (CSV/XLS) | SFTP / blob storage + event trigger | Managed file gateway |
| Validation | Great Expectations / dbt tests | Custom Python validators |
| Secrets | Key Vault / Secrets Manager | DSV standard |

---

## Layer 2 — Data Platform (Curate & Model)

**Purpose:** Harmonise to PARC schema, build time series, quality, lineage, tenant isolation.

```
Raw data
    ↓
Harmonise to PARC schema (SKU, part, location, time)
    ↓
Build run datasets:
   • demand time series
   • returns time series
   • master / lead times / service levels
    ↓
Quality checks + lineage (snapshot ID for this run)
    ↓
Curated analytical dataset (ready for analytics modules)
```

**Output:** Trusted, versioned dataset for one Simulation or Planning run.

### Logical storage zones

| Zone | Holds | Purpose |
|------|--------|---------|
| Raw | ERP extracts, files, API payloads | Immutable landing, audit |
| Staging | Cleaned, typed, validated | Quality gates, inclusion rules |
| Curated | Demand TS, returns TS, master data | Input to PARC analytics |
| Run outputs | Forecasts, inventory recs, reports | Per Simulation/Planning run |

### Core entities (logical)

- Customer / tenant
- Operation / site / location
- Product / SKU / part
- Time (daily/weekly as PARC requires)
- Demand history
- Returns history
- Master: lead time, service level, supersession
- Run metadata: run_id, mode, snapshot date, config version

**Reference stack:** Snowflake or Databricks (Delta) + dbt; tenant isolation via schema/database or RLS; lineage via Purview / Unity Catalog.

---

## Layer 3 — Analytics Engine (PARC Logic)

**Purpose:** Run the five modules from the PARC tool — the core of the solution.

```
┌─────────────────────────────────────────────────────────┐
│ 3a. CLASSIFICATION                                       │
│     Segment SKUs: fast / slow / intermittent / lumpy   │
│     ABC by value & volume; flag exceptions               │
└───────────────────────────┬─────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│ 3b. DEMAND FORECASTING (forward chain)                   │
│     Method pool → forecast competition → cross-validation│
│     (ES, MA, Croston, SBA, TSB — per demand pattern)    │
│     Output: demand forecast + error/variance per SKU     │
└───────────────────────────┬─────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│ 3c. RETURNS FORECASTING (reverse / circular chain)       │
│     Returns vs past sales / probability / serial track   │
│     Output: expected return stream per SKU/part            │
└───────────────────────────┬─────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│ 3d. INVENTORY CONTROL                                    │
│     Forecast + predictability + service level + lead time│
│     → order-up-to, replenishment qty, safety stock       │
└───────────────────────────┬─────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│ 3e. MERGED INVENTORY CONTROL (per part)                  │
│     Combine forward need + return supply → one part view │
└─────────────────────────────────────────────────────────┘
```

**Returns modelling levels (PARC leaflet):**

1. Treat returns the same way as demand
2. Assume each sale may generate a return (probability)
3. Relate returns to past sales (lagged correlation)
4. Track serialised returns to original sale (best, when data allows)

**Output:** Forecasts, stocking targets, order recommendations, KPIs (calculations — not yet final report format).

**Reference stack:** Python (PARC method libraries) + statsforecast / custom Croston-SBA-TSB; MLflow or versioned packages; containerised jobs (AKS/EKS/Databricks); pytest + golden SKU parity vs VBA.

**Note:** PARC owns the science; engineering owns repeatable, versioned delivery.

---

## Layer 4 — Orchestration (Simulation vs Planning)

**Purpose:** Trigger runs, pass config, execute pipeline, store audit metadata.

| | Simulation | Planning |
|--|------------|----------|
| Trigger | Analyst / PARC what-if | Scheduled operational job |
| Data | Historical snapshot | Latest curated production data |
| Purpose | Test methods & policies | Live replenishment decisions |
| Governance | No ERP posting | Approved for execution |
| VBA equivalent | Simulation mode | Planning mode |

```
Run request (mode + scope + config)
        ↓
Orchestrator loads snapshot + method profile
        ↓
Executes Layer 3 pipeline
        ↓
Stores run results + audit metadata (run_id, config version)
```

**Reference stack:** Apache Airflow or Prefect; run registry in PostgreSQL or warehouse; Git-backed config per customer.

**Migration principle:** Run Simulation until cloud matches VBA; only then enable Planning in pilot.

---

## Layer 5 — Experience & Delivery (End Users)

**Purpose:** Three report packs, planner UI, ERP/IMS integration.

```
Run results
    ↓
Report generation
    ↓
┌──────────────┬──────────────┬──────────────────────┐
│ Classification│ Forecasting │ Inventory             │
│ Report        │ Report      │ Report                │
│ patterns, ABC │ accuracy,   │ order recommendations │
│ exceptions    │ times-best  │ service vs stock KPIs │
└──────────────┴──────────────┴──────────────────────┘
    ↓
Planner UI  +  API / CSV / ERP·IMS export  +  audit log
```

### VBA → Cloud mapping

| VBA today | Cloud target |
|-----------|--------------|
| Control: Classification / Forecasting / Inventory | Run configuration UI |
| Advanced Returns Forecasting (Methods 2+5+6) | Versioned method profile (PARC-owned) |
| Results: select chart / report | Three report packs + export |
| Desktop files | API + ERP export + audit log |

**END — What users receive:**

- **Insights:** demand patterns, forecast accuracy, exceptions
- **Calculations:** forecasts, variance, order-up-to, replenishment quantities
- **Actions:** stocking decisions for repair / refurb / spare parts

**Reference stack:** FastAPI (REST) + Power BI or React UI + SSO (Entra ID) + customer ERP / DSV IMS connectors.

---

## Cross-Cutting — Governance & Platform

| Role | Example stack |
|------|----------------|
| Infrastructure as code | Terraform |
| CI/CD | GitHub Actions / Azure DevOps |
| Monitoring | Datadog / Azure Monitor |
| Security | Encryption, RBAC, audit logs, tenant isolation |

**Framing:** "Cloud-agnostic logical design; physical hosting follows DSV enterprise cloud and security standards."

---

## Full Flow Summary (One Page)

1. **START** — Data born in customer ERP, DSV repair ops, reverse logistics
2. **Layer 1** — Ingest, validate, inclusion rules → raw zone
3. **Layer 2** — Harmonise, curate, quality, lineage → run dataset
4. **Layer 3** — Classify → demand FC → returns FC → inventory → merge per part
5. **Layer 4** — Simulation or Planning orchestration + audit
6. **END** — Classification + Forecasting + Inventory reports → UI + ERP/IMS

---

## 3-Minute Spoken Script

1. "Data originates in customer ERP, DSV repair operations, and reverse logistics — demand, returns, parts master, and service-level targets."

2. "We ingest on a schedule or on demand, validate it, and apply inclusion criteria so only in-scope SKUs enter the run."

3. "We harmonise to a PARC data model — demand and returns time series by SKU and location — with quality checks and a versioned snapshot for every run."

4. "The analytics engine runs five steps: classify demand patterns, compete forecast methods for forward demand, forecast returns as a reverse stream, convert forecasts and variance into inventory control, then merge forward and reverse into one recommendation per part."

5. "An orchestrator runs that pipeline in Simulation for what-if or Planning for live cycles — same engine, different governance."

6. "Results become three report packs plus exports to ERP or DSV IMS. Planners get insights, calculated stocking targets, and actionable order recommendations."

---

## Layer Summary Table

| Layer | Purpose | Example stack |
|-------|---------|---------------|
| Origination | ERP, DSV ops, returns | SAP / Oracle / CSV (customer-dependent) |
| 1 — Ingestion | Extract, validate, include | ADF/Glue + blob + Great Expectations |
| 2 — Data platform | Curate, tenant, lineage | Snowflake/Databricks + dbt |
| 3 — Analytics | PARC pipeline modules | Python + MLflow + containers |
| 4 — Orchestration | Simulation / Planning | Airflow/Prefect + run registry |
| 5 — Experience | Reports, UI, export | FastAPI + Power BI/React + ERP API |
| Governance | Security, deploy, monitor | Terraform, CI/CD, IAM, audit |

---

## Key Phrases (PARC–DSV Language)

- Merged inventory control per part
- Forecast competition at SKU level
- Intermittent, lumpy, erratic demand
- Advanced Returns Forecasting (methods 2, 5, 6)
- Dynamic target service levels
- Simulation before Planning
- Classification, Forecasting, Inventory Control — three report packs

---

## Assumptions

1. Pilot = one DSV repair/refurb customer, limited SKU scope
2. PARC provides method specs and parity validation sign-off
3. VBA prototype and sample outputs available in discovery
4. Hosting follows DSV enterprise cloud/security standards
5. Phase 1 = Simulation parity; Phase 2 = Planning in production

---

*Document prepared for Stage 3 interview presentation — PARC–DSV proposed solution.*
