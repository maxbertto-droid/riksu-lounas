from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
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
    if cache.is_stale():
        try:
            await fetcher.fetch_all()
        except Exception:  # noqa: BLE001 - app must still start with fallback UI
            logger.exception("Initial lunch fetch failed")
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title=APP_NAME, lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    data = await fetcher.get_or_fetch()
    updated = data.updated_at.astimezone(ZoneInfo(TIMEZONE)).strftime("%d.%m.%Y klo %H:%M") if data.updated_at else "Ei vielä päivitystä"
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "app_name": APP_NAME,
            "data": data,
            "updated": updated,
            "restaurant_names": fetcher.restaurant_names,
            "today": datetime.now(ZoneInfo(TIMEZONE)).strftime("%d.%m.%Y"),
        },
    )


@app.get("/api/lunches")
async def api_lunches():
    return await fetcher.get_or_fetch()


@app.post("/api/refresh")
async def api_refresh():
    return await fetcher.fetch_all()


@app.get("/api/motivation")
async def api_motivation():
    return daily_motivation()


@app.get("/health")
async def health():
    return {"status": "ok", "app": APP_NAME}
