from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name="Catering Rukola",
            url="https://www.rukola.net/",
            fallback_url="https://www.lounaat.info/lounas/catering-rukola/riihimaki",
            fallback_price=None,
            show_price=False,
            static_note=None,
            google_rating=4.4,
            google_review_count=171,
            exclude_patterns=[
                r"rukolan herkulliseen lounaaseen",
                r"runsas salaattipöytä",
                r"kasvisvaihtoehto",
                r"jälkiruoka ja kahvi",
                r"^lounas\s*\d",
                r"^keittolounas\s*\d",
                r"^seniorilounas",
                r"^opiskelijalounas",
                r"^juniorilounas",
                r"gluteeniton.*maidoton.*laktoositon",
                r"g\s*-\s*gluteeniton",
            ],
        )
    )
