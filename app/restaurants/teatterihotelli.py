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
        )
    )
