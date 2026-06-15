from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Ullan Pakari',
            url='https://www.ullanpakari.fi/',
            fallback_url='https://www.lounaat.info/lounas/ullan-pakari-riihimaki/riihimaki',
            fallback_price=None,
            static_note=None,
            google_rating=4.2,
            google_review_count=3431,
        )
    )
