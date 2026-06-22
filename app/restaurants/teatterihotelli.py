from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Teatterihotelli Riihimäki',
            url='https://teatterihotelli.fi/ravintola/lounaslista/',
            fallback_url='https://www.lounaat.info/lounas/teatterihotelli-riihimaki/riihimaki',
            fallback_price='Lounas 14 €/hlö',
            static_note=None,
            google_rating=4.0,
            google_review_count=294,
            block_stop_patterns=[
                r"^nauti ravintolassamme",
                r"^teatterihotelli\s+riihim[äa]ki$",
                r"^h[äa]meenaukio\s+\d+",
                r"^vastaanotto$",
                r"^yrityspalvelut$",
            ],
            exclude_patterns=[
                r"^ma-pe klo",
                r"^lounaan hinta",
                r"^leip[äa]p[öo]yt[äa]",
                r"^muutokset ruokalistaan",
            ],
        )
    )
