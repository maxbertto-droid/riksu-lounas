from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup

from app.config import REQUEST_TIMEOUT_SECONDS, TIMEZONE, USER_AGENT
from app.models import LunchResult


WEEKDAYS = {
    0: ("maanantai", "maanantaina", "ma"),
    1: ("tiistai", "tiistaina", "ti"),
    2: ("keskiviikko", "keskiviikkona", "ke"),
    3: ("torstai", "torstaina", "to"),
    4: ("perjantai", "perjantaina", "pe"),
    5: ("lauantai", "lauantaina", "la"),
    6: ("sunnuntai", "sunnuntaina", "su"),
}

NOISE_PATTERNS = [
    r"^hae$",
    r"^kirjaudu$",
    r"^arvostelut?$",
    r"^katso päivän lounaslista",
    r"^katso ruokien ravintoarvot",
    r"^lataa menu$",
    r"^lounas kello",
    r"^muutokset ruokalistaan",
    r"^pidämme oikeuden",
    r"^lihan alkuperämaa",
    r"^mikäli sinulla",
    r"^kysy allergeenit",
    r"^image$",
    r"^valikko$",
    r"^lisää$",
    r"^etusivu$",
    r"^yhteystiedot$",
    r"^menu$",
]

PRICE_PATTERNS = [
    r"(?:lounaan hinta|lounas|buffet|aikuinen|keittolounas)[^\n]{0,45}?\d{1,2}[,.]?\d{0,2}\s?(?:€|eur|e)\b",
    r"\d{1,2}[,.]\d{2}\s?(?:€|eur|e)\b",
    r"\d{1,2}\s?(?:€|eur)\b",
]


@dataclass(slots=True)
class RestaurantConfig:
    name: str
    url: str
    fallback_url: str | None = None
    fallback_price: str | None = None
    static_note: str | None = None
    google_rating: float | None = None
    google_review_count: int | None = None


class BaseRestaurantParser(ABC):
    config: RestaurantConfig

    def __init__(self, config: RestaurantConfig):
        self.config = config

    @abstractmethod
    async def fetch(self, client: httpx.AsyncClient) -> LunchResult:
        """Fetch and parse lunch data for one restaurant."""

    def not_found(self, message: str | None = None) -> LunchResult:
        return LunchResult(
            name=self.config.name,
            items=[],
            price=self.config.fallback_price,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.fallback_url or self.config.url,
            status="not_found",
            message=message or "Lounastietoja ei löytynyt automaattisesti.",
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )

    def error(self, exc: Exception) -> LunchResult:
        return LunchResult(
            name=self.config.name,
            items=[],
            price=self.config.fallback_price,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.fallback_url or self.config.url,
            status="error",
            message=f"Haku epäonnistui: {type(exc).__name__}",
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )


class GenericLunchParser(BaseRestaurantParser):
    """A safe generic parser for restaurant pages and lounaat.info-style pages.

    The goal is MVP robustness: extract today's section when day headings exist,
    otherwise fall back to lunch-related lines. Restaurant-specific parsers can
    subclass this later and override parse_html().
    """

    async def fetch(self, client: httpx.AsyncClient) -> LunchResult:
        last_error: Exception | None = None
        urls = [self.config.url]
        if self.config.fallback_url and self.config.fallback_url not in urls:
            urls.append(self.config.fallback_url)

        for url in urls:
            try:
                html = await self._download(client, url)
                result = self.parse_html(html)
                result.source_url = url
                if result.status != "not_found" or url == urls[-1]:
                    return result
            except Exception as exc:  # noqa: BLE001 - each restaurant must fail safely
                last_error = exc
                continue

        if last_error:
            return self.error(last_error)
        return self.not_found()

    async def _download(self, client: httpx.AsyncClient, url: str) -> str:
        response = await client.get(
            url,
            timeout=REQUEST_TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        return response.text

    def parse_html(self, html: str) -> LunchResult:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.extract()

        lines = self._extract_lines(soup)
        today_block = self._find_today_block(lines)
        fallback_block = self._find_lunch_related_lines(lines)
        selected = today_block or fallback_block

        items = self._clean_items(selected)
        price = self._find_price(selected) or self._find_price(lines) or self.config.fallback_price

        if self.config.static_note and not items:
            items = [self.config.static_note]

        if not items:
            return self.not_found()

        status = "ok" if today_block else "partial"
        message = None if today_block else "Katso lähde"

        return LunchResult(
            name=self.config.name,
            items=items[:14],
            price=price,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.url,
            status=status,
            message=message,
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )

    def _extract_lines(self, soup: BeautifulSoup) -> list[str]:
        raw = soup.get_text("\n")
        lines: list[str] = []
        seen: set[str] = set()
        for line in raw.splitlines():
            cleaned = self._normalize(line)
            if not cleaned or len(cleaned) < 2:
                continue
            key = cleaned.lower()
            if key in seen:
                continue
            seen.add(key)
            lines.append(cleaned)
        return lines

    def _find_today_block(self, lines: list[str]) -> list[str]:
        now = datetime.now(ZoneInfo(TIMEZONE))
        day_terms = WEEKDAYS[now.weekday()][:2]
        date_tokens = {
            f"{now.day}.{now.month}.",
            f"{now.day}.{now.month}",
            f"{now.day:02d}.{now.month:02d}.",
            f"{now.day:02d}.{now.month:02d}",
        }

        start_index: int | None = None
        for idx, line in enumerate(lines):
            lower = line.lower()
            has_day = any(term in lower for term in day_terms)
            has_date = any(token in lower for token in date_tokens)
            if has_day and (has_date or len(line.split()) <= 4):
                start_index = idx
                break

        if start_index is None:
            return []

        end_index = len(lines)
        other_days = [term for weekday, terms in WEEKDAYS.items() if weekday != now.weekday() for term in terms[:2]]
        for idx in range(start_index + 1, len(lines)):
            lower = lines[idx].lower()
            if any(re.search(rf"\b{re.escape(day)}\b", lower) for day in other_days):
                end_index = idx
                break

        return lines[start_index + 1 : end_index]

    def _find_lunch_related_lines(self, lines: list[str]) -> list[str]:
        keywords = ("lounas", "buffet", "keitto", "salaatti", "päivän", "hinta", "€")
        found: list[str] = []
        for line in lines:
            lower = line.lower()
            if any(keyword in lower for keyword in keywords):
                found.append(line)
        return found[:20]

    def _clean_items(self, lines: list[str]) -> list[str]:
        items: list[str] = []
        for line in lines:
            cleaned = self._normalize(line)
            lower = cleaned.lower()
            if not cleaned:
                continue
            if any(re.search(pattern, lower) for pattern in NOISE_PATTERNS):
                continue
            if re.fullmatch(r"[-–—]", cleaned):
                continue
            if len(cleaned) > 220:
                cleaned = cleaned[:217].rstrip() + "..."
            items.append(cleaned)

        # Remove pure price rows when there are real menu rows, but keep them if
        # they are the only useful extracted information.
        non_price = [item for item in items if not self._looks_like_only_price(item)]
        return non_price if non_price else items

    def _find_price(self, lines: list[str]) -> str | None:
        joined = "\n".join(lines)
        for pattern in PRICE_PATTERNS:
            match = re.search(pattern, joined, flags=re.IGNORECASE)
            if match:
                return self._normalize(match.group(0))
        return None

    def _looks_like_only_price(self, line: str) -> bool:
        lower = line.lower()
        if any(word in lower for word in ("hinta", "lounas", "buffet", "aikuinen", "opiskelija")):
            return False
        return bool(re.fullmatch(r"\d{1,2}[,.]?\d{0,2}\s?(€|eur|e)", lower))

    def _normalize(self, value: str) -> str:
        return re.sub(r"\s+", " ", value.replace("\xa0", " ")).strip(" -–—\t\r\n")


class StaticFallbackParser(GenericLunchParser):
    """For restaurants whose pages do not expose a machine-readable lunch menu."""

    async def fetch(self, client: httpx.AsyncClient) -> LunchResult:  # noqa: ARG002
        return LunchResult(
            name=self.config.name,
            items=[self.config.static_note or "Lounastietoja ei löytynyt automaattisesti."],
            price=self.config.fallback_price,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.fallback_url or self.config.url,
            status="not_found",
            message="Tälle ravintolalle on lisätty lähdelinkki, mutta automaattista päivän ruokalistaa ei löytynyt luotettavasti.",
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )
