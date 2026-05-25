from functools import lru_cache
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "data" / "returns_sustainability_dataset.csv"
PER_PAGE = 30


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


def get_table_page(
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
    per_page: int = PER_PAGE,
) -> dict:
    df = load_dataset()
    min_date = df["Order_Date"].min().date().isoformat()
    max_date = df["Order_Date"].max().date().isoformat()

    filtered = filter_by_date(df, start_date, end_date)
    chart_data = get_return_chart_data(filtered)

    total_rows = len(filtered)
    total_pages = max(1, (total_rows + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))

    start_idx = (page - 1) * per_page
    page_df = filtered.iloc[start_idx : start_idx + per_page].copy()
    page_df["Order_Date"] = page_df["Order_Date"].dt.strftime("%Y-%m-%d")

    return {
        "columns": page_df.columns.tolist(),
        "rows": page_df.fillna("").astype(str).values.tolist(),
        "page": page,
        "total_pages": total_pages,
        "total_rows": total_rows,
        "per_page": per_page,
        "min_date": min_date,
        "max_date": max_date,
        "row_start": start_idx + 1 if total_rows else 0,
        "row_end": min(start_idx + per_page, total_rows),
        **chart_data,
    }
