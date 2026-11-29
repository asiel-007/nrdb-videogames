import json
import os
import random
from datetime import datetime

from faker import Faker

from mongo.indexes import create_indexes

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# generador propio con semilla fija para que los documentos salgan igual cada vez
rng = random.Random(7)
fake = Faker()
fake.seed_instance(7)

LANGUAGES = ["es", "en", "fr", "de", "ja", "it", "pt"]
GAME_MODES = ["single_player", "local_multiplayer", "online_multiplayer"]
PC_OS = ["Windows 7", "Windows 10", "Windows 11"]
PC_CPU = ["Intel Core i3", "Intel Core i5", "Intel Core i7", "AMD Ryzen 5", "AMD Ryzen 7"]
PC_GPU = ["GTX 750 Ti", "GTX 1060", "RTX 2060", "RTX 3060", "RX 580"]


def load_games():
    # usa el archivo que crea generate_data.py, asi coincide con cassandra y dgraph
    with open(os.path.join(DATA_DIR, "games.json"), encoding="utf-8") as f:
        games = json.load(f)
    print(f"usando {len(games)} juegos de data/games.json")
    return games


def platform_names(game):
    platforms = game.get("platforms", [])
    if isinstance(platforms, str):
        platforms = platforms.split("|")
    return [p["name"] if isinstance(p, dict) else p for p in platforms]


def build_document(game, all_genres):
    # genres siempre es arreglo, y a algunos juegos se les agrega un genero secundario
    genres = list(game["genres"])
    if rng.random() < 0.25:
        extra = rng.choice([g for g in all_genres if g not in genres])
        genres.append(extra)

    names = platform_names(game)
    doc = {
        "game_id": game["game_id"],
        "title": game["title"],
        "description": fake.paragraph(nb_sentences=2),
        "developer": game["developer"],
        "publisher": game["publisher"],
        # el dataset solo trae el año, el mes y el dia se eligen al azar
        "release_date": datetime(game["release_year"], rng.randint(1, 12), rng.randint(1, 28)),
        "genres": genres,
        # un precio por plataforma, embebido en el documento
        "platforms": [{"name": n, "price": round(rng.uniform(9.99, 69.99), 2)} for n in names],
        "age_rating": game["age_rating"],
        "languages": rng.sample(LANGUAGES, rng.randint(1, 4)),
        "game_modes": rng.sample(GAME_MODES, rng.randint(1, 3)),
        "average_rating": game["average_rating"],
        "cover_url": f"https://example.com/covers/{game['game_id']}.jpg",
    }
    # solo los juegos de pc llevan requisitos de sistema
    if "PC" in names:
        doc["system_requirements"] = {
            "os": rng.choice(PC_OS),
            "cpu": rng.choice(PC_CPU),
            "gpu": rng.choice(PC_GPU),
            "ram_gb": rng.choice([4, 8, 16]),
            "storage_gb": rng.choice([10, 20, 50, 100]),
        }
    return doc


def populate_mongo(db):
    games = load_games()
    all_genres = sorted({g for game in games for g in game["genres"]})
    documents = [build_document(game, all_genres) for game in games]

    # se borra la coleccion para poder volver a cargar sin duplicar juegos
    db.games.drop()
    db.games.insert_many(documents)
    print(f"{db.games.count_documents({})} documentos en game_catalog.games")
    create_indexes(db)
