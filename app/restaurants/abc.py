from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name="ABC Riihimäki",
            url="https://www.abcasemat.fi/asemat/abc-riihimaki-660967795/noutopoyta-lounas",
            fallback_url="https://www.lounaat.info/lounas/abc-riihimaki/riihimaki",
            fallback_price=None,
            show_price=False,
            static_note=None,
            google_rating=3.8,
            google_review_count=4573,
            exclude_patterns=[
                r"^aikuinen$",
                r"^juniori\s*8-12v$",
                r"^lapsi\s*3-7v$",
            ],
        )
    )
