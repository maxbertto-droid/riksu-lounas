from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Papa’s Smokery BBQ',
            url='https://www.papassmokery.fi/kopio-uutisia/',
            fallback_url='https://www.papassmokery.fi/kopio-uutisia/',
            fallback_price=None,
            static_note=None,
            google_rating=4.2,
            google_review_count=340,
        )
    )
