from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Pancho Villa',
            url='https://panchovilla.fi/ravintolat/riihimaki/',
            fallback_url='https://panchovilla.fi/ravintolat/riihimaki/',
            fallback_price=None,
            static_note=None,
            google_rating=5.0,
            google_review_count=1,
        )
    )
