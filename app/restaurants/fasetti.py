from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Fasetti',
            url='https://www.ravintola-fasetti.com/lounas/',
            fallback_url='https://www.lounaat.info/lounas/ravintola-fasetti/riihimaki',
            fallback_price='Lounas 13,50 €',
            static_note=None,
            google_rating=4.3,
            google_review_count=24,
        )
    )
