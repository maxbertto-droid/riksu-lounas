from app.restaurants.base import ImageMenuParser, RestaurantConfig


def get_parser():
    return ImageMenuParser(
        RestaurantConfig(
            name="Estela",
            url="https://www.estela.fi/lounaslista",
            fallback_url="https://www.estela.fi/lounaslista",
            fallback_price=None,
            static_note=None,
            google_rating=4.6,
            google_review_count=39,
            image_match_terms=["chatgpt image", "lounaslista", "estela buffet", "buffet"],
            exclude_patterns=[
                r"^lounaslista\s*\|\s*estela",
                r"^lounaslista$",
                r"^viikon lounaslistamme",
                r"^lounasbuffet avoinna",
            ],
        )
    )
