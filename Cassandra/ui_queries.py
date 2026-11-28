"""
consultas de cassandra para la interfaz grafica.

cada consulta es un diccionario con:
    title        nombre que se ve en la lista
    description  explicacion corta (tabla, llaves, etc.)
    params       lista de (nombre, valor de ejemplo)
    run          funcion que recibe la conexion y los parametros en el mismo orden
"""

from Cassandra import queries as cq

NAME = "Cassandra"
SUBTITLE = "Historial de actividad"

QUERIES = [
    {
        "title": "Últimas 20 sesiones de un usuario",
        "description": "Tabla sessions_by_user · PK user_id · CK session_start DESC · LIMIT 20",
        "params": [("user_id", "u_0001")],
        "run": cq.last_sessions,
    },
    {
        "title": "Sesiones de un usuario entre dos fechas",
        "description": "Tabla sessions_by_user · rango sobre la clustering key session_start",
        "params": [("user_id", "u_0001"), ("fecha inicio (YYYY-MM-DD)", "2026-09-01"), ("fecha fin (YYYY-MM-DD)", "2026-09-30")],
        "run": cq.sessions_in_range,
    },
    {
        "title": "Historial de un usuario con un juego",
        "description": "Tabla sessions_by_user_game · PK (user_id, game_id) · CK session_start DESC",
        "params": [("user_id", "u_0001"), ("game_id", "g_0001")],
        "run": cq.sessions_by_game,
    },
    {
        "title": "Minutos jugados por día en un mes",
        "description": "Tabla playtime_by_user_day · PK (user_id, month) · totales precalculados",
        "params": [("user_id", "u_0001"), ("mes (YYYY-MM)", "2026-10")],
        "run": cq.playtime_by_day,
    },
    {
        "title": "Últimas 100 sesiones de un juego en un día",
        "description": "Tabla sessions_by_game_day · PK (game_id, play_date) · CK session_start DESC, user_id",
        "params": [("game_id", "g_0001"), ("fecha (YYYY-MM-DD)", "2026-10-15")],
        "run": cq.game_sessions_on_date,
    },
    {
        "title": "Últimos 30 logros de un usuario",
        "description": "Tabla achievements_by_user · PK user_id · CK unlocked_at DESC, achievement_id",
        "params": [("user_id", "u_0001")],
        "run": cq.last_achievements,
    },
    {
        "title": "Últimas 25 sesiones en una plataforma",
        "description": "Tabla sessions_by_user_platform · PK (user_id, platform) · CK session_start DESC",
        "params": [("user_id", "u_0001"), ("platform", "PC")],
        "run": cq.sessions_by_platform,
    },
    {
        "title": "Actividad por hora de un juego en un día",
        "description": "Tabla activity_by_game_hour · PK (game_id, play_date) · CK hour ASC · precalculado",
        "params": [("game_id", "g_0001"), ("fecha (YYYY-MM-DD)", "2026-10-15")],
        "run": cq.activity_by_hour,
    },
]


def sample_values(conn):
    # valores que si existen en la base, para que las consultas siempre traigan algo
    sample = cq.sample_values(conn)
    if sample is None:
        return {}
    return {
        "user_id": sample["user_id"],
        "game_id": sample["game_id"],
        "platform": sample["platform"],
        "fecha (YYYY-MM-DD)": sample["date"],
        "mes (YYYY-MM)": sample["month"],
    }
