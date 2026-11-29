"""
indices de la coleccion games (base game_catalog).
hay uno por cada patron de acceso de las consultas.
create_index no hace nada si el indice ya existe, asi que se puede correr varias veces.
"""

INDEXES = [
    # (llaves, opciones, requerimiento)
    ([("game_id", 1)], {"unique": True}, "req 1"),
    ([("genres", 1), ("average_rating", -1)], {}, "req 2"),
    ([("title", "text")], {}, "req 3"),
    ([("age_rating", 1), ("release_date", -1)], {}, "req 4"),
    ([("platforms.name", 1)], {}, "req 5"),
    ([("release_date", -1)], {}, "req 7"),
]


def create_indexes(db):
    for keys, options, req in INDEXES:
        name = db.games.create_index(keys, **options)
        print(f"indice {name} ({req})")
