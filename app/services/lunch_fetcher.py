from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx

from app.config import APP_NAME, REQUEST_TIMEOUT_SECONDS, TIMEZONE, USER_AGENT
from app.models import LunchResponse, LunchResult
from app.restaurants import get_all_parsers
from app.restaurants.base import BaseRestaurantParser
from app.services.cache import LunchCache

logger = logging.getLogger(__name__)


class LunchFetcher:
    def __init__(self, cache: LunchCache | None = None):
        self.cache = cache or LunchCache()
        self.parsers: list[BaseRestaurantParser] = get_all_parsers()

    @property
    def restaurant_names(self) -> list[str]:
        return [parser.config.name for parser in self.parsers]

    async def fetch_all(self, target_date: date | None = None) -> LunchResponse:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        logger.info("Fetching lunch data for %s restaurants / %s", len(self.parsers), target_date.isoformat())
        timeout = httpx.Timeout(REQUEST_TIMEOUT_SECONDS)
        limits = httpx.Limits(max_connections=8, max_keepalive_connections=4)
        async with httpx.AsyncClient(timeout=timeout, limits=limits, headers={"User-Agent": USER_AGENT}) as client:
            tasks = [self._safe_fetch(parser, client, target_date) for parser in self.parsers]
            results = await asyncio.gather(*tasks)

        results = [self._apply_restaurant_metadata(result) for result in results]
        now = datetime.now(ZoneInfo(TIMEZONE))
        response = LunchResponse(
            app_name=APP_NAME,
            date=target_date.isoformat(),
            updated_at=now,
            lunches=results,
        )
        self.cache.save(response)
        return response

    async def get_or_fetch(self, target_date: date | None = None) -> LunchResponse:
        cached = self.cache.load(target_date)
        if cached is not None:
            cached.lunches = [self._apply_restaurant_metadata(result) for result in cached.lunches]
            return cached
        return await self.fetch_all(target_date)

    def _apply_restaurant_metadata(self, result: LunchResult) -> LunchResult:
        parser = next((item for item in self.parsers if item.config.name == result.name), None)
        if parser is None:
            return result
        result.google_rating = parser.config.google_rating
        result.google_review_count = parser.config.google_review_count
        return result

    async def _safe_fetch(self, parser: BaseRestaurantParser, client: httpx.AsyncClient, target_date: date) -> LunchResult:
        try:
            return await parser.fetch(client, target_date=target_date)
        except Exception as exc:  # noqa: BLE001 - one restaurant must never break all results
            logger.exception("Unexpected parser failure for %s", parser.config.name)
            return parser.error(exc)
