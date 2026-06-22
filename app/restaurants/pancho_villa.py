from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from app.config import TIMEZONE
from app.models import LunchResult
from app.restaurants.base import GenericLunchParser, RestaurantConfig


class PanchoVillaParser(GenericLunchParser):
    def parse_html(self, html: str, target_date: date | None = None) -> LunchResult:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.extract()

        lines = self._extract_lines(soup)
        section = self._extract_lunch_section(lines)
        day_block = self._find_day_block(section, target_date) if section else []
        items = self._clean_items(day_block)
        price = self._find_price(day_block) if self.config.show_price else None

        if not items:
            return self.not_found(message="Katso lähde", target_date=target_date)

        return LunchResult(
            name=self.config.name,
            items=items[:14],
            price=price,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.url,
            status="ok",
            message=None,
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )

    def _extract_lunch_section(self, lines: list[str]) -> list[str]:
        start = None
        for idx, line in enumerate(lines):
            if line.lower() == "lounaslista":
                start = idx + 1
                break
        if start is None:
            return []

        end = len(lines)
        for idx in range(start, len(lines)):
            lower = lines[idx].lower()
            if lower in {"palvelut", "varaa pöytä", "tilaa verkosta"}:
                end = idx
                break
        return lines[start:end]


def get_parser():
    return PanchoVillaParser(
        RestaurantConfig(
            name="Pancho Villa",
            url="https://panchovilla.fi/ravintolat/riihimaki/",
            fallback_url="https://panchovilla.fi/ravintolat/riihimaki/",
            fallback_price=None,
            static_note=None,
            google_rating=5.0,
            google_review_count=1,
            exclude_patterns=[
                r"^perjantaina\s+\d",
                r"^tänään\s+\d",
                r"^kaikkiin lounaisiin",
                r"^lounaslimu",
                r"^lisää remudippi",
                r"^lounas arkisin",
            ],
        )
    )
