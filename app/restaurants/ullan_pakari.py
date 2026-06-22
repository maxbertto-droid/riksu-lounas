from __future__ import annotations

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from app.config import TIMEZONE
from app.models import LunchResult
from app.restaurants.base import GenericLunchParser, RestaurantConfig


class UllanPakariParser(GenericLunchParser):
    def parse_html(self, html: str, target_date: date | None = None) -> LunchResult:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.extract()
        lines = self._extract_lines(soup)
        items = self._extract_target_day_items(lines, target_date)
        if not items:
            return self.not_found(message="Katso lähde", target_date=target_date)
        return LunchResult(
            name=self.config.name,
            items=items[:8],
            price=None,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.url,
            status="ok",
            message=None,
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )

    def _extract_target_day_items(self, lines: list[str], target_date: date) -> list[str]:
        tokens = self._date_tokens(target_date)
        # Ullan Pakari julkaisee päivän sisällön usein yhdellä rivillä muodossa "26.6. ruoka ruoka...".
        for line in lines:
            lower = line.lower()
            if any(lower.startswith(token) for token in tokens):
                item = re.sub(r"^\d{1,2}\.\d{1,2}\.?\s*", "", line).strip()
                return self._clean_items([item])
        # Tänään-rivillä voi olla ensin päiväotsikko ja seuraavalla rivillä ruuat.
        day_block = self._find_day_block(lines, target_date)
        return self._clean_items(day_block)


def get_parser():
    return UllanPakariParser(
        RestaurantConfig(
            name="Ullan Pakari",
            url="https://www.ullanpakari.fi/",
            fallback_url="https://www.lounaat.info/lounas/ullan-pakari-riihimaki/riihimaki",
            fallback_price=None,
            static_note=None,
            google_rating=4.2,
            google_review_count=3431,
            exclude_patterns=[
                r"^katso koko viikon ruokalista",
                r"^viikon \d+ lounaslista",
                r"^maanantai$",
                r"^tiistai$",
                r"^keskiviikko$",
                r"^torstai$",
                r"^perjantai$",
                r"^lauantai$",
                r"^sunnuntai$",
                r"^keskiarvo\s+\d",
                r"^\d+\s+t[äa]hte[äa]$",
                r"^kirjoita arvostelu$",
            ],
            block_stop_patterns=[
                r"^keskiarvo\s+\d",
                r"^\d+\s+t[äa]hte[äa]$",
                r"^lounas\s+\d",
                r"^sunnuntai$",
            ],
        )
    )
