"""
consultas de mongodb para la interfaz grafica.

para conectar una consulta solo hay que cambiar "run" por la funcion real.
la funcion recibe la base de datos (db) y los parametros en el mismo orden que "params",
y debe regresar una lista de documentos (diccionarios). por ejemplo:

    def top_por_genero(db, genre, platform):
        return list(db.games.find(...).sort(...).limit(20))

y luego en la consulta:  "run": top_por_genero
"""

NAME = "MongoDB"
SUBTITLE = "Catálogo de videojuegos"


def pending(*args):
    # se usa mientras la consulta no este implementada
    raise NotImplementedError


QUERIES = [
    {
        "title": "Ficha completa de un videojuego",
        "description": "findOne por game_id · índice único game_id",
        "params": [("game_id", "g_0001")],
        "run": pending,
    },
    {
        "title": "Mejores juegos por género y plataforma",
        "description": "find + sort average_rating + limit 20 · índice genres, average_rating",
        "params": [("genre", "Role-Playing"), ("platform", "PS3")],
        "run": pending,
    },
    {
        "title": "Búsqueda de juegos por título",
        "description": "$text sobre title · índice de texto",
        "params": [("texto", "mario")],
        "run": pending,
    },
    {
        "title": "Lanzamientos de un periodo por clasificación",
        "description": "rango en release_date + $in en age_rating · índice age_rating, release_date",
        "params": [("desde (YYYY)", "2008"), ("hasta (YYYY)", "2012"), ("clasificaciones (coma)", "E,E10+")],
        "run": pending,
    },
    {
        "title": "Multijugador en español para una plataforma",
        "description": "filtros sobre arreglos game_modes, languages, platforms.name",
        "params": [("platform", "PS3")],
        "run": pending,
    },
    {
        "title": "Estadísticas del catálogo por género",
        "description": "agregación $unwind → $group → $project → $sort",
        "params": [],
        "run": pending,
    },
    {
        "title": "Precios por plataforma",
        "description": "agregación $match → $unwind → $group → $project → $sort",
        "params": [("desde (YYYY)", "2010")],
        "run": pending,
    },
    {
        "title": "Desarrolladoras mejor calificadas",
        "description": "agregación $group → $match → $sort → $limit → $project",
        "params": [],
        "run": pending,
    },
]
