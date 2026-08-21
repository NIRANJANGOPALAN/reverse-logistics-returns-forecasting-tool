import time
from pathlib import Path

from fastapi import FastAPI, File, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware

from data_loader import (
    get_date_bounds,
    get_summary_kpis,
    get_table_page,
    get_visualization_data,
    parse_column_filters,
)
from forecast_model import get_prophet_forecast
from logging_config import LOG_FILE, get_logger, setup_logging

setup_logging()
logger = get_logger("lit.app")

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Logistics Intelligence Tool",
    description="POC for reverse logistics data exploration and returns forecasting",
    version="0.2.0",
)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s %s %.0fms",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response


app.add_middleware(RequestLoggingMiddleware)


@app.on_event("startup")
def on_startup():
    logger.info("Logistics Intelligence Tool started (POC v0.2.0)")
    logger.info("Logging to console and %s", LOG_FILE)


@app.on_event("shutdown")
def on_shutdown():
    logger.info("Logistics Intelligence Tool stopped")


def base_context(active_page: str) -> dict:
    return {
        "title": "LIT",
        "subtitle": "Reverse logistics POC — DSV interview demo",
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
    return RedirectResponse(url="/overview", status_code=302)


@app.get("/overview", response_class=HTMLResponse)
def overview_page(request: Request):
    context = base_context("overview")
    context.update(get_date_bounds())
    context.update(get_summary_kpis())
    return templates.TemplateResponse(
        request=request,
        name="overview.html",
        context=context,
    )


@app.get("/data", response_class=HTMLResponse)
def data_page(
    request: Request,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = Query(1, ge=1),
):
    column_filters = parse_column_filters(request.query_params)
    if column_filters:
        logger.info(
            "data filters page=%d date=%s..%s columns=%d",
            page,
            start_date or "*",
            end_date or "*",
            len(column_filters),
        )
    context = base_context("data")
    context.update(filter_context(start_date, end_date))
    context.update(get_table_page(start_date, end_date, page, column_filters=column_filters))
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


def text_3d_page_context(**extra) -> dict:
    from text_3d import get_dependency_status

    context = {
        "viz_data": None,
        "file_name": None,
        "error": None,
    }
    context.update(get_dependency_status())
    context.update(extra)
    return context


@app.get("/text-3d", response_class=HTMLResponse)
def text_3d_page(request: Request):
    context = base_context("text_3d")
    context.update(text_3d_page_context())
    return templates.TemplateResponse(
        request=request,
        name="text_3d.html",
        context=context,
    )


@app.post("/text-3d", response_class=HTMLResponse)
async def text_3d_upload(request: Request, file: UploadFile = File(...)):
    upload_logger = get_logger("lit.text3d")
    context = base_context("text_3d")
    context.update(text_3d_page_context(file_name=file.filename))
    upload_started = time.perf_counter()

    if not context["text3d_ready"]:
        upload_logger.warning(
            "upload blocked missing_packages=%s file=%s",
            ",".join(context["missing_packages"]),
            file.filename,
        )
        context["error"] = (
            "Missing packages: "
            + ", ".join(context["missing_packages"])
            + ". Run: pip install -r requirements.txt"
        )
        return templates.TemplateResponse(
            request=request,
            name="text_3d.html",
            context=context,
        )

    try:
        from text_3d import (
            build_visualization_data,
            embed_texts,
            load_texts_from_bytes,
            reduce_to_3d,
        )

        upload_logger.info("upload start file=%s", file.filename)
        contents = await file.read()
        texts = load_texts_from_bytes(contents, file.filename)
        if len(texts) < 2:
            raise ValueError("Upload at least 2 text items for visualization.")

        upload_logger.info("upload parsed lines=%d", len(texts))

        embed_started = time.perf_counter()
        embeddings = embed_texts(texts)
        upload_logger.info("upload embed done duration=%.2fs", time.perf_counter() - embed_started)

        reduce_started = time.perf_counter()
        coords = reduce_to_3d(embeddings)
        upload_logger.info("upload pca done duration=%.2fs", time.perf_counter() - reduce_started)

        context["viz_data"] = build_visualization_data(texts, coords, embeddings, top_n=10)
        upload_logger.info(
            "upload complete file=%s lines=%d total=%.2fs",
            file.filename,
            len(texts),
            time.perf_counter() - upload_started,
        )
    except Exception as exc:
        upload_logger.exception("upload failed file=%s error=%s", file.filename, exc)
        context["error"] = str(exc)

    return templates.TemplateResponse(
        request=request,
        name="text_3d.html",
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
