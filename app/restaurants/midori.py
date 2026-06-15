from app.restaurants.base import StaticFallbackParser, RestaurantConfig


def get_parser():
    return StaticFallbackParser(
        RestaurantConfig(
            name='Midori',
            url='https://www.facebook.com/RiihimaenRavintolaMidori/',
            fallback_url=None,
            fallback_price='Buffet noin 10 € arkipäivisin',
            static_note='Midorin lounas julkaistaan tyypillisesti sosiaalisen median tai tilausalustojen kautta. Tarkista päivän tarkka sisältö lähdelinkistä.',
            google_rating=4.0,
            google_review_count=232,
        )
    )
