from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Little India',
            url='https://www.littleindia.fi/lounas-lista/',
            fallback_url='https://www.lounaat.info/lounas/little-india/riihimaki',
            fallback_price=None,
            static_note=None,
            google_rating=4.1,
            google_review_count=10,
        )
    )
