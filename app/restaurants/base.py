from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from urllib.parse import urljoin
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
    r"^katso koko viikon ruokalista",
    r"^lataa menu$",
    r"^lounas kello",
    r"^muutokset ruokalistaan",
    r"^ruokalistoissa muutokset",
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
    r"^home$",
    r"^soita meille$",
    r"^tilaa online$",
    r"^pöytävaraus$",
    r"^lounaslista\s*\|",
    r"^lounaslista$",
    r"^viikon lounaslistamme",
    r"^lounasbuffet avoinna",
    r"^ma-pe klo",
    r"^lounas arkisin",
    r"^lounas sisältää",
    r"^lounaan hinta",
    r"^eläkeläiset ja opiskelijat",
    r"^lapset \d",
    r"^kesäkuun lounas burgeri",
    r"^aikuinen$",
    r"^juniori",
    r"^lapsi 3-7v",
    r"^viikon \d+ lounaslista",
    r"^lounas vko",
    r"^l=\s*laktoositon",
    r"^vl=\s*vähälaktoosinen",
    r"^v=\s*vegaaninen",
    r"^g\s*-\s*gluteeniton",
    r"^g=\s*gluteeniton",
    r"^l\s*-\s*laktoositon",
    r"^m\s*-\s*maidoton",
    r"^lounaaseen sisältyy",
    r"^rukolan herkulliseen lounaaseen",
    r"^keskiarvo\s+\d",
    r"^\d+\s+t[äa]hte[äa]$",
    r"^kirjoita arvostelu$",
]

BLOCK_STOP_PATTERNS = [
    # Yleiset sivuston footerit, mainokset ja ravintolan yleisesittelyt, joita ei haluta päivän menuun.
    r"^joka arkipäivä$",
    r"^rakkaudesta",
    r"hyv\s*[äa]+\s*n\s*ruokaan",
    r"^vuokra-astiat$",
    r"^pieniin$",
    r"^ja suuriin tilaisuuksiin$",
    r"^astiavuokrauksesta",
    r"^www\.",
    r"^https?://",
    r"^lounasravintola\s+sali$",
    r"^yritystie\s+\d+",
    r"^lasitehtaantie\s+\d+",
    r"^hämeenkatu\s+\d+",
    r"^kauppakatu\s+\d+",
    r"^virmanojankatu\s+\d+",
    r"^\d{5}\s+riihim",
    r"^riihim[äa]ki$",
    r"^puh\.?",
    r"^\+?\d{2,}",
    r"^[\w.+-]+@[\w.-]+\.[a-z]{2,}$",
    r"^yhteystiedot$",
    r"^ota yhteytt[äa]$",
    r"^aukioloajat$",
    r"^osoite$",
    r"^sijainti$",
    r"^maksutavat$",
    r"^palvelut$",
    r"^varaa pöyt[äa]$",
    r"^tilaa verkosta$",
    r"^seuraa meit[äa]",
    r"^instagram$",
    r"^facebook$",
    r"^tiktok$",
    r"^copyright",
    r"^©",
    r"^cookies?$",
    r"^we use cookies",
    r"^accept only necessary",
    r"^advanced settings",
    r"^essential cookies",
    r"^save$",
    r"^rekisteriseloste$",
    r"^tietosuojaseloste$",
    r"^ev[äa]ste",
    r"^privacy policy$",
    r"^private policy$",
    r"^terms",
    r"^site map$",
    r"^ravintolan tiedot$",
    r"^ravintolamme$",
    r"^meist[äa]$",
    r"^etusivulle$",
    r"^ravintola obelix$",
    r"^muut ravintolamme$",
    r"^nauti ravintolassamme",
    r"^teatterihotelli\s+riihim[äa]ki$",
    r"^h[äa]meenaukio\s+\d+",
    r"^vastaanotto$",
    r"^yrityspalvelut$",
    r"^kirjoita arvostelu$",
    r"^keskiarvo\s+\d",
    r"^\d+\s+t[äa]hte[äa]$",
]

PRICE_PATTERNS = [
    r"(?:lounaan hinta|lounas|buffet|aikuinen|keittolounas)[^\n]{0,45}?\d{1,2}[,.]?\d{0,2}\s?(?:€|eur|e)\b",
    r"\d{1,2}[,.]\d{2}\s?(?:€|eur|e)\b",
    r"\d{1,2}\s?(?:€|eur)\b",
]

DATE_IN_LINE_RE = re.compile(r"\b\d{1,2}\.\d{1,2}\.?\b")


@dataclass(slots=True)
class RestaurantConfig:
    name: str
    url: str
    fallback_url: str | None = None
    fallback_price: str | None = None
    static_note: str | None = None
    google_rating: float | None = None
    google_review_count: int | None = None
    image_url: str | None = None
    show_price: bool = True
    exclude_patterns: list[str] = field(default_factory=list)
    block_stop_patterns: list[str] = field(default_factory=list)
    image_match_terms: list[str] = field(default_factory=list)
    # Jos sivulla on päivämäärillä merkitty viikkolista, älä arvaa väärältä viikolta.
    require_target_date_if_dated: bool = True


class BaseRestaurantParser(ABC):
    config: RestaurantConfig

    def __init__(self, config: RestaurantConfig):
        self.config = config

    @abstractmethod
    async def fetch(self, client: httpx.AsyncClient, target_date: date | None = None) -> LunchResult:
        """Fetch and parse lunch data for one restaurant."""

    def not_found(self, message: str | None = None, target_date: date | None = None) -> LunchResult:
        now = datetime.now(ZoneInfo(TIMEZONE))
        return LunchResult(
            name=self.config.name,
            items=[],
            price=self.config.fallback_price if self.config.show_price else None,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.fallback_url or self.config.url,
            image_url=self.config.image_url,
            status="not_found",
            message=message or "Katso lähde",
            updated_at=now,
        )

    def error(self, exc: Exception) -> LunchResult:
        return LunchResult(
            name=self.config.name,
            items=[],
            price=self.config.fallback_price if self.config.show_price else None,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.fallback_url or self.config.url,
            image_url=self.config.image_url,
            status="error",
            message="Katso lähde",
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )


class GenericLunchParser(BaseRestaurantParser):
    """Safe generic parser for restaurant pages and lounaat.info-style pages."""

    async def fetch(self, client: httpx.AsyncClient, target_date: date | None = None) -> LunchResult:
        last_error: Exception | None = None
        urls = [self.config.url]
        if self.config.fallback_url and self.config.fallback_url not in urls:
            urls.append(self.config.fallback_url)

        for url in urls:
            try:
                html = await self._download(client, url)
                result = self.parse_html(html, target_date=target_date)
                result.source_url = url
                if result.status != "not_found" or url == urls[-1]:
                    return result
            except Exception as exc:  # noqa: BLE001 - each restaurant must fail safely
                last_error = exc
                continue

        if last_error:
            return self.error(last_error)
        return self.not_found(target_date=target_date)

    async def _download(self, client: httpx.AsyncClient, url: str) -> str:
        response = await client.get(
            url,
            timeout=REQUEST_TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        return response.text

    def parse_html(self, html: str, target_date: date | None = None) -> LunchResult:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.extract()

        lines = self._extract_lines(soup)
        day_block = self._find_day_block(lines, target_date)
        fallback_block = [] if self._page_has_menu_dates(lines) else self._find_lunch_related_lines(lines)
        selected = day_block or fallback_block

        items = self._clean_items(selected)
        price = None
        if self.config.show_price:
            price = self._find_price(selected) or self._find_price(lines) or self.config.fallback_price

        if self.config.static_note and not items and not self.config.image_url:
            items = [self.config.static_note]

        if not items and not self.config.image_url:
            return self.not_found(target_date=target_date)

        status = "ok" if day_block or self.config.image_url else "partial"
        message = None if day_block or self.config.image_url else "Katso lähde"

        return LunchResult(
            name=self.config.name,
            items=items[:14],
            price=price,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.url,
            image_url=self.config.image_url,
            status=status,
            message=message,
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )

    def _extract_lines(self, soup: BeautifulSoup) -> list[str]:
        raw = soup.get_text("\n")
        lines: list[str] = []
        previous_key: str | None = None
        for line in raw.splitlines():
            cleaned = self._normalize(line)
            if not cleaned or len(cleaned) < 2:
                continue
            key = cleaned.lower()
            # Älä poista samaa ruokalajia koko sivulta: moni ravintola toistaa vakiolounaita eri päivinä.
            # Poistetaan vain välittömät tuplarivit, joita sivugeneraattorit usein tuottavat.
            if key == previous_key:
                continue
            previous_key = key
            lines.append(cleaned)
        return lines

    def _find_day_block(self, lines: list[str], target_date: date) -> list[str]:
        if self.config.require_target_date_if_dated and self._page_has_menu_dates(lines) and not self._page_has_target_date(lines, target_date):
            return []

        day_terms = WEEKDAYS[target_date.weekday()]
        date_tokens = self._date_tokens(target_date)

        start_index: int | None = None
        for idx, line in enumerate(lines):
            lower = line.lower()
            if self._is_weekday_range(lower):
                continue
            has_target_date = any(token in lower for token in date_tokens)
            has_any_date = bool(DATE_IN_LINE_RE.search(lower))
            has_day = self._contains_day_term(lower, day_terms)

            if has_day and has_any_date and not has_target_date:
                continue
            if has_target_date and ("tänään" in lower or has_day or len(line.split()) <= 5):
                start_index = idx
                break
            if not self._page_has_menu_dates(lines) and has_day and self._is_clean_day_heading(lower):
                start_index = idx
                break
            # Viikkolistoissa päivä voi olla omalla rivillään ja seuraava rivi alkaa päivämäärällä.
            if self._page_has_menu_dates(lines) and has_day and self._is_clean_day_heading(lower):
                nearby = " ".join(item.lower() for item in lines[idx : idx + 3])
                if any(token in nearby for token in date_tokens):
                    start_index = idx
                    break

        if start_index is None:
            return []

        end_index = len(lines)
        other_terms = [term for weekday, terms in WEEKDAYS.items() if weekday != target_date.weekday() for term in terms]
        for idx in range(start_index + 1, len(lines)):
            lower = lines[idx].lower()
            if self._is_hard_block_stop(lower):
                end_index = idx
                break
            if self._is_heading_for_other_day(lower, other_terms, target_date):
                end_index = idx
                break

        return lines[start_index + 1 : end_index]

    def _date_tokens(self, target_date: date) -> set[str]:
        return {
            f"{target_date.day}.{target_date.month}.",
            f"{target_date.day}.{target_date.month}",
            f"{target_date.day:02d}.{target_date.month:02d}.",
            f"{target_date.day:02d}.{target_date.month:02d}",
        }

    def _contains_day_term(self, lower: str, terms: tuple[str, ...] | list[str]) -> bool:
        # Normaali osuma: "keskiviikko", "ke" jne.
        if any(re.search(rf"\b{re.escape(term)}\b", lower) for term in terms):
            return True

        # Osa sivugeneraattoreista rikkoo viikonpäivän otsikon välilyönnillä,
        # esim. Fasetin sivulla "K eskiviikko". Tunnista tällaiset vain
        # pitkille viikonpäivänimille, ettei lyhyet lyhenteet kuten "ma" tai
        # "ke" osu vahingossa tavallisiin sanoihin.
        compact = re.sub(r"\s+", "", lower)
        long_terms = [term for term in terms if len(term) > 2]
        return any(re.search(rf"\b{re.escape(term)}\b", compact) for term in long_terms)

    def _page_has_target_date(self, lines: list[str], target_date: date) -> bool:
        tokens = self._date_tokens(target_date)
        return any(any(token in line.lower() for token in tokens) for line in lines)

    def _page_has_menu_dates(self, lines: list[str]) -> bool:
        all_terms = [term for terms in WEEKDAYS.values() for term in terms]
        for line in lines:
            lower = line.lower()
            if not DATE_IN_LINE_RE.search(lower):
                continue
            if "tänään" in lower or self._contains_day_term(lower, all_terms):
                return True
        return False

    def _is_weekday_range(self, lower: str) -> bool:
        return bool(
            re.search(r"\bma(?:anantai)?\s*[-–—]\s*pe(?:rjantai)?\b", lower)
            or re.search(r"\bmaanantai\s*[-–—]\s*perjantai\b", lower)
            or re.search(r"\bma\s*[-–—]\s*to\b", lower)
            or re.search(r"\bma\s*[-–—]\s*la\b", lower)
        )

    def _looks_like_day_heading(self, lower: str) -> bool:
        all_terms = [term for terms in WEEKDAYS.values() for term in terms]
        if re.fullmatch(r"(?:tänään|huomenna|eilen)\s*-?\s*\d{1,2}\.\d{1,2}\.?", lower):
            return True
        if re.fullmatch(r"\d{1,2}\.\d{1,2}\.?", lower):
            return True
        if self._contains_day_term(lower, all_terms) and self._is_clean_day_heading(lower):
            return True
        return False

    def _is_clean_day_heading(self, lower: str) -> bool:
        if self._is_weekday_range(lower):
            return False
        if "arkisin" in lower or "avoinna" in lower or "klo" in lower or re.search(r"\d{1,2}[:.]\d{2}", lower):
            return False
        if len(lower.split()) > 5:
            return False
        return True

    def _is_heading_for_other_day(self, lower: str, other_terms: list[str], target_date: date) -> bool:
        if any(token in lower for token in self._date_tokens(target_date)):
            return False
        if self._is_weekday_range(lower):
            return False
        if not self._contains_day_term(lower, other_terms):
            return False
        return self._is_clean_day_heading(lower) or bool(DATE_IN_LINE_RE.search(lower))

    def _is_hard_block_stop(self, lower: str) -> bool:
        patterns = BLOCK_STOP_PATTERNS + self.config.block_stop_patterns
        return any(re.search(pattern, lower, flags=re.IGNORECASE) for pattern in patterns)

    def _find_lunch_related_lines(self, lines: list[str]) -> list[str]:
        keywords = ("lounas", "buffet", "keitto", "salaatti", "päivän", "hinta", "€")
        found: list[str] = []
        for line in lines:
            lower = line.lower()
            if self._is_hard_block_stop(lower):
                continue
            if any(keyword in lower for keyword in keywords):
                found.append(line)
        return found[:22]

    def _clean_items(self, lines: list[str]) -> list[str]:
        items: list[str] = []
        seen: set[str] = set()
        all_patterns = NOISE_PATTERNS + self.config.exclude_patterns
        for line in lines:
            cleaned = self._normalize(line)
            lower = cleaned.lower()
            if not cleaned:
                continue
            if self._is_hard_block_stop(lower):
                break
            if self._looks_like_day_heading(lower):
                continue
            if any(re.search(pattern, lower, flags=re.IGNORECASE) for pattern in all_patterns):
                continue
            if re.search(r"(?:www\.|https?://)", lower):
                continue
            if re.search(r"\b\d{5}\s+riihim", lower) or re.search(r"\b[a-zåäö]+tie\s+\d+", lower):
                continue
            if re.fullmatch(r"[-–—]", cleaned):
                continue
            if self._looks_like_only_price(cleaned):
                continue
            if len(cleaned) > 220:
                cleaned = cleaned[:217].rstrip() + "..."
            key = cleaned.lower()
            if key in seen:
                continue
            seen.add(key)
            items.append(cleaned)

        return items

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
        value = value.replace("\xa0", " ").replace("\u200b", " ")
        value = re.sub(r"\s+", " ", value)
        value = value.strip(" #*•·-–—\t\r\n")
        return value.strip()


class ImageMenuParser(GenericLunchParser):
    """Parser for lunch menus that are published as an image on the page."""

    async def fetch(self, client: httpx.AsyncClient, target_date: date | None = None) -> LunchResult:
        try:
            html = await self._download(client, self.config.url)
            soup = BeautifulSoup(html, "html.parser")
            image_url = self._find_menu_image(soup, self.config.url) or self.config.image_url
            if image_url:
                return LunchResult(
                    name=self.config.name,
                    items=[],
                    price=self.config.fallback_price if self.config.show_price else None,
                    google_rating=self.config.google_rating,
                    google_review_count=self.config.google_review_count,
                    source_url=self.config.url,
                    image_url=image_url,
                    status="ok",
                    message=None,
                    updated_at=datetime.now(ZoneInfo(TIMEZONE)),
                )
            return self.parse_html(html, target_date=target_date)
        except Exception as exc:  # noqa: BLE001
            return self.error(exc)

    def _find_menu_image(self, soup: BeautifulSoup, base_url: str) -> str | None:
        terms = [term.lower() for term in (self.config.image_match_terms or ["lounas", "menu"])]
        fallback: str | None = None
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
            if not src:
                continue
            alt = img.get("alt") or ""
            haystack = f"{src} {alt}".lower()

            # Älä käytä somen/logojen pieniä kuvakkeita lounaslistana.
            if any(skip in haystack for skip in ["instagram", "facebook", "logo", "icon", "svg"]):
                continue

            absolute = urljoin(base_url, src)
            if fallback is None:
                fallback = absolute
            if any(term in haystack for term in terms):
                return absolute

        # Jos kyseessä on kuvalounaslista mutta alt/src ei sisällä odotettua sanaa,
        # näytä ensimmäinen järkevä sisältökuva ennemmin kuin tyhjä kortti.
        return fallback or self.config.image_url


class StaticFallbackParser(GenericLunchParser):
    """For restaurants whose pages do not expose a machine-readable lunch menu."""

    async def fetch(self, client: httpx.AsyncClient, target_date: date | None = None) -> LunchResult:  # noqa: ARG002
        return LunchResult(
            name=self.config.name,
            items=[self.config.static_note or "Katso lähde"],
            price=self.config.fallback_price if self.config.show_price else None,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.fallback_url or self.config.url,
            image_url=self.config.image_url,
            status="not_found",
            message="Katso lähde",
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )
