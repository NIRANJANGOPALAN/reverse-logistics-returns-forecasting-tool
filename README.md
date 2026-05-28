# Reverse Logistics Returns Forecasting Tool (RLRF Tool)

A web application for exploring reverse logistics order data and forecasting future returns. Built with FastAPI and Jinja2, it lets you filter orders by date, inspect the dataset, visualize return patterns, and generate Prophet-based forecasts.

## What it does

RLRF Tool helps teams understand **product returns** in an e-commerce / reverse logistics context. Using a sustainability-focused returns dataset, you can:

- Browse and filter historical order records
- Visualize return trends and category breakdowns
- Forecast daily returned order counts for upcoming days

The app is designed for operational planning — for example, estimating return volume to staff processing centers or review sustainability metrics tied to returns.

---

## Usage

### 1. Data

**Route:** `/data`

View the full dataset in a paginated table (30 rows per page).

| Feature | Description |
|---------|-------------|
| Date filter | Filter rows by `Order_Date` (From / To) |
| Pagination | Navigate through large result sets |
| Columns | All 23 fields from the dataset (Order ID, product, user, return status, costs, CO₂, etc.) |

Use this page to inspect raw records and validate filtered subsets before analysis or forecasting.

### 2. Visualization

**Route:** `/visualization`

Charts update based on the selected date range.

| Chart | Description |
|-------|-------------|
| Returns overview | Bar chart — Returned vs Not Returned order counts |
| Category pie chart | Share of returned orders by `Product_Category` |
| Avg price bar chart | Average `Product_Price` for returned items by category |
| Weekly returns histogram | Returned orders grouped by week (week starting Monday) |

Apply the date filter and click **Apply** to refresh all charts for that period.

### 3. Forecasts

**Route:** `/forecasts`

Generate daily return forecasts using **Prophet**.

| Input | Description |
|-------|-------------|
| From / To | Training date range — historical period used to fit the model |
| Forecast days | How many days ahead to predict (1–365) |

Click **Generate forecast** to run the model. Results appear in a table with:

- **Date** — forecast day
- **Forecast** — predicted returned order count
- **Lower bound / Upper bound** — Prophet confidence interval

The model trains on **daily counts of returned orders** (`Return_Status == "Returned"`) within your selected range.

---

## Dataset

**File:** `data/returns_sustainability_dataset.csv`

Sample columns:

| Column | Description |
|--------|-------------|
| `Order_ID`, `Product_ID`, `User_ID` | Identifiers |
| `Order_Date` | Order date (used for filtering and time series) |
| `Product_Category`, `Product_Price`, `Order_Quantity` | Product details |
| `Return_Status`, `Return_Reason`, `Days_to_Return` | Return information |
| `Order_Value`, `Return_Cost`, `Profit_Loss` | Financial metrics |
| `CO2_Emissions`, `Packaging_Waste`, `CO2_Saved`, `Waste_Avoided` | Sustainability metrics |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Browser (UI)                          │
│              Jinja2 templates + Chart.js charts              │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTP
┌────────────────────────────▼────────────────────────────────┐
│                     FastAPI (main.py)                        │
│   Routes: /data  /visualization  /forecasts  /health         │
└──────┬──────────────────────────────┬─────────────────────────┘
       │                              │
       ▼                              ▼
┌──────────────┐              ┌──────────────────┐
│ data_loader  │              │  forecast_model  │
│   .py        │              │      .py         │
│              │              │                  │
│ Load CSV     │              │ Prophet model    │
│ Filter dates │              │ Daily return     │
│ Paginate     │              │ forecasts        │
│ Aggregations │              │                  │
└──────┬───────┘              └────────┬─────────┘
       │                               │
       └───────────────┬───────────────┘
                       ▼
         data/returns_sustainability_dataset.csv
```

### Project structure

```
reverse-logistics-returns-forecasting-tool/
├── main.py                 # FastAPI app, routes, page context
├── data_loader.py          # CSV loading, filtering, table & chart data
├── forecast_model.py       # Prophet forecasting logic
├── requirements.txt        # Python dependencies
├── data/
│   └── returns_sustainability_dataset.csv
└── templates/
    ├── base.html           # Layout with sidebar navigation
    ├── data.html           # Data table page
    ├── visualization.html  # Charts page
    ├── forecasts.html      # Forecast form & results
    └── partials/
        └── date_filter.html
```

### Tech stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI |
| Templates | Jinja2 |
| Data processing | pandas |
| Forecasting | Prophet |
| Charts | Chart.js (CDN) |
| Server | Uvicorn |

### Request flow

1. User opens a page (e.g. `/visualization?start_date=2022-01-01&end_date=2022-12-31`).
2. FastAPI route handler calls `data_loader` or `forecast_model`.
3. Data is read from the CSV (cached in memory after first load).
4. Filters and aggregations are applied in pandas.
5. Results are passed to a Jinja2 template and rendered as HTML.

For forecasts, Prophet fits on daily returned-order counts from the training range, then predicts the next N days.

---

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

> **Note:** Prophet may take a few minutes to install on Windows.

## Run

```powershell
.venv\Scripts\activate
uvicorn main:app --reload
```

Open http://127.0.0.1:8000 in your browser.

| URL | Description |
|-----|-------------|
| http://127.0.0.1:8000/ | Redirects to `/data` |
| http://127.0.0.1:8000/data | Dataset table |
| http://127.0.0.1:8000/visualization | Charts |
| http://127.0.0.1:8000/forecasts | Forecasting |
| http://127.0.0.1:8000/docs | API docs (Swagger) |
| http://127.0.0.1:8000/health | Health check |

---

## Dependencies

- `fastapi` — web framework
- `uvicorn` — ASGI server
- `jinja2` — HTML templating
- `pandas` — data loading and aggregation
- `prophet` — time series forecasting
