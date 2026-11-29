from pydgraph import DgraphClient
import os
import json
from dgraph.dgraph_schema import create_schema, insert_data, insert_edges


JSON_GAMES = "games.json"
JSON_USERS = "users.json"
JSON_FOLLOWS = "follows.json"
JSON_PLAYED = "played.json"
JSON_SIMILAR = "similar.json"

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def load_file(path: str):
    with open(os.path.join(DATA_DIR, path), encoding="utf-8") as f:
        data = json.load(f)
    return data


def populate_dgraph(client: DgraphClient) -> None:
    # crear schema
    create_schema(client=client)
    # Insertar nodos
    games = load_file(JSON_GAMES)
    games_cols = ["game_id", "title", "release_year",
                  "average_rating", "total_players"]
    genre_names = set()
    dev_names = set()
    for i, g in enumerate(games):
        games[i] = {key: g[key] for key in games_cols}
        games[i]["uid"] = f"_:game_{i}"
        for genre in g["genres"]:
            genre_names.add(genre)
        dev_names.add(g["developer"])
    games_uids = insert_data(client=client, data=games,
                             id_key="game_id")
    genres = [{"uid": f"_:ge_{i}",
               "genre_name": g,
               "genre_id": f"ge_{i}"}
              for i, g in enumerate(genre_names, start=1)]

    genres_uids = insert_data(client=client, data=genres,
                              id_key="genre_name")
    devs = [{"uid": f"_:d_{i}",
             "dev_name": d,
             "dev_id": f"d_{i}"}
            for i, d in enumerate(dev_names, start=1)]
    devs_uids = insert_data(client=client, data=devs,
                            id_key="dev_name")
    users = load_file(JSON_USERS)
    users_cols = ["user_id", "username", "uid"]
    favorite_genres_edges = []
    for i, u in enumerate(users):
        users[i]["uid"] = f"_:user_{i}"
        for genre in u["favorite_genres"]:
            favorite_genres_edges.append({
                "user_id": u["user_id"],
                "genre_id": genres_uids[genre]
            })
        users[i] = {key: u[key] for key in users_cols}
    users_uids = insert_data(client=client, data=users,
                             id_key="user_id")
    # Insertar aristas
    for fge in favorite_genres_edges:
        fge["user_id"] = users_uids[fge["user_id"]]
    print(favorite_genres_edges)
    insert_edges(client=client, edges=favorite_genres_edges,
                 from_key="user_id", to_key="genre_id", pred="favorite_genres")
    follows = load_file(JSON_FOLLOWS)
    follows_edges = [{
        "follower": users_uids[f["follower"]],
        "follows": users_uids[f["followed"]]
    } for f in follows]
    insert_edges(client=client, edges=follows_edges,
                 from_key="follower", to_key="follows", pred="follows")
    # Mapear cada juego con su developer y genre
    games = load_file(JSON_GAMES)
    genre_edges = []
    dev_edges = []
    for g in games:
        for genre in g["genres"]:
            genre_edges.append({"game_id": games_uids[g["game_id"]],
                                "genre_id": genres_uids[genre]})
        dev_edges.append({"game_id": games_uids[g["game_id"]],
                          "dev_id": devs_uids[g["developer"]]})

    insert_edges(client=client, edges=dev_edges,
                 from_key="game_id", to_key="dev_id", pred="developed_by")
    insert_edges(client=client, edges=genre_edges, from_key="game_id",
                 to_key="genre_id", pred="belongs_to_genre")
    played = load_file(JSON_PLAYED)
    played_edges = [{
        "user_id": users_uids[p["user_id"]],
        "g_id": games_uids[p["game_id"]],
        "rating": int(p["rating"]),
        "favorite": bool(p["favorite"]),
    } for p in played]
    insert_edges(client=client, edges=played_edges,
                 from_key="user_id", to_key="g_id",
                 facets=["favorite", "rating"], pred="played")
    # Crear relaciones simetricas de SIMILAR_TO para insertar
    similar = load_file(JSON_SIMILAR)
    similar_edges = []
    for s in similar:
        src = games_uids[s["game_id"]]
        dest = games_uids[s["similar_id"]]
        similar_edges.append({"game_id": src, "similar_id": dest})
        similar_edges.append({"game_id": dest, "similar_id": src})
    insert_edges(client=client, edges=similar_edges,
                 from_key="game_id", to_key="similar_id", pred="similar_to")
