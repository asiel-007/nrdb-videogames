"""
consultas de dgraph para la interfaz grafica.

usa las funciones de dgraph/dgraph_queries.py (query1 ... query8).
si una todavia no existe, la interfaz muestra que esta pendiente.
la funcion recibe el cliente de dgraph y los parametros en el mismo orden que "params",
y puede regresar una lista de diccionarios o el json que da dgraph.
"""

try:
    import dgraph.dgraph_queries as dgq
except ImportError:
    dgq = None

NAME = "Dgraph"
SUBTITLE = "Recomendaciones"


def use(name):
    # busca la funcion en dgraph_queries.py, si no existe la marca como pendiente
    def run(client, *params):
        func = getattr(dgq, name, None)
        if func is None:
            raise NotImplementedError
        result = func(client, *params)
        # algunas consultas regresan {"result": [...]}
        if isinstance(result, dict) and "result" in result:
            return result["result"]
        return result
    return run


QUERIES = [
    {
        "title": "Juegos que les gustan a las personas que sigo",
        "description": "User -> FOLLOWS -> User -> HAS_PLAYED [favorite] -> Game",
        "params": [("user_id", "u_0001")],
        "run": use("query1"),
    },
    {
        "title": "Juegos similares a uno dado",
        "description": "Game -> SIMILAR_TO -> Game -> SIMILAR_TO -> Game, hasta 2 niveles y en ambos sentidos",
        "params": [("game_id", "g_0001")],
        "run": use("query2"),
    },
    {
        "title": "Recomendaciones por géneros favoritos",
        "description": "User -> HAS_PLAYED -> Game -> BELONGS_TO_GENRE -> Genre <- BELONGS_TO_GENRE <- Game",
        "params": [("user_id", "u_0001")],
        "run": use("query3"),
    },
    {
        "title": "Sugerencia de personas para seguir",
        "description": "User -> FOLLOWS -> User -> FOLLOWS -> User + juegos en común",
        "params": [("user_id", "u_0001")],
        "run": use("query4"),
    },
    {
        "title": "Quienes jugaron esto también jugaron",
        "description": "Game <- HAS_PLAYED <- User -> HAS_PLAYED -> Game",
        "params": [("game_id", "g_0001")],
        "run": use("query5"),
    },
    {
        "title": "Géneros no jugados respaldados por amigos",
        "description": "User -> FOLLOWS -> User -> HAS_PLAYED -> Game -> BELONGS_TO_GENRE -> Genre",
        "params": [("user_id", "u_0001")],
        "run": use("query6"),
    },
    {
        "title": "Más juegos de desarrolladores que me gustan",
        "description": "User -> HAS_PLAYED [rating >= 4] -> Game -> DEVELOPED_BY -> Developer <- Game",
        "params": [("user_id", "u_0001")],
        "run": use("query7"),
    },
    {
        "title": "Personas que sigo y juegan un juego",
        "description": "User -> FOLLOWS -> User -> HAS_PLAYED -> Game",
        "params": [("user_id", "u_0001"), ("game_id", "g_0001")],
        "run": use("query8"),
    },
]
