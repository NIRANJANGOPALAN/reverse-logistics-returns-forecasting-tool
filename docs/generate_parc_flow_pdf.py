"""Generate PARC-DSV end-to-end flow PDF from markdown source."""

from pathlib import Path

from fpdf import FPDF

DOCS = Path(__file__).resolve().parent
MD_FILE = DOCS / "PARC-DSV-End-to-End-Flow.md"
PDF_FILE = DOCS / "PARC-DSV-End-to-End-Flow.pdf"


class FlowPDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, "PARC-DSV End-to-End Flow | Stage 3 Presentation Reference", align="C")
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def section_title(self, text: str, level: int = 1):
        self.ln(4)
        if level == 1:
            self.set_font("Helvetica", "B", 16)
            self.set_text_color(0, 51, 102)
        elif level == 2:
            self.set_font("Helvetica", "B", 13)
            self.set_text_color(0, 76, 120)
        else:
            self.set_font("Helvetica", "B", 11)
            self.set_text_color(40, 40, 40)
        self.multi_cell(0, 7, text)
        self.ln(2)

    def body(self, text: str):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5, text)
        self.ln(1)

    def bullet(self, text: str):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5, f"  -  {text}")
        self.ln(0.5)

    def quote(self, text: str):
        self.set_font("Helvetica", "I", 10)
        self.set_text_color(60, 60, 60)
        self.set_fill_color(245, 247, 250)
        self.multi_cell(0, 5, text, fill=True)
        self.ln(2)

    def code_block(self, text: str):
        self.set_font("Courier", "", 8)
        self.set_text_color(20, 20, 20)
        self.set_fill_color(248, 248, 248)
        for line in text.split("\n"):
            self.cell(0, 4, line, ln=True, fill=True)
        self.ln(2)


def build_pdf():
    pdf = FlowPDF()
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Title page
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(0, 51, 102)
    pdf.ln(25)
    pdf.cell(0, 10, "PARC-DSV Cloud Platform", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(200, 80, 0)
    pdf.cell(0, 9, "End-to-End Flow: Start to End", ln=True, align="C")
    pdf.ln(8)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(60, 60, 60)
    subtitle = (
        "High-Level Design Reference - Stage 3 Interview Presentation\n\n"
        "Migration of the PARC Inventory Optimisation Tool (VBA prototype) to a "
        "secure, scalable cloud solution for repair, refurbishment, and "
        "remanufacturing spare-parts planning."
    )
    pdf.multi_cell(0, 6, subtitle, align="C")
    pdf.ln(15)
    pdf.set_font("Helvetica", "I", 10)
    pdf.cell(0, 5, "Cardiff PARC Institute + DSV Logistics", ln=True, align="C")

    pdf.add_page()
    pdf.section_title("Opening", 2)
    pdf.quote(
        '"I\'ll walk through the platform in five layers - from data origination at '
        "customer and DSV systems, through ingestion and analytics, to the three "
        "report packs and order-up-to calculations planners use in Simulation or "
        'Planning mode."'
    )
    pdf.body("Design START: Data originates outside the platform.")
    pdf.body("Design END: Planners receive three report packs + order-up-to recommendations.")

    pdf.section_title("START - Data Origination (Outside the Platform)", 2)
    pdf.body("Data is created in operational systems, not inside the analytics platform.")
    rows = [
        ("Customer ERP / WMS", "Sales, issues, service events", "Forward demand"),
        ("DSV repair / refurb ops", "Jobs, parts consumed, stock", "Planning context"),
        ("Reverse logistics", "Returns, RMA, cores", "Returns forecast"),
        ("Master data", "SKU, part, location, lead time", "All stages"),
        ("Business rules", "Service levels, inclusion rules", "Inventory control"),
        ("Serial linkage", "Unit-level traceability", "Best returns method"),
    ]
    for src, data, used in rows:
        pdf.bullet(f"{src}: {data} -> {used}")
    pdf.ln(2)
    pdf.body(
        "Inclusion criteria: Not every SKU enters every run. Planners apply rules - "
        "minimum history, active in repair programme, in-scope location."
    )

    pdf.section_title("Layer 1 - Integration & Ingestion", 2)
    pdf.code_block(
        "Customer ERP / DSV systems / file drops\n"
        "              |\n"
        "        Extract & schedule\n"
        "              |\n"
        "        Validate (schema, completeness)\n"
        "              |\n"
        "        Apply inclusion criteria\n"
        "              |\n"
        "        Land in tenant-scoped raw zone"
    )
    pdf.body("Output: Raw but validated files/events per customer / site / run.")
    pdf.body("Stack: ADF/Glue + blob storage + Great Expectations + Key Vault")

    pdf.section_title("Layer 2 - Data Platform (Curate & Model)", 2)
    pdf.code_block(
        "Raw -> Harmonise to PARC schema -> Build demand & returns time series\n"
        "-> Quality checks + lineage (snapshot ID) -> Curated run dataset"
    )
    pdf.section_title("Logical storage zones", 3)
    for zone, holds, purpose in [
        ("Raw", "ERP extracts, files", "Immutable landing, audit"),
        ("Staging", "Cleaned, validated", "Quality gates"),
        ("Curated", "Demand TS, returns TS, master", "Input to PARC analytics"),
        ("Run outputs", "Forecasts, inventory recs", "Per Simulation/Planning run"),
    ]:
        pdf.bullet(f"{zone}: {holds} - {purpose}")
    pdf.section_title("Core entities", 3)
    for e in [
        "Customer / tenant",
        "Operation / site / location",
        "Product / SKU / part",
        "Demand history & returns history",
        "Master: lead time, service level, supersession",
        "Run metadata: run_id, mode, snapshot, config version",
    ]:
        pdf.bullet(e)
    pdf.body("Stack: Snowflake/Databricks + dbt + lineage catalog")

    pdf.add_page()
    pdf.section_title("Layer 3 - Analytics Engine (PARC Logic)", 2)
    pdf.body("The core of the solution - five modules from the PARC tool:")
    pdf.code_block(
        "3a. CLASSIFICATION\n"
        "    Segment SKUs: fast/slow/intermittent/lumpy; ABC; exceptions\n"
        "              |\n"
        "3b. DEMAND FORECASTING (forward chain)\n"
        "    Method pool -> competition -> cross-validation\n"
        "    (ES, MA, Croston, SBA, TSB per pattern)\n"
        "              |\n"
        "3c. RETURNS FORECASTING (reverse chain)\n"
        "    Returns vs past sales / probability / serial track\n"
        "              |\n"
        "3d. INVENTORY CONTROL\n"
        "    Forecast + variance + service level -> order-up-to\n"
        "              |\n"
        "3e. MERGED INVENTORY CONTROL (per part)\n"
        "    Forward need + return supply -> one recommendation"
    )
    pdf.section_title("Returns modelling levels (PARC leaflet)", 3)
    for i, m in enumerate(
        [
            "Treat returns the same way as demand",
            "Assume each sale may generate a return (probability)",
            "Relate returns to past sales (lagged correlation)",
            "Track serialised returns to original sale (best)",
        ],
        1,
    ):
        pdf.bullet(f"Level {i}: {m}")
    pdf.body("Stack: Python + PARC libraries + MLflow + containers + pytest parity vs VBA")
    pdf.body("PARC owns the science; engineering owns repeatable delivery.")

    pdf.section_title("Layer 4 - Orchestration (Simulation vs Planning)", 2)
    pdf.body("Same analytics engine, two run modes:")
    for line in [
        "Simulation: what-if on history; no ERP posting; PARC/analyst use",
        "Planning: scheduled operational job; live replenishment; ERP export",
        "Migration: Simulation until cloud matches VBA, then Planning pilot",
    ]:
        pdf.bullet(line)
    pdf.body("Stack: Airflow/Prefect + run registry + Git-backed config")

    pdf.section_title("Layer 5 - Experience & Delivery (END)", 2)
    pdf.code_block(
        "Run results -> Report generation\n"
        "  Classification Report | Forecasting Report | Inventory Report\n"
        "              |\n"
        "  Planner UI + API/CSV/ERP-IMS export + audit log"
    )
    pdf.section_title("What end users receive", 3)
    pdf.bullet("Insights: demand patterns, forecast accuracy, exceptions")
    pdf.bullet("Calculations: forecasts, order-up-to, replenishment quantities")
    pdf.bullet("Actions: stocking decisions for repair / refurb / spare parts")
    pdf.body("Stack: FastAPI + Power BI/React + SSO + ERP/DSV IMS connectors")

    pdf.add_page()
    pdf.section_title("Cross-Cutting - Governance", 2)
    for item in [
        "Terraform (IaC), GitHub Actions (CI/CD)",
        "Datadog / Azure Monitor",
        "Encryption, RBAC, audit logs, tenant isolation",
        "Cloud-agnostic logical design on DSV-approved infrastructure",
    ]:
        pdf.bullet(item)

    pdf.section_title("Full Flow Summary", 2)
    for i, step in enumerate(
        [
            "START - Data born in customer ERP, DSV repair ops, reverse logistics",
            "Layer 1 - Ingest, validate, inclusion rules",
            "Layer 2 - Harmonise, curate, quality, lineage",
            "Layer 3 - Classify -> demand FC -> returns FC -> inventory -> merge",
            "Layer 4 - Simulation or Planning orchestration + audit",
            "END - Three report packs -> UI + ERP/IMS",
        ],
        1,
    ):
        pdf.bullet(f"{i}. {step}")

    pdf.section_title("3-Minute Spoken Script", 2)
    script = [
        "Data originates in customer ERP, DSV repair operations, and reverse logistics.",
        "We ingest, validate, and apply inclusion criteria for in-scope SKUs.",
        "We harmonise to a PARC data model with versioned snapshots per run.",
        "Analytics runs five steps: classify, demand forecast competition, returns forecast, "
        "inventory control, merged control per part.",
        "Orchestrator runs Simulation or Planning - same engine, different governance.",
        "Results become three report packs plus ERP/IMS export for planners.",
    ]
    for i, s in enumerate(script, 1):
        pdf.body(f"{i}. {s}")

    pdf.section_title("Layer Summary Table", 2)
    table = [
        ("Origination", "ERP, DSV ops, returns", "SAP/Oracle/CSV"),
        ("L1 Ingestion", "Extract, validate", "ADF/Glue + blob"),
        ("L2 Data platform", "Curate, tenant", "Snowflake/Databricks + dbt"),
        ("L3 Analytics", "PARC modules", "Python + MLflow"),
        ("L4 Orchestration", "Sim / Planning", "Airflow/Prefect"),
        ("L5 Experience", "Reports, UI", "FastAPI + Power BI"),
    ]
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(45, 6, "Layer", border=1)
    pdf.cell(55, 6, "Purpose", border=1)
    pdf.cell(80, 6, "Example stack", border=1, ln=True)
    pdf.set_font("Helvetica", "", 9)
    for layer, purpose, stack in table:
        pdf.cell(45, 6, layer, border=1)
        pdf.cell(55, 6, purpose[:28], border=1)
        pdf.cell(80, 6, stack[:40], border=1, ln=True)

    pdf.ln(4)
    pdf.section_title("Key PARC-DSV Phrases", 2)
    for phrase in [
        "Merged inventory control per part",
        "Forecast competition at SKU level",
        "Intermittent, lumpy, erratic demand",
        "Advanced Returns Forecasting (methods 2, 5, 6)",
        "Dynamic target service levels",
        "Simulation before Planning",
        "Classification, Forecasting, Inventory Control",
    ]:
        pdf.bullet(phrase)

    pdf.section_title("Assumptions", 2)
    for a in [
        "Pilot: one DSV repair/refurb customer, limited SKU scope",
        "PARC provides method specs and parity sign-off",
        "VBA prototype available for discovery",
        "Hosting follows DSV enterprise standards",
        "Phase 1: Simulation parity; Phase 2: Planning production",
    ]:
        pdf.bullet(a)

    pdf.output(str(PDF_FILE))
    print(f"Created: {PDF_FILE}")


if __name__ == "__main__":
    build_pdf()
