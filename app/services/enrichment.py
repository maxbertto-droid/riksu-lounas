from __future__ import annotations

import re
import unicodedata
from urllib.parse import quote_plus

from app.models import LunchResult


RestaurantMeta = dict[str, object]


RESTAURANT_META: dict[str, RestaurantMeta] = {
    "Catering Rukola": {
        "address": "Lasitehtaantie 39, 11100 Riihimäki",
        "categories": ["Buffet", "Kotiruoka"],
    },
    "Estela": {
        "address": "Etelän Viertotie 2, 11130 Riihimäki",
        "categories": ["Buffet", "Eurooppalainen"],
    },
    "Lounasravintola Sali": {
        "address": "Yritystie 1, 11710 Riihimäki",
        "categories": ["Buffet", "Kotiruoka"],
    },
    "Obelix Riihimäki": {
        "address": "Hämeenkatu 21, 11100 Riihimäki",
        "categories": ["Kotiruoka", "Ravintola"],
    },
    "Papa’s Smokery BBQ": {
        "address": "Tehtaankatu 1, 11710 Riihimäki",
        "categories": ["BBQ", "Buffet"],
    },
    "Pizza & Buffa Prisma Riihimäki": {
        "address": "Voimalankatu 2, 11100 Riihimäki",
        "categories": ["Pizza", "Buffet", "Kasvis"],
    },
    "Teatterihotelli Riihimäki": {
        "address": "Hämeenaukio 1, 11100 Riihimäki",
        "categories": ["Buffet", "Eurooppalainen"],
    },
    "Pancho Villa": {
        "address": "Hämeenkatu 34, 11100 Riihimäki",
        "categories": ["Texmex", "Burger"],
    },
    "Little India": {
        "address": "Keskuskatu 10, 11100 Riihimäki",
        "categories": ["Intialainen", "Kasvis"],
    },
    "ABC Riihimäki": {
        "address": "Kinturintie 2, 11120 Riihimäki",
        "categories": ["Buffet", "Kotiruoka", "Pizza"],
    },
    "Midori": {
        "address": "Etelän Viertotie 2, 11130 Riihimäki",
        "categories": ["Sushi", "Aasialainen", "Buffet"],
    },
    "Jiang Nan Ravintola": {
        "address": "Keskuskatu 8, 11100 Riihimäki",
        "categories": ["Aasialainen", "Buffet"],
    },
    "Fasetti": {
        "address": "Tehtaankatu 23, 11910 Riihimäki",
        "categories": ["Buffet", "Kotiruoka", "Kahvila"],
    },
    "Riihitähti": {
        "address": "Hämeenkatu 58, 11100 Riihimäki",
        "categories": ["Pizza", "Kebab"],
    },
    "La Fresco": {
        "address": "Hämeenkatu 25, 11100 Riihimäki",
        "categories": ["Pizza", "Italialainen", "Pasta"],
    },
    "Ullan Pakari": {
        "address": "Virmanojankatu 6, 11710 Riihimäki",
        "categories": ["Kahvila", "Keitto", "Kotiruoka"],
    },
}


CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Aasialainen": ("aasia", "sushi", "wok", "nuudeli", "teppanyaki", "teriyaki", "soija"),
    "BBQ": ("bbq", "brisket", "savuliha", "smokery", "rib", "burger", "hampurilainen"),
    "Buffet": ("buffet", "buffa", "noutopöytä", "salaattipöytä", "lounaspöytä"),
    "Burger": ("burger", "hampurilainen"),
    "Intialainen": ("india", "intia", "curry", "tikka", "masala", "naan", "butter chicken"),
    "Italialainen": ("italia", "risotto", "mozzarella", "ristorante"),
    "Kahvila": ("kahvila", "pakari", "leipomo", "vitriini", "kahvi"),
    "Kasvis": ("kasvis", "vege", "vegaan", "ve ", "härkäpapu", "falafel", "tofu"),
    "Kebab": ("kebab", "shawarma"),
    "Keitto": ("keitto", "lohikeitto", "tomaattikeitto"),
    "Kotiruoka": ("kotiruoka", "lihapulla", "leike", "peruna", "kastike", "kiusaus", "makaroni"),
    "Pasta": ("pasta", "spagetti", "lasagne"),
    "Pizza": ("pizza", "pizzeria", "buffa"),
    "Texmex": ("texmex", "taco", "burrito", "nacho", "pancho", "fajita"),
}

STATUS_LABELS = {
    "ok": "Saatavilla",
    "partial": "Osittainen",
    "not_found": "Ei saatavilla",
    "error": "Ei saatavilla",
}


def enrich_lunch_result(result: LunchResult) -> LunchResult:
    meta = RESTAURANT_META.get(result.name, {})
    address = str(meta.get("address") or f"{result.name}, Riihimäki")
    location_query = str(meta.get("location_query") or f"{result.name}, {address}")

    result.slug = slugify(result.name)
    result.address = address
    result.location_query = location_query
    result.maps_url = google_maps_search_url(location_query)
    result.directions_url = google_maps_directions_url(location_query)
    result.price_value = parse_price_value(result.price)
    result.categories = infer_categories(result, meta)
    result.public_status = STATUS_LABELS.get(result.status, "Ei saatavilla")
    return result


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    normalized = normalized.replace("’", "").replace("'", "")
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", normalized).strip("-").lower()
    return normalized or "ravintola"


def google_maps_search_url(query: str) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(query)}"


def google_maps_directions_url(query: str) -> str:
    return f"https://www.google.com/maps/dir/?api=1&destination={quote_plus(query)}&travelmode=driving"


def parse_price_value(price: str | None) -> float | None:
    if not price:
        return None
    match = re.search(r"(\d{1,2})(?:[,.](\d{1,2}))?", price)
    if not match:
        return None
    euros = match.group(1)
    cents = (match.group(2) or "0").ljust(2, "0")[:2]
    try:
        return float(f"{euros}.{cents}")
    except ValueError:
        return None


def infer_categories(result: LunchResult, meta: RestaurantMeta) -> list[str]:
    categories = set(str(category) for category in meta.get("categories", []))
    haystack = " ".join([result.name, result.price or "", *result.items]).lower()

    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in haystack for keyword in keywords):
            categories.add(category)

    return sorted(categories)
