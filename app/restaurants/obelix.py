from __future__ import annotations

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup

from app.config import TIMEZONE
from app.models import LunchResult
from app.restaurants.base import GenericLunchParser, RestaurantConfig, WEEKDAYS


class ObelixParser(GenericLunchParser):
    """Obelix parser.

    Obelix haetaan ensisijaisesti Lounaat.info-sivulta, koska se näyttää
    Riihimäen Obelixille koko viikon päiväkohtaiset lounaat luotettavammin
    kuin Obelixin oma sivu. Tälle on oma parseri, koska tiistain lohkossa
    ensimmäinen rivi voi olla pelkkä hinta, jolloin yleisparseri saattoi
    joskus tulkita lohkon tyhjäksi / epävarmaksi.
    """

    async def fetch(self, client: httpx.AsyncClient, target_date: date | None = None) -> LunchResult:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        try:
            html = await self._download(client, self.config.url)
            result = self.parse_html(html, target_date=target_date)
            result.source_url = self.config.fallback_url or self.config.url
            return result
        except Exception as exc:  # noqa: BLE001
            return self.error(exc)

    def parse_html(self, html: str, target_date: date | None = None) -> LunchResult:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.extract()

        lines = self._extract_lines(soup)
        block = self._find_obelix_day_block(lines, target_date)
        items = self._clean_obelix_items(block)
        price = self._find_price(block) or self.config.fallback_price

        if not items:
            return self.not_found(target_date=target_date)

        return LunchResult(
            name=self.config.name,
            items=items[:16],
            price=price,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.fallback_url or self.config.url,
            image_url=self.config.image_url,
            status="ok",
            message=None,
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )

    def _find_obelix_day_block(self, lines: list[str], target_date: date) -> list[str]:
        day_terms = WEEKDAYS[target_date.weekday()]
        date_tokens = self._date_tokens(target_date)

        start_index: int | None = None
        for idx, line in enumerate(lines):
            lower = line.lower()
            if self._is_weekday_range(lower):
                continue

            has_target_date = any(token in lower for token in date_tokens)
            has_target_day = self._contains_day_term(lower, day_terms)

            # Lounaat.info käyttää muotoa "Tiistaina 23.6.".
            # Hyväksytään myös pelkkä päiväotsikko, koska sivu on aina ajantasainen viikkolista.
            if (has_target_day and has_target_date) or (has_target_day and self._is_clean_day_heading(lower)):
                start_index = idx
                break

        if start_index is None:
            return []

        end_index = len(lines)
        all_other_day_terms = [term for weekday, terms in WEEKDAYS.items() if weekday != target_date.weekday() for term in terms]
        for idx in range(start_index + 1, len(lines)):
            lower = lines[idx].lower()
            if self._is_hard_block_stop(lower) and not self._looks_like_only_price(lines[idx]):
                end_index = idx
                break
            if self._is_obelix_other_day_heading(lower, all_other_day_terms):
                end_index = idx
                break
            if re.search(r"^lounasravintoloita lähistöllä$", lower):
                end_index = idx
                break

        return lines[start_index + 1 : end_index]

    def _is_obelix_other_day_heading(self, lower: str, other_day_terms: list[str]) -> bool:
        if not self._contains_day_term(lower, other_day_terms):
            return False
        # Päivän otsikko on yleensä lyhyt ja/tai sisältää päivämäärän.
        return bool(re.search(r"\b\d{1,2}\.\d{1,2}\.?", lower) or self._is_clean_day_heading(lower))

    def _clean_obelix_items(self, lines: list[str]) -> list[str]:
        items: list[str] = []
        seen: set[str] = set()
        for line in lines:
            cleaned = self._normalize(line)
            lower = cleaned.lower()
            if not cleaned:
                continue
            if lower.startswith("lounas kello"):
                continue
            if self._looks_like_only_price(cleaned):
                continue
            if self._is_hard_block_stop(lower):
                break
            if any(re.search(pattern, lower, flags=re.IGNORECASE) for pattern in self.config.exclude_patterns):
                continue
            if self._looks_like_day_heading(lower):
                continue
            key = lower
            if key in seen:
                continue
            seen.add(key)
            items.append(cleaned)
        return items


def get_parser():
    return ObelixParser(
        RestaurantConfig(
            name="Obelix Riihimäki",
            url="https://www.lounaat.info/lounas/obelix-riihimaki/riihimaki",
            fallback_url="https://www.obelixriihimaki.fi/viikon-lounaslista/",
            fallback_price=None,
            static_note=None,
            google_rating=4.3,
            google_review_count=743,
            show_price=True,
            exclude_patterns=[
                r"^lounas kello",
                r"^ma-pe:",
                r"^käyttäjien arvio",
                r"^obelix riihimäki$",
                r"^hämeenkatu",
                r"^obelixriihimaki@",
                r"^\+358",
                r"^137$",
                r"^1 tähteä$",
                r"^2 tähteä$",
                r"^3 tähteä$",
                r"^4 tähteä$",
                r"^5 tähteä$",
            ],
            block_stop_patterns=[
                r"^lounasravintoloita lähistöllä$",
                r"^arvostelut$",
                r"^keskiarvo",
                r"^yhteensä \d+ arvostelua",
                r"^lounaat\.info$",
                r"^kävijöille$",
                r"^ravintoloitsijalle$",
            ],
        )
    )
