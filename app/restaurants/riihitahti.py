from app.restaurants.base import ImageMenuParser, RestaurantConfig


def get_parser():
    return ImageMenuParser(
        RestaurantConfig(
            name="Riihitähti",
            url="https://riihitahtibistro.fi/lounas/",
            fallback_url="https://www.lounaat.info/lounas/riihitahti-bistro/riihimaki",
            fallback_price=None,
            static_note=None,
            google_rating=4.4,
            google_review_count=577,
            image_match_terms=["lounas", "lounas-vko"],
            exclude_patterns=[
                r"^lounas$",
                r"^lounasta tarjolla",
                r"^tarjoamme arkisin",
                r"^kaikki kortit",
            ],
        )
    )
