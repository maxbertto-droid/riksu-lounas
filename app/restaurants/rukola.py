from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Catering Rukola',
            url='https://www.rukola.net/',
            fallback_url='https://www.lounaat.info/lounas/catering-rukola/riihimaki',
            fallback_price='Lounas 13,50 €',
            static_note=None,
            google_rating=4.4,
            google_review_count=171,
        )
    )
