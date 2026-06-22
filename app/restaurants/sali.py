from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Lounasravintola Sali',
            url='https://www.lounassali.fi/',
            fallback_url='https://www.lounaat.info/lounas/sali/riihimaki',
            fallback_price=None,
            static_note=None,
            google_rating=4.8,
            google_review_count=27,
            exclude_patterns=[
                r"^joka arkipäivä$",
                r"^rakkaudesta",
                r"^hyv[äa][äa]n ruokaan$",
                r"^vuokra-astiat$",
                r"^astiavuokrauksesta",
                r"^lounasravintola sali$",
                r"^yritystie",
            ],
            block_stop_patterns=[
                r"^joka arkipäivä$",
                r"^rakkaudesta",
                r"^vuokra-astiat$",
                r"^astiavuokrauksesta",
                r"^lounasravintola sali$",
                r"^yritystie",
            ],
        )
    )
