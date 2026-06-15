from __future__ import annotations

import asyncio
import logging
from datetime import datetime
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

    async def fetch_all(self) -> LunchResponse:
        logger.info("Fetching lunch data for %s restaurants", len(self.parsers))
        timeout = httpx.Timeout(REQUEST_TIMEOUT_SECONDS)
        limits = httpx.Limits(max_connections=8, max_keepalive_connections=4)
        async with httpx.AsyncClient(timeout=timeout, limits=limits, headers={"User-Agent": USER_AGENT}) as client:
            tasks = [self._safe_fetch(parser, client) for parser in self.parsers]
            results = await asyncio.gather(*tasks)

        results = [self._apply_restaurant_metadata(result) for result in results]
        now = datetime.now(ZoneInfo(TIMEZONE))
        response = LunchResponse(
            app_name=APP_NAME,
            date=now.date().isoformat(),
            updated_at=now,
            lunches=results,
        )
        self.cache.save(response)
        return response

    async def get_or_fetch(self) -> LunchResponse:
        cached = self.cache.load()
        if cached is not None and not self.cache.is_stale():
            cached.lunches = [self._apply_restaurant_metadata(result) for result in cached.lunches]
            return cached
        return await self.fetch_all()

    def _apply_restaurant_metadata(self, result: LunchResult) -> LunchResult:
        parser = next((item for item in self.parsers if item.config.name == result.name), None)
        if parser is None:
            return result
        result.google_rating = parser.config.google_rating
        result.google_review_count = parser.config.google_review_count
        return result

    async def _safe_fetch(self, parser: BaseRestaurantParser, client: httpx.AsyncClient) -> LunchResult:
        try:
            return await parser.fetch(client)
        except Exception as exc:  # noqa: BLE001 - one restaurant must never break all results
            logger.exception("Unexpected parser failure for %s", parser.config.name)
            return parser.error(exc)
