from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from data_loader import get_table_page

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Reverse Logistics Returns Forecasting Tool",
    description="API for returns forecasting",
    version="0.1.0",
)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def page_context(
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
) -> dict:
    context = {
        "title": "RLRF Tool",
        "subtitle": "Reverse Logistics Returns Forecasting Tool",
        "start_date": start_date or "",
        "end_date": end_date or "",
    }
    context.update(get_table_page(start_date, end_date, page))
    return context


@app.get("/", response_class=HTMLResponse)
def read_root(
    request: Request,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = Query(1, ge=1),
):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context=page_context(start_date, end_date, page),
    )


@app.get("/health")
def health_check():
    return {"status": "ok"}
