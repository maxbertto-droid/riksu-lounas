from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name="Papa’s Smokery BBQ",
            url="https://www.papassmokery.fi/kopio-uutisia/",
            fallback_url="https://www.papassmokery.fi/kopio-uutisia/",
            fallback_price=None,
            show_price=False,
            static_note=None,
            google_rating=4.2,
            google_review_count=340,
            exclude_patterns=[
                r"^lounas\s*::\s*papa",
                r"^lounas$",
                r"^lounas arkisin",
                r"^listaruokia saatavilla",
                r"^briskettiä saatavilla",
                r"^lounas sisältää",
                r"^lounaan hinta",
                r"^eläkeläiset ja opiskelijat",
                r"^lapset",
                r"^kesäkuun lounas burgeri",
                r"^rauhallista juhannusta",
                r"^jälkiruoka, kahvi/tee$",
            ],
        )
    )
