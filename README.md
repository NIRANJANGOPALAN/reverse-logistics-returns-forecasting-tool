# Logitics Intelligence Tool (RLRF Tool)

A web application for exploring reverse logistics order data, forecasting future returns, and exploring logistics-related text in 3D. Built with FastAPI and Jinja2, it lets you filter orders by date, inspect the dataset, visualize return patterns, generate Prophet-based forecasts, and upload text for semantic exploration.

## What it does

RLRF Tool helps teams understand **product returns** in an e-commerce / reverse logistics context. Using a sustainability-focused returns dataset, you can:

- Browse and filter historical order records
- Visualize return trends and category breakdowns
- Forecast daily returned order counts for upcoming days
- Upload logistics-related text and explore semantic similarity in an interactive 3D graph

The app is designed as a **proof of concept** for operational planning and unstructured logistics text exploration.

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

### 4. 3D Text Viewer

**Route:** `/text-3d`

Upload a `.txt` (one line per record) or `.json` file with logistics-related text — for example return notes, shipment exceptions, or warehouse events.

| Feature | Description |
|---------|-------------|
| Semantic embeddings | Each line embedded with `sentence-transformers` (`all-MiniLM-L6-v2`) |
| 3D graph | PCA reduces embeddings to 3D; interactive Plotly.js chart |
| Click to explore | Click a point to highlight similar lines (cosine similarity on full embeddings) |
| Neighbor panel | Top semantically similar lines with scores |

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

### High-level flow

```
Browser
   │
   ▼
┌──────────────────────────────────────────────────────────────┐
│  uvicorn          → runs the web server                       │
│  FastAPI          → routes (/data, /visualization, /forecasts, /text-3d) │
│  python-multipart → file upload on /text-3d                   │
│  Jinja2           → HTML pages (templates/)                   │
└──────────────────────────────────────────────────────────────┘
   │
   ├─── DATA ─────────────────────┐
   │    pandas                    │  CSV load, filter, paginate
   │                               ▼
   │                         data_loader.py → Data page table
   │
   ├─── VISUALIZATION ────────────┐
   │    pandas                    │  aggregations, date filter
   │                               ▼
   │                         data_loader.py → chart data
   │                               ▼
   │                         Chart.js (CDN) → bar / pie / histogram
   │
   ├─── FORECASTS ──────────────────┐
   │    pandas                      │  daily return counts
   │    prophet                     │  time-series forecast
   │                               ▼
   │                         forecast_model.py → forecast table
   │
   └─── 3D TEXT ────────────────────┐
        sentence-transformers       │  semantic embeddings (384-D)
        numpy                       │  similarity matrix
        scikit-learn (PCA)          │  384-D → 3-D for graph
        scipy                       │  dependency of scikit-learn
        Plotly.js (CDN)             │  interactive 3D + click neighbors
                                    ▼
                              text_3d.py → upload .txt / .json
```

### Flow by feature

**Data (`/data`)**

```
CSV → pandas (read, filter, paginate) → Jinja2 (data.html)
```

**Visualization (`/visualization`)**

```
CSV → pandas (filter, group, weekly bins) → Jinja2 + Chart.js (CDN)
```

**Forecasts (`/forecasts`)**

```
CSV → pandas (daily returned counts) → prophet → Jinja2 (forecasts.html)
```

**3D Text Viewer (`/text-3d`)**

```
Upload .txt / .json
  → python-multipart (file upload)
  → sentence-transformers (one embedding per line)
  → numpy (cosine similarity for neighbors)
  → scikit-learn PCA (3D coordinates for the graph)
  → Jinja2 + Plotly.js (CDN) (3D scatter, click → neighbors)
```

Neighbor scores use the **full 384-D embeddings**. Graph positions use **PCA** (visualization only).

### System diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        Browser (UI)                          │
│         Jinja2 templates + Chart.js + Plotly.js (CDN)        │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTP
┌────────────────────────────▼────────────────────────────────┐
│                     FastAPI (main.py)                        │
│   Routes: /data  /visualization  /forecasts  /text-3d        │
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
       │         ┌─────────────────────┘
       │         │
       ▼         ▼
 data/returns_sustainability_dataset.csv

┌──────────────┐
│  text_3d.py  │  ← user-uploaded logistics text (.txt / .json)
│  embeddings  │
│  PCA + k-NN  │
└──────────────┘
```

### Project structure

```
reverse-logistics-returns-forecasting-tool/
├── main.py                 # FastAPI app, routes, page context
├── data_loader.py          # CSV loading, filtering, table & chart data
├── forecast_model.py       # Prophet forecasting logic
├── text_3d.py              # Semantic embeddings, PCA, neighbor search
├── requirements.txt        # Python dependencies
├── data/
│   └── returns_sustainability_dataset.csv
└── templates/
    ├── base.html           # Layout with sidebar navigation
    ├── data.html           # Data table page
    ├── visualization.html  # Charts page
    ├── forecasts.html      # Forecast form & results
    ├── text_3d.html        # 3D text explorer
    └── partials/
        └── date_filter.html
```

### Packages (`requirements.txt`)

| Package | Role in app |
|---------|-------------|
| **fastapi** | Web framework, routes, request handling |
| **uvicorn** | ASGI server |
| **jinja2** | Renders HTML templates |
| **python-multipart** | Parses file uploads (POST `/text-3d`) |
| **pandas** | Loads/filters CSV, date logic, chart & forecast prep |
| **prophet** | Forecasts daily returned orders |
| **numpy** | Arrays, cosine similarity, embedding math |
| **scikit-learn** | PCA — reduce embeddings to 3D |
| **scipy** | Used by scikit-learn |
| **sentence-transformers** | Semantic embeddings (`all-MiniLM-L6-v2`) |
| **plotly** | Dependency check in code; 3D chart runs via Plotly.js in the browser |

### Transitive dependencies (installed with pip)

| You install | Also pulls in (typical) |
|-------------|-------------------------|
| **fastapi** | starlette, pydantic |
| **uvicorn[standard]** | httptools, websockets, etc. |
| **sentence-transformers** | torch, transformers, huggingface_hub |
| **scikit-learn** | scipy, joblib, threadpoolctl |
| **prophet** | cmdstan / stan backend, holidays, etc. |
| **pandas** | numpy |

### Frontend (CDN, not in `requirements.txt`)

| Library | Page | Purpose |
|---------|------|---------|
| **Chart.js** | Visualization | Bar, pie, histogram |
| **Plotly.js** | 3D Text Viewer | 3D graph + click neighbors |

### Python stdlib (no pip install)

| Module | Used for |
|--------|----------|
| `pathlib` | File paths |
| `functools.lru_cache` | Cache CSV load |
| `json`, `os`, `re` | Text file parsing in `text_3d.py` |

### Tech stack summary

| Layer | Technology |
|-------|------------|
| Backend | FastAPI |
| Templates | Jinja2 |
| Structured data | pandas |
| Forecasting | Prophet |
| Semantic text | sentence-transformers, numpy, scikit-learn |
| Charts (browser) | Chart.js, Plotly.js (CDN) |
| Server | Uvicorn |

### Request flow

1. User opens a page (e.g. `/visualization?start_date=2022-01-01&end_date=2022-12-31`).
2. FastAPI route handler calls `data_loader` or `forecast_model`.
3. Data is read from the CSV (cached in memory after first load).
4. Filters and aggregations are applied in pandas.
5. Results are passed to a Jinja2 template and rendered as HTML.

For forecasts, Prophet fits on daily returned-order counts from the training range, then predicts the next N days. For the 3D Text Viewer, each uploaded line is embedded, reduced with PCA for display, and neighbors are ranked with cosine similarity on the full embedding vectors.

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
| http://127.0.0.1:8000/text-3d | 3D Text Viewer upload and embedding plot |
| http://127.0.0.1:8000/forecasts | Forecasting |
| http://127.0.0.1:8000/docs | API docs (Swagger) |
| http://127.0.0.1:8000/health | Health check |

---

## Dependencies (quick reference)

| Package | Feature |
|---------|---------|
| `fastapi` | Web framework |
| `uvicorn` | ASGI server |
| `jinja2` | HTML templating |
| `python-multipart` | File upload |
| `pandas` | CSV data, filters, charts, forecasts |
| `prophet` | Time series forecasting |
| `numpy` | Numeric arrays, similarity |
| `scikit-learn` | PCA for 3D projection |
| `scipy` | scikit-learn dependency |
| `sentence-transformers` | Semantic text embeddings |
| `plotly` | Listed in requirements; chart uses Plotly.js CDN |
