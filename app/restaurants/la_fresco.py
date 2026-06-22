from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name="La Fresco",
            url="https://lafresco.fi/lounas/",
            fallback_url="https://lafresco.fi/",
            fallback_price=None,
            static_note="Katso lähde",
            google_rating=4.3,
            google_review_count=686,
            exclude_patterns=[
                r"^lounas\s*[–-]\s*ristorante la fresco",
                r"^lounas$",
            ],
        )
    )
