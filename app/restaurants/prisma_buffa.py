from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name='Pizza & Buffa Prisma Riihimäki',
            url='https://www.raflaamo.fi/fi/ravintola/riihimaki/pizza-buffa-prisma-riihimaki/menu/lounas',
            fallback_url='https://www.raflaamo.fi/fi/ravintola/riihimaki/pizza-buffa-prisma-riihimaki/menu/lounas',
            fallback_price=None,
            static_note='Buffet-lounas löytyy ravintolan omalta Raflaamo-sivulta, jos sivu julkaisee sen koneellisesti luettavassa muodossa.',
            google_rating=3.6,
            google_review_count=385,
        )
    )
