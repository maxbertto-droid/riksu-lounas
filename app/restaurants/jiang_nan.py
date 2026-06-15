from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Jiang Nan Ravintola',
            url='https://ravintola-jiang-nan.webnode.fi/lounas/',
            fallback_url='https://www.lounaat.info/lounas/jiang-nan-teppanyaki-ravintola/riihimaki',
            fallback_price='Buffet noin 12,90 €',
            static_note=None,
            google_rating=4.7,
            google_review_count=82,
        )
    )
