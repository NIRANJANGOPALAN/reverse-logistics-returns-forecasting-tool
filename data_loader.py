from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "data" / "returns_sustainability_dataset.csv"
PER_PAGE = 30

EXACT_MATCH_COLUMNS = {
    "Product_Category",
    "Shipping_Method",
    "Payment_Method",
    "User_Gender",
    "Return_Status",
    "Return_Reason",
    "CO2_Emissions",
    "Packaging_Waste",
    "CO2_Saved",
    "Waste_Avoided",
}

SELECT_FILTER_COLUMNS = EXACT_MATCH_COLUMNS


@lru_cache(maxsize=1)
def load_dataset() -> pd.DataFrame:
    df = pd.read_csv(DATASET_PATH)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    return df


def filter_by_date(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    filtered = df
    if start_date:
        filtered = filtered[filtered["Order_Date"] >= pd.to_datetime(start_date)]
    if end_date:
        filtered = filtered[filtered["Order_Date"] <= pd.to_datetime(end_date)]
    return filtered


def get_date_bounds() -> dict:
    df = load_dataset()
    return {
        "min_date": df["Order_Date"].min().date().isoformat(),
        "max_date": df["Order_Date"].max().date().isoformat(),
    }


def get_filtered_data(
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    return filter_by_date(load_dataset(), start_date, end_date)


def get_return_chart_data(filtered: pd.DataFrame) -> dict:
    status_order = ["Returned", "Not Returned"]
    counts = filtered["Return_Status"].value_counts()
    labels = [status for status in status_order if status in counts.index]
    values = [int(counts[status]) for status in labels]

    return {
        "chart_labels": labels,
        "chart_values": values,
        "returned_count": int(counts.get("Returned", 0)),
    }


def get_dataset_columns() -> list[str]:
    return load_dataset().columns.tolist()


def parse_column_filters(query_params, columns: list[str] | None = None) -> dict[str, str]:
    columns = columns or get_dataset_columns()
    filters: dict[str, str] = {}
    for col in columns:
        value = query_params.get(col)
        if value is not None and str(value).strip():
            filters[col] = str(value).strip()
    return filters


def build_data_query_params(
    start_date: str | None = None,
    end_date: str | None = None,
    column_filters: dict[str, str] | None = None,
    page: int | None = None,
) -> str:
    params: dict[str, str | int] = {}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    if column_filters:
        for key, value in column_filters.items():
            if value:
                params[key] = value
    if page is not None and page > 1:
        params["page"] = page
    return urlencode(params)


def apply_column_filters(
    df: pd.DataFrame,
    column_filters: dict[str, str] | None = None,
) -> pd.DataFrame:
    if not column_filters:
        return df

    filtered = df
    for col, value in column_filters.items():
        if col not in filtered.columns or not value:
            continue
        series = filtered[col].astype(str)
        if col in EXACT_MATCH_COLUMNS:
            mask = series.str.lower() == value.lower()
        else:
            mask = series.str.contains(value, case=False, na=False, regex=False)
        filtered = filtered[mask]
    return filtered


def get_select_filter_options(df: pd.DataFrame) -> dict[str, list[str]]:
    options: dict[str, list[str]] = {}
    for col in SELECT_FILTER_COLUMNS:
        if col not in df.columns:
            continue
        values = sorted(df[col].dropna().astype(str).unique().tolist(), key=str.lower)
        options[col] = values
    return options


def get_table_page(
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
    per_page: int = PER_PAGE,
    column_filters: dict[str, str] | None = None,
) -> dict:
    bounds = get_date_bounds()
    column_filters = column_filters or {}
    all_columns = get_dataset_columns()
    date_filtered = get_filtered_data(start_date, end_date)
    column_select_options = get_select_filter_options(date_filtered)
    filtered = apply_column_filters(date_filtered, column_filters)

    total_rows = len(filtered)
    total_pages = max(1, (total_rows + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))

    start_idx = (page - 1) * per_page
    page_df = filtered.iloc[start_idx : start_idx + per_page].copy()
    page_df["Order_Date"] = page_df["Order_Date"].dt.strftime("%Y-%m-%d")

    return {
        **bounds,
        "columns": page_df.columns.tolist(),
        "all_columns": all_columns,
        "select_filter_columns": sorted(SELECT_FILTER_COLUMNS),
        "column_select_options": column_select_options,
        "column_filter_values": {col: column_filters.get(col, "") for col in all_columns},
        "active_column_filters": column_filters,
        "filter_query": build_data_query_params(start_date, end_date, column_filters),
        "rows": page_df.fillna("").astype(str).values.tolist(),
        "page": page,
        "total_pages": total_pages,
        "total_rows": total_rows,
        "per_page": per_page,
        "row_start": start_idx + 1 if total_rows else 0,
        "row_end": min(start_idx + per_page, total_rows),
    }


def get_returned_category_charts(filtered: pd.DataFrame) -> dict:
    returned = filtered[filtered["Return_Status"] == "Returned"]

    if returned.empty:
        return {
            "category_pie_labels": [],
            "category_pie_values": [],
            "category_price_labels": [],
            "category_price_values": [],
        }

    category_counts = returned["Product_Category"].value_counts().sort_index()
    category_avg_price = (
        returned.groupby("Product_Category", sort=True)["Product_Price"].mean().round(2)
    )

    return {
        "category_pie_labels": category_counts.index.tolist(),
        "category_pie_values": [int(value) for value in category_counts.values],
        "category_price_labels": category_avg_price.index.tolist(),
        "category_price_values": [float(value) for value in category_avg_price.values],
    }


def get_weekly_returns_histogram(filtered: pd.DataFrame) -> dict:
    if filtered.empty:
        return {"weekly_labels": [], "weekly_values": []}

    returned = filtered[filtered["Return_Status"] == "Returned"]
    range_start = filtered["Order_Date"].min().normalize()
    range_end = filtered["Order_Date"].max().normalize()
    week_starts = pd.date_range(start=range_start, end=range_end, freq="W-MON")

    if week_starts.empty:
        week_starts = pd.DatetimeIndex([range_start])

    if returned.empty:
        return {
            "weekly_labels": [date.strftime("%Y-%m-%d") for date in week_starts],
            "weekly_values": [0] * len(week_starts),
        }

    weekly_counts = (
        returned.set_index("Order_Date")
        .resample("W-MON", label="left", closed="left")
        .size()
        .reindex(week_starts, fill_value=0)
    )

    return {
        "weekly_labels": [date.strftime("%Y-%m-%d") for date in weekly_counts.index],
        "weekly_values": [int(value) for value in weekly_counts.values],
    }


def get_summary_kpis(
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    filtered = get_filtered_data(start_date, end_date)
    total = len(filtered)
    returned = filtered[filtered["Return_Status"] == "Returned"]
    returned_count = len(returned)
    return_rate = round((returned_count / total * 100), 1) if total else 0.0

    avg_days = None
    if not returned.empty:
        days = returned.loc[returned["Days_to_Return"] > 0, "Days_to_Return"]
        if not days.empty:
            avg_days = round(float(days.mean()), 1)

    return {
        "kpi_total_orders": total,
        "kpi_returned_orders": returned_count,
        "kpi_return_rate": return_rate,
        "kpi_avg_days_to_return": avg_days,
    }


def get_return_reason_chart(filtered: pd.DataFrame) -> dict:
    returned = filtered[filtered["Return_Status"] == "Returned"]
    if returned.empty:
        return {"return_reason_labels": [], "return_reason_values": []}

    reasons = returned["Return_Reason"].value_counts().head(8)
    return {
        "return_reason_labels": reasons.index.tolist(),
        "return_reason_values": [int(v) for v in reasons.values],
    }


def get_visualization_data(
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    bounds = get_date_bounds()
    filtered = get_filtered_data(start_date, end_date)
    return {
        **bounds,
        **get_return_chart_data(filtered),
        **get_returned_category_charts(filtered),
        **get_weekly_returns_histogram(filtered),
        **get_return_reason_chart(filtered),
    }
