from app.restaurants import (
    abc,
    estela,
    fasetti,
    jiang_nan,
    la_fresco,
    little_india,
    midori,
    obelix,
    pancho_villa,
    papas_smokery,
    prisma_buffa,
    riihitahti,
    rukola,
    sali,
    teatterihotelli,
    ullan_pakari,
)


def get_all_parsers():
    return [
        rukola.get_parser(),
        estela.get_parser(),
        sali.get_parser(),
        obelix.get_parser(),
        papas_smokery.get_parser(),
        prisma_buffa.get_parser(),
        teatterihotelli.get_parser(),
        pancho_villa.get_parser(),
        little_india.get_parser(),
        abc.get_parser(),
        midori.get_parser(),
        jiang_nan.get_parser(),
        fasetti.get_parser(),
        riihitahti.get_parser(),
        la_fresco.get_parser(),
        ullan_pakari.get_parser(),
    ]
