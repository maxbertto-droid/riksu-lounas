from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import DAILY_REFRESH_HOUR, DAILY_REFRESH_MINUTE, TIMEZONE
from app.services.lunch_fetcher import LunchFetcher

logger = logging.getLogger(__name__)


def create_scheduler(fetcher: LunchFetcher) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=ZoneInfo(TIMEZONE))

    async def refresh_job() -> None:
        logger.info("Running scheduled lunch refresh")
        await fetcher.fetch_all(datetime.now(ZoneInfo(TIMEZONE)).date())

    scheduler.add_job(
        refresh_job,
        CronTrigger(hour=DAILY_REFRESH_HOUR, minute=DAILY_REFRESH_MINUTE, timezone=ZoneInfo(TIMEZONE)),
        id="daily_lunch_refresh",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    return scheduler
