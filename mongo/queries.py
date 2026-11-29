from datetime import datetime

# consultas de mongodb, una funcion por requerimiento.
# todas reciben la base de datos (db) y regresan una lista de diccionarios.
# todas consultan la coleccion games, que ya trae todo embebido, asi que no hay joins.


def year_start(year):
    # primer instante del año, para filtrar rangos sobre release_date
    return datetime(int(year), 1, 1)


# req 1: ficha completa de un videojuego
# usa el indice unico game_id
def game_by_id(db, game_id):
    doc = db.games.find_one({"game_id": game_id}, {"_id": 0})
    return [doc] if doc else []


# req 2: 20 juegos mejor calificados de un genero en una plataforma
# usa el indice (genres, average_rating), que ya trae el orden
def top_by_genre_platform(db, genre, platform):
    return list(
        db.games.find(
            {"genres": genre, "platforms.name": platform},
            {"_id": 0, "game_id": 1, "title": 1, "release_date": 1, "average_rating": 1},
        )
        .sort("average_rating", -1)
        .limit(20)
    )


# req 3: busqueda de juegos por titulo, sin importar mayusculas
# usa el indice de texto sobre title
def search_by_title(db, text):
    docs = list(
        db.games.find(
            {"$text": {"$search": text}},
            {"_id": 0, "game_id": 1, "title": 1, "cover_url": 1, "release_date": 1, "platforms.name": 1},
        )
        .sort("title", 1)
        .limit(30)
    )
    # de platforms solo se piden los nombres
    for doc in docs:
        doc["platforms"] = [p["name"] for p in doc.get("platforms", [])]
    return docs


# req 4: lanzamientos entre dos años con alguna de las clasificaciones elegidas
# usa el indice (age_rating, release_date)
def releases_by_period(db, year_from, year_to, age_ratings):
    ratings = [r.strip() for r in age_ratings.split(",") if r.strip()]
    return list(
        db.games.find(
            {
                "age_rating": {"$in": ratings},
                "release_date": {"$gte": year_start(year_from), "$lt": year_start(int(year_to) + 1)},
            },
            {"_id": 0, "game_id": 1, "title": 1, "release_date": 1, "age_rating": 1, "genres": 1},
        ).sort("release_date", -1)
    )


# req 5: juegos con modo multijugador en linea, en español, para una plataforma
# usa el indice platforms.name y luego revisa modos e idiomas en esos documentos
def multiplayer_spanish(db, platform):
    return list(
        db.games.find(
            {"platforms.name": platform, "game_modes": "online_multiplayer", "languages": "es"},
            {"_id": 0, "game_id": 1, "title": 1, "platforms": 1, "game_modes": 1, "languages": 1, "average_rating": 1},
        ).sort("average_rating", -1)
    )


# req 6: estadisticas por genero (total de juegos y calificacion promedio)
# un juego puede tener varios generos, por eso primero se separan con $unwind
def genre_stats(db):
    pipeline = [
        {"$unwind": "$genres"},
        {"$group": {
            "_id": "$genres",
            "total_games": {"$sum": 1},
            "avg_rating": {"$avg": "$average_rating"}}},
        {"$project": {
            "_id": 0,
            "genre": "$_id",
            "total_games": 1,
            "avg_rating": {"$round": ["$avg_rating", 2]}}},
        {"$sort": {"total_games": -1}},
    ]
    return list(db.games.aggregate(pipeline))


# req 7: precio promedio, minimo y maximo por plataforma, desde un año
# el $match va primero para usar el indice release_date antes del $unwind
def prices_by_platform(db, year_from):
    pipeline = [
        {"$match": {"release_date": {"$gte": year_start(year_from)}}},
        {"$unwind": "$platforms"},
        {"$group": {
            "_id": "$platforms.name",
            "total_games": {"$sum": 1},
            "avg_price": {"$avg": "$platforms.price"},
            "min_price": {"$min": "$platforms.price"},
            "max_price": {"$max": "$platforms.price"}}},
        {"$project": {
            "_id": 0,
            "platform": "$_id",
            "total_games": 1,
            "avg_price": {"$round": ["$avg_price", 2]},
            "min_price": 1,
            "max_price": 1}},
        {"$sort": {"avg_price": -1}},
    ]
    return list(db.games.aggregate(pipeline))


# req 8: 10 desarrolladoras mejor calificadas con al menos 5 juegos
# el $match va despues del $group porque total_games apenas existe ya agrupado
def top_developers(db):
    pipeline = [
        {"$group": {
            "_id": "$developer",
            "total_games": {"$sum": 1},
            "avg_rating": {"$avg": "$average_rating"}}},
        {"$match": {"total_games": {"$gte": 5}}},
        {"$sort": {"avg_rating": -1}},
        {"$limit": 10},
        {"$project": {
            "_id": 0,
            "developer": "$_id",
            "total_games": 1,
            "avg_rating": {"$round": ["$avg_rating", 2]}}},
    ]
    return list(db.games.aggregate(pipeline))
