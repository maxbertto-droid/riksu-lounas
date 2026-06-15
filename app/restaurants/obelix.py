from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Obelix Riihimäki',
            url='https://www.obelixriihimaki.fi/viikon-lounaslista/',
            fallback_url='https://www.lounaat.info/lounas/obelix-riihimaki/riihimaki',
            fallback_price=None,
            static_note=None,
            google_rating=4.3,
            google_review_count=743,
        )
    )
