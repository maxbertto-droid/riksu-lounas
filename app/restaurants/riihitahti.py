from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Riihitähti',
            url='https://riihitahtibistro.fi/',
            fallback_url='https://www.lounaat.info/lounas/riihitahti-bistro/riihimaki',
            fallback_price=None,
            static_note=None,
            google_rating=4.4,
            google_review_count=577,
        )
    )
