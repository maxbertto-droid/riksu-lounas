from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Estela',
            url='https://www.estela.fi/lounaslista',
            fallback_url='https://www.estela.fi/lounaslista',
            fallback_price=None,
            static_note=None,
            google_rating=4.6,
            google_review_count=39,
        )
    )
