from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import APP_NAME, TIMEZONE
from app.services.cache import LunchCache
from app.services.lunch_fetcher import LunchFetcher
from app.services.motivation import daily_motivation
from app.services.scheduler import create_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

cache = LunchCache()
fetcher = LunchFetcher(cache=cache)
scheduler = create_scheduler(fetcher)
templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(app: FastAPI):
    today = datetime.now(ZoneInfo(TIMEZONE)).date()
    if cache.is_stale(today):
        try:
            await fetcher.fetch_all(today)
        except Exception:  # noqa: BLE001 - app must still start with fallback UI
            logger.exception("Initial lunch fetch failed")
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title=APP_NAME, lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


def _current_workweek_bounds() -> tuple[date, date]:
    today = datetime.now(ZoneInfo(TIMEZONE)).date()
    monday = today - timedelta(days=today.weekday())
    friday = monday + timedelta(days=4)
    return monday, friday


def _clamp_to_current_workweek(value: date) -> date:
    monday, friday = _current_workweek_bounds()
    if value < monday:
        return monday
    if value > friday:
        return friday
    if value.weekday() >= 5:
        return friday
    return value


def _parse_date(value: str | None) -> date:
    if not value:
        return _clamp_to_current_workweek(datetime.now(ZoneInfo(TIMEZONE)).date())
    try:
        return _clamp_to_current_workweek(date.fromisoformat(value))
    except ValueError:
        return _clamp_to_current_workweek(datetime.now(ZoneInfo(TIMEZONE)).date())


def _format_fi_date(value: date) -> str:
    today = datetime.now(ZoneInfo(TIMEZONE)).date()
    weekdays = [
        "Maanantaina",
        "Tiistaina",
        "Keskiviikkona",
        "Torstaina",
        "Perjantaina",
        "Lauantaina",
        "Sunnuntaina",
    ]
    if value == today:
        prefix = "Tänään"
    elif (value - today).days == 1:
        prefix = "Huomenna"
    elif (value - today).days == -1:
        prefix = "Eilen"
    else:
        prefix = weekdays[value.weekday()]
    return f"{prefix} {value.strftime('%d.%m.%Y')}"


def _format_updated(value: datetime | None) -> str:
    return value.astimezone(ZoneInfo(TIMEZONE)).strftime("%d.%m.%Y klo %H:%M") if value else "Ei vielä päivitystä"


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, date_value: str | None = Query(default=None, alias="date")):  # date ignored on first page load
    selected_date = _parse_date(None)
    data = await fetcher.get_or_fetch(selected_date)
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "app_name": APP_NAME,
            "data": data,
            "updated": _format_updated(data.updated_at),
            "restaurant_names": fetcher.restaurant_names,
            "today": _format_fi_date(selected_date),
            "selected_date_iso": selected_date.isoformat(),
            "week_start_iso": _current_workweek_bounds()[0].isoformat(),
            "week_end_iso": _current_workweek_bounds()[1].isoformat(),
        },
    )


@app.get("/api/lunches")
async def api_lunches(date_value: str | None = Query(default=None, alias="date")):
    selected_date = _parse_date(date_value)
    return await fetcher.get_or_fetch(selected_date)


@app.post("/api/refresh")
async def api_refresh(date_value: str | None = Query(default=None, alias="date")):
    selected_date = _parse_date(date_value)
    return await fetcher.fetch_all(selected_date)


@app.get("/api/motivation")
async def api_motivation():
    return daily_motivation()


@app.get("/health")
async def health():
    return {"status": "ok", "app": APP_NAME}
