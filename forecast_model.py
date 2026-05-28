import pandas as pd
from prophet import Prophet

from data_loader import get_filtered_data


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
        return {
            "forecast_error": "Start date must be before or equal to end date.",
            "forecast_rows": [],
        }

    if forecast_days < 1:
        return {
            "forecast_error": "Forecast days must be at least 1.",
            "forecast_rows": [],
        }

    filtered = get_filtered_data(start_date, end_date)
    if filtered.empty:
        return {
            "forecast_error": "No data in the selected date range.",
            "forecast_rows": [],
        }

    daily = _daily_return_counts(filtered)
    if len(daily) < 2:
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
    for row in forecast_only.itertuples():
        rows.append([
            row.ds.strftime("%Y-%m-%d"),
            f"{max(0, row.yhat):.2f}",
            f"{max(0, row.yhat_lower):.2f}",
            f"{max(0, row.yhat_upper):.2f}",
        ])

    return {
        "forecast_error": None,
        "forecast_rows": rows,
        "forecast_columns": ["Date", "Forecast", "Lower bound", "Upper bound"],
        "forecast_days": forecast_days,
    }
