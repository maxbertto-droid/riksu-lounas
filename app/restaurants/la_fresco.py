from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='La Fresco',
            url='https://lafresco.fi/lounas/',
            fallback_url='https://lafresco.fi/',
            fallback_price=None,
            static_note='La Frescon lounassivu kertoo lounasajan. Päivän tarkka sisältö ei välttämättä ole automaattisesti luettavissa.',
            google_rating=4.3,
            google_review_count=686,
        )
    )
