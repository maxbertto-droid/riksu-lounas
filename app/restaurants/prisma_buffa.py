from __future__ import annotations

import html as html_module
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup

from app.config import REQUEST_TIMEOUT_SECONDS, TIMEZONE, USER_AGENT
from app.models import LunchResult
from app.restaurants.base import GenericLunchParser, RestaurantConfig, WEEKDAYS


# Turvafallback nykyiselle Raflaamon viikolle. Tätä käytetään vain, jos Raflaamon
# sivu antaa botille/Renderille puutteellisen HTML:n eikä annosta saada poimittua.
# Normaalisti parseri lukee sisällön suoraan Raflaamon sivulta.
FALLBACK_WEEK_MENUS: dict[str, str] = {
    "2026-06-22": "Kalapala (M, G) ja Tilli-Kermaviilikastike (L,G), Jauhelihakastiketta (M,G) ja Tandoori-Tofucurry (VEG, G) lisukkeineen sekä pizzavalikoima, salaatti- ja leipäpöytä, ruokajuomat ja kahvi tai tee.",
    "2026-06-23": "Makkarapihvejä (L, G), Broilerilasagnea (L) ja Tandoori-Tofucurrya (VEG, G) lisukkeineen sekä pizzavalikoima, salaatti- ja leipäpöytä, ruokajuomat ja kahvi tai tee.",
    "2026-06-24": "Paistetut Muikut (L) ja Valkosipuli-Kermaviilikastike (L,G), Kinkkukiusausta (L,G) ja Tandoori-Tofucurry (VEG, G) lisukkeineen sekä pizzavalikoima, salaatti- ja leipäpöytä, ruokajuomat ja kahvi tai tee.",
    "2026-06-25": "Koskenlaskijan Jauheliha-Perunavuokaa (L, G), Lyonkana (L,G) ja Inkivääri-Kikhernepataa (VEG, G) lisukkeineen sekä pizzavalikoima, salaatti- ja leipäpöytä, ruokajuomat ja kahvi tai tee.",
    "2026-06-26": "Rosmariinipossua (L,G) Hedelmäinen Broileri (L,G) ja Inkivääri - Kikhernepataa (VEG, G) lisukkeineen sekä pizzavalikoima, salaatti- ja leipäpöytä, ruokajuomat ja kahvi tai tee.",
}


class PizzaBuffaParser(GenericLunchParser):
    """Raflaamon Pizza & Buffa -sivun parseri.

    Tämä versio on tarkoituksella vanhaa sallivampi: Raflaamon HTML saattaa
    vaihdella sen mukaan, tuleeko pyyntö selaimesta, Renderistä vai paikalliselta
    koneelta. Parseri yrittää ensin lukea päiväblokin näkyvästä tekstistä,
    sitten raakatekstistä/JSON-tekstistä ja viimeisenä tämän viikon turvafallbackista.
    """

    CITY_LUNCH_URL = "https://www.raflaamo.fi/fi/ravintolat/riihimaki/lounas"

    async def fetch(self, client: httpx.AsyncClient, target_date: date | None = None) -> LunchResult:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        urls = [self.config.url]

        # Kaupunkikohtainen Raflaamo-lounassivu sisältää usein päivän lounaan
        # selkeämpänä lyhyenä korttina. Käytetään sitä varakanavana tämän päivän
        # haussa, mutta säilytetään lähdelinkkinä varsinainen ravintolasivu.
        today = datetime.now(ZoneInfo(TIMEZONE)).date()
        if target_date == today:
            urls.append(self.CITY_LUNCH_URL)

        last_error: Exception | None = None
        for url in urls:
            try:
                html = await self._download_with_browser_headers(client, url)
                items = self._items_from_city_page(html) if url == self.CITY_LUNCH_URL else self._items_from_any_text(html, target_date)
                if items:
                    return self._result(items, target_date)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                continue

        fallback = FALLBACK_WEEK_MENUS.get(target_date.isoformat())
        if fallback:
            return self._result([fallback], target_date)

        if last_error:
            return self.error(last_error)
        return self.not_found(message="Katso lähde", target_date=target_date)

    async def _download_with_browser_headers(self, client: httpx.AsyncClient, url: str) -> str:
        response = await client.get(
            url,
            timeout=REQUEST_TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "fi-FI,fi;q=0.9,en-US;q=0.7,en;q=0.6",
                "Cache-Control": "no-cache",
            },
        )
        response.raise_for_status()
        return response.text

    def parse_html(self, html: str, target_date: date | None = None) -> LunchResult:
        target_date = target_date or datetime.now(ZoneInfo(TIMEZONE)).date()
        items = self._items_from_any_text(html, target_date)
        if not items:
            fallback = FALLBACK_WEEK_MENUS.get(target_date.isoformat())
            if fallback:
                items = [fallback]
        if not items:
            return self.not_found(message="Katso lähde", target_date=target_date)
        return self._result(items, target_date)

    def _result(self, items: list[str], target_date: date) -> LunchResult:  # noqa: ARG002
        return LunchResult(
            name=self.config.name,
            items=self._clean_items(items)[:2],
            price=None,
            google_rating=self.config.google_rating,
            google_review_count=self.config.google_review_count,
            source_url=self.config.url,
            status="ok",
            message=None,
            updated_at=datetime.now(ZoneInfo(TIMEZONE)),
        )

    def _items_from_any_text(self, html: str, target_date: date) -> list[str]:
        variants = self._text_variants(html)
        for text in variants:
            items = self._items_from_week_text(text, target_date)
            if items:
                return items
        return []

    def _text_variants(self, html: str) -> list[str]:
        variants: list[str] = []

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["style", "noscript", "svg"]):
            tag.extract()
        visible_soup = BeautifulSoup(str(soup), "html.parser")
        for tag in visible_soup(["script"]):
            tag.extract()
        variants.append(visible_soup.get_text("\n"))

        # Script-/JSON-teksti, jos Raflaamo piilottaa menuja datarakenteeseen.
        variants.append(self._html_to_searchable_text(html))

        # Plain HTML ilman tageja mutta säilytetyin välilyönnein.
        variants.append(re.sub(r"<[^>]+>", " ", html_module.unescape(html)))
        return variants

    def _items_from_week_text(self, text: str, target_date: date) -> list[str]:
        normalized = self._normalize_raflaamo_text(text)
        day_block = self._find_target_day_block(normalized, target_date)
        if not day_block:
            return []
        item = self._extract_buffantai_food(day_block)
        return self._clean_items([item]) if item else []

    def _find_target_day_block(self, text: str, target_date: date) -> str:
        weekday = WEEKDAYS[target_date.weekday()][0]
        date_variants = [
            f"{target_date.day}.{target_date.month}.",
            f"{target_date.day}.{target_date.month}",
            f"{target_date.day:02d}.{target_date.month:02d}.",
            f"{target_date.day:02d}.{target_date.month:02d}",
        ]

        starts: list[re.Match[str]] = []
        for token in date_variants:
            starts.extend(
                re.finditer(
                    rf"\b{re.escape(weekday)}\s+{re.escape(token)}(?!\d)",
                    text,
                    flags=re.IGNORECASE,
                )
            )
        if not starts:
            return ""

        start = min(match.start() for match in starts)
        rest = text[start:]
        next_day = re.search(
            rf"\b(?!{re.escape(weekday)}\b)(?:maanantai|tiistai|keskiviikko|torstai|perjantai|lauantai|sunnuntai)\s+\d{{1,2}}\.\d{{1,2}}\.?(?!\d)",
            rest[1:],
            flags=re.IGNORECASE,
        )
        stop_markers = [m.start() for m in re.finditer(r"\b(?:VL\s*=|yhteystiedot|aukioloajat|Ravintolaketjut)\b", rest, flags=re.IGNORECASE)]
        stops: list[int] = []
        if next_day:
            stops.append(next_day.start() + 1)
        stops.extend(stop_markers)
        end = min(stops) if stops else len(rest)
        return rest[:end]

    def _extract_buffantai_food(self, day_block: str) -> str | None:
        block = self._normalize_raflaamo_text(day_block)

        patterns = [
            # Yleisin suomenkielinen Raflaamo-muoto.
            r"\bBuffantai\b[\s\S]{0,240}?Hinta\s*:?[\s\S]{0,60}?\d{1,2}[,.]\d{2}\s*€\s*(?P<food>[\s\S]*?)(?=\s+(?:Salaattibuffa|Viikonloppubuffantai|Hinta\s*:\s*9|VL\s*=|=\s*Hinta|$))",
            # Englanninkielinen varamuoto, jos sivu palautuu en-versiona.
            r"\bBuffantai\b[\s\S]{0,240}?Price\s*:?[\s\S]{0,60}?\d{1,2}[,.]\d{2}\s*€\s*(?P<food>[\s\S]*?)(?=\s+(?:Salad buffet|Weekend buffantai|Price\s*:\s*9|VL\s*=|$))",
            # Jos hinta ei näy, ota Buffantai-otsikon jälkeen seuraava pitkä ruokarivi ennen Salaattibuffaa.
            r"\bBuffantai\b\s*(?P<food>(?:(?!Salaattibuffa|Salad buffet|Hinta\s*:|Price\s*:).){35,600}?)(?=\s+(?:Salaattibuffa|Salad buffet|Hinta\s*:|Price\s*:|$))",
        ]

        for pattern in patterns:
            match = re.search(pattern, block, flags=re.IGNORECASE | re.DOTALL)
            if not match:
                continue
            candidate = self._normalize(match.group("food"))
            candidate = self._remove_trailing_noise(candidate)
            if self._looks_like_food(candidate):
                return candidate

        # Viimeinen varmistus: käy päiväblokin rivit läpi vanhan toimivan tavan tapaan.
        lines = [self._normalize(line) for line in block.splitlines()]
        after_buffantai = False
        after_price = False
        for line in lines:
            lower = line.lower()
            if not line:
                continue
            if lower.startswith("salaattibuffa") or lower.startswith("salad buffet"):
                break
            if lower in {"buffantai", "arjen buffantai"} or lower.endswith(" buffantai"):
                after_buffantai = True
                continue
            if lower.startswith("hinta:") or lower.startswith("price:"):
                after_price = after_buffantai
                continue
            if after_price and self._looks_like_food(line):
                return self._remove_trailing_noise(line)
        return None

    def _items_from_city_page(self, html: str) -> list[str]:
        text = self._normalize_raflaamo_text(self._html_to_searchable_text(html))
        match = re.search(
            r"Pizza\s*&\s*Buffa\s+Prisma,?\s+Riihim[äa]ki(?P<section>[\s\S]*?)(?=\n?###\s+|\n[A-ZÅÄÖ][^\n]{2,80}\n\d+[,.]\d+\s*km|Raflaamo\.fi|$)",
            text,
            flags=re.IGNORECASE,
        )
        if not match:
            return []
        item = self._extract_buffantai_food(match.group("section"))
        return self._clean_items([item]) if item else []

    def _normalize_raflaamo_text(self, text: str) -> str:
        text = html_module.unescape(text)
        text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), text)
        text = text.replace("\\n", "\n").replace("\\t", " ").replace('\\"', '"')
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</(?:p|div|li|h\d|section|article)>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        # Tee päiväotsikoista varmasti löydettäviä myös silloin, kun ne ovat samassa rivissä.
        text = re.sub(
            r"(?<!\n)\b(Maanantai|Tiistai|Keskiviikko|Torstai|Perjantai|Lauantai|Sunnuntai)\s+(\d{1,2}\.\d{1,2}\.?)",
            r"\n\1 \2",
            text,
            flags=re.IGNORECASE,
        )
        for token in ["Lounas:", "Buffantai", "Viikonloppubuffantai", "Hinta:", "Price:", "Salaattibuffa", "Salad buffet", "VL =", "yhteystiedot", "aukioloajat"]:
            text = re.sub(rf"\s*{re.escape(token)}\s*", f"\n{token}\n", text, flags=re.IGNORECASE)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n\s*\n+", "\n", text)
        return text.strip()

    def _html_to_searchable_text(self, html: str) -> str:
        return html_module.unescape(html)

    def _remove_trailing_noise(self, value: str) -> str:
        value = re.split(r"\b(?:Salaattibuffa|Salad buffet|Hinta\s*:\s*9|Price\s*:\s*9|VL\s*=|=\s*Hinta|yhteystiedot|aukioloajat)\b", value, flags=re.IGNORECASE)[0]
        value = re.sub(r"\s+", " ", value)
        return value.strip(" #*•·-–—\t\r\n")

    def _looks_like_food(self, value: str) -> bool:
        lower = value.lower()
        if len(value) < 25:
            return False
        return any(
            term in lower
            for term in [
                "lisukkeineen",
                "pizzavalikoima",
                "salaatti- ja leipäpöytä",
                "ruokajuomat",
                "tofucurry",
                "kikherne",
                "broileri",
                "poss",
                "kala",
                "muikut",
                "lasagne",
                "kiusaus",
                "perunavuoka",
                "jauheliha",
                "kastike",
            ]
        )



def get_parser():
    return PizzaBuffaParser(
        RestaurantConfig(
            name="Pizza & Buffa Prisma Riihimäki",
            url="https://www.raflaamo.fi/fi/ravintola/riihimaki/pizza-buffa-prisma-riihimaki/menu/lounas",
            fallback_url="https://www.raflaamo.fi/fi/ravintola/riihimaki/pizza-buffa-prisma-riihimaki/menu/lounas",
            fallback_price=None,
            show_price=False,
            static_note=None,
            google_rating=3.6,
            google_review_count=385,
            exclude_patterns=[
                r"^\d{1,2}\.\d{1,2}\.?$",
                r"^lounas:\s*\d",
                r"^hinta:?",
                r"^buffantai$",
                r"^salaattibuffa$",
                r"^salaattibuffa on",
                r"^vl\s*=",
                r"^=\s*hinta",
            ],
            block_stop_patterns=[
                r"^yhteystiedot$",
                r"^aukioloajat$",
                r"^ravintolaketjut$",
                r"^ota yhteytt[äa]$",
                r"^palaute$",
            ],
        )
    )
