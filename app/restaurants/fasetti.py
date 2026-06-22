from __future__ import annotations

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from app.config import TIMEZONE
from app.models import LunchResult
from app.restaurants.base import GenericLunchParser, RestaurantConfig


class FasettiParser(GenericLunchParser):
    """Fasetin sivulle tehty tiukka päiväparseri.

    Fasetin sivugeneraattori rikkoo joskus keskiviikko-otsikon muotoon
    "K eskiviikko". Yleisparseri voi tällöin poimia seuraavan päivän rivejä.
    Tämä parseri tunnistaa viikonpäiväotsikot ensin kirjaintasolla ja katkaisee
    listan aina seuraavaan viikonpäivään.
    """

    DAY_NAME_TO_INDEX = {
        "maanantai": 0,
        "tiistai": 1,
        "keskiviikko": 2,
        "torstai": 3,
        "perjantai": 4,
        "lauantai": 5,
        "sunnuntai": 6,
    }

    def parse_html(self, html: str, target_date: date | None = None) -> LunchResult:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.extract()

        lines = self._extract_lines(soup)
        items = self._extract_exact_day_items(lines, target_date.weekday())

        if not items:
            return super().parse_html(html, target_date=target_date)

        price = self._find_price(lines) or self.config.fallback_price
        return LunchResult(
            name=self.config.name,
            items=items[:10],
            price=price,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.url,
            image_url=self.config.image_url,
            status="ok",
            message=None,
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )

    def _extract_exact_day_items(self, lines: list[str], target_weekday: int) -> list[str]:
        start_index: int | None = None

        for index, line in enumerate(lines):
            if self._weekday_heading_index(line) == target_weekday:
                start_index = index
                break

        if start_index is None:
            return []

        block: list[str] = []
        for line in lines[start_index + 1 :]:
            lower = line.lower()
            if self._weekday_heading_index(line) is not None:
                break
            if self._is_hard_block_stop(lower):
                break
            block.append(line)

        return self._clean_items(block)

    def _weekday_heading_index(self, line: str) -> int | None:
        # Poista kaikki paitsi kirjaimet: "K eskiviikko" -> "keskiviikko".
        letters_only = re.sub(r"[^a-zåäö]", "", line.lower())
        return self.DAY_NAME_TO_INDEX.get(letters_only)


def get_parser():
    return FasettiParser(
        RestaurantConfig(
            name='Fasetti',
            url='https://www.ravintola-fasetti.com/lounas/',
            fallback_url='https://www.lounaat.info/lounas/ravintola-fasetti/riihimaki',
            fallback_price='Lounas 13,50 €',
            static_note=None,
            google_rating=4.3,
            google_review_count=24,
        )
    )
