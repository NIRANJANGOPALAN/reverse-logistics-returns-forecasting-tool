import time

import pandas as pd
from prophet import Prophet

from data_loader import get_filtered_data
from logging_config import get_logger

logger = get_logger("lit.forecast")


def _daily_return_counts(filtered: pd.DataFrame) -> pd.DataFrame:
    returned = filtered[filtered["Return_Status"] == "Returned"]
    range_start = filtered["Order_Date"].min().normalize()
    range_end = filtered["Order_Date"].max().normalize()
    full_range = pd.date_range(start=range_start, end=range_end, freq="D")

    if returned.empty:
        daily = pd.DataFrame({"ds": full_range, "y": 0})
        return daily

    daily = (
        returned.assign(order_day=returned["Order_Date"].dt.normalize())
        .groupby("order_day")
        .size()
        .reindex(full_range, fill_value=0)
        .reset_index(name="y")
    )
    daily.columns = ["ds", "y"]
    return daily


def get_prophet_forecast(
    start_date: str,
    end_date: str,
    forecast_days: int,
) -> dict:
    if pd.to_datetime(start_date) > pd.to_datetime(end_date):
        logger.warning("forecast rejected invalid_date_range start=%s end=%s", start_date, end_date)
        return {
            "forecast_error": "Start date must be before or equal to end date.",
            "forecast_rows": [],
        }

    if forecast_days < 1:
        logger.warning("forecast rejected invalid_days=%s", forecast_days)
        return {
            "forecast_error": "Forecast days must be at least 1.",
            "forecast_rows": [],
        }

    logger.info(
        "forecast start range=%s..%s days=%d",
        start_date,
        end_date,
        forecast_days,
    )
    started = time.perf_counter()

    filtered = get_filtered_data(start_date, end_date)
    if filtered.empty:
        logger.warning("forecast rejected no_data range=%s..%s", start_date, end_date)
        return {
            "forecast_error": "No data in the selected date range.",
            "forecast_rows": [],
        }

    daily = _daily_return_counts(filtered)
    if len(daily) < 2:
        logger.warning("forecast rejected insufficient_days=%d", len(daily))
        return {
            "forecast_error": "Need at least 2 days of data in the selected range.",
            "forecast_rows": [],
        }

    model = Prophet(
        daily_seasonality=False,
        weekly_seasonality=True,
        yearly_seasonality=True,
    )
    model.fit(daily)

    future = model.make_future_dataframe(periods=forecast_days, freq="D")
    prediction = model.predict(future)
    last_train_day = daily["ds"].max()
    forecast_only = prediction[prediction["ds"] > last_train_day].head(forecast_days)

    rows = []
    forecast_labels = []
    forecast_values = []
    forecast_lower = []
    forecast_upper = []
    for row in forecast_only.itertuples():
        date_str = row.ds.strftime("%Y-%m-%d")
        yhat = max(0, row.yhat)
        lo = max(0, row.yhat_lower)
        hi = max(0, row.yhat_upper)
        rows.append([date_str, f"{yhat:.2f}", f"{lo:.2f}", f"{hi:.2f}"])
        forecast_labels.append(date_str)
        forecast_values.append(round(yhat, 2))
        forecast_lower.append(round(lo, 2))
        forecast_upper.append(round(hi, 2))

    history_tail = daily.tail(min(90, len(daily)))

    logger.info(
        "forecast complete train_days=%d horizon=%d rows=%d duration=%.2fs",
        len(daily),
        forecast_days,
        len(rows),
        time.perf_counter() - started,
    )

    return {
        "forecast_error": None,
        "forecast_rows": rows,
        "forecast_columns": ["Date", "Forecast", "Lower bound", "Upper bound"],
        "forecast_days": forecast_days,
        "history_labels": [d.strftime("%Y-%m-%d") for d in history_tail["ds"]],
        "history_values": [int(v) for v in history_tail["y"]],
        "forecast_labels": forecast_labels,
        "forecast_values": forecast_values,
        "forecast_lower": forecast_lower,
        "forecast_upper": forecast_upper,
    }
