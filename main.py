from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from data_loader import get_date_bounds, get_table_page, get_visualization_data
from forecast_model import get_prophet_forecast

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Reverse Logistics Returns Forecasting Tool",
    description="API for returns forecasting",
    version="0.1.0",
)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def base_context(active_page: str) -> dict:
    return {
        "title": "RLRF Tool",
        "subtitle": "Reverse Logistics Returns Forecasting Tool",
        "active_page": active_page,
    }


def filter_context(
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    return {
        "start_date": start_date or "",
        "end_date": end_date or "",
    }


@app.get("/")
def read_root():
    return RedirectResponse(url="/data", status_code=302)


@app.get("/data", response_class=HTMLResponse)
def data_page(
    request: Request,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = Query(1, ge=1),
):
    context = base_context("data")
    context.update(filter_context(start_date, end_date))
    context.update(get_table_page(start_date, end_date, page))
    return templates.TemplateResponse(request=request, name="data.html", context=context)


@app.get("/visualization", response_class=HTMLResponse)
def visualization_page(
    request: Request,
    start_date: str | None = None,
    end_date: str | None = None,
):
    context = base_context("visualization")
    context.update(filter_context(start_date, end_date))
    context.update(get_visualization_data(start_date, end_date))
    return templates.TemplateResponse(
        request=request,
        name="visualization.html",
        context=context,
    )


@app.get("/forecasts", response_class=HTMLResponse)
def forecasts_page(
    request: Request,
    start_date: str | None = None,
    end_date: str | None = None,
    forecast_days: int | None = Query(None, ge=1, le=365),
):
    context = base_context("forecasts")
    context.update(get_date_bounds())
    context.update(filter_context(start_date, end_date))
    context.update(
        {
            "forecast_days": forecast_days if forecast_days is not None else "",
            "forecast_rows": [],
            "forecast_columns": [],
            "forecast_error": None,
            "forecast_submitted": False,
        }
    )

    if start_date and end_date and forecast_days is not None:
        context["forecast_submitted"] = True
        context.update(get_prophet_forecast(start_date, end_date, forecast_days))

    return templates.TemplateResponse(request=request, name="forecasts.html", context=context)


@app.get("/health")
def health_check():
    return {"status": "ok"}
