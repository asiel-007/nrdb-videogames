from pydgraph import DgraphClient
import json


def query1(client: DgraphClient, user_id: str):
    """
    Juegos que le gustan a las personas que sigo
    Obtener los 3 juegos más populares que las personas
    que sigo marcaron como favoritos
    """
    query = """
    query followed_liked($u_id: string) {
      var(func: eq(user_id, $u_id)) {
        followed as follows { uid }
        my_played as played { uid }
      }
      # Encontrar los juegos que marcaron como favoritos y el usuario
      # no ha jugado
      result(func: uid(followed)) @filter(NOT uid(my_played)) {
        username
        played(orderdesc: total_players, first: 3) @facets(eq(favorite, true)) {
          game_id
          title
          total_players
        }
      }
    }
    """
    try:
        res = client.txn(read_only=True).query(query=query,
                                               variables={'$u_id': user_id})
        return json.loads(res.json)["result"]
    except Exception as e:
        print(f'Error al obtener "Juegos que les gustan a las personas que sigo": {e}')
    pass


def query2(client: DgraphClient, game_id: str):
    """
    Judeojuegosegos similares a uno dado
    Obtener los videojuegos que son similares a otro siguiendo
    las relaciones de similitud hasta dos niveles
    """
    query = """
    query similar_games($g_id: string) {
        # obtener uid del juego
        var(func: eq(game_id, $g_id)) {
            game as uid
        }
        # obtener vecinos directos
        var (func: uid(game)) {
            similar_to @filter (NOT uid(game)) { g1 as uid }
        }
        # obtener similares a los vecinos filtrando los directos
        # y el juego raíz
        result (func: uid(g1)) {
            game_id
            title
            similar_to @filter (NOT uid(g1, g2, game)) {
                g2 as uid
                game_id
                title
            }
        }
    }
    """
    try:
        res = client.txn(read_only=True).query(query=query,
                                               variables={"$g_id": game_id})
        json_res = json.loads(res.json)
        # Obtener valores únicos y asignar distancias
        similar = []
        seen = set()
        for n1 in json_res["result"]:
            if n1["game_id"] not in seen:
                seen.add(n1["game_id"])
                item = {
                    "game_id": n1["game_id"],
                    "title": n1["title"],
                    "distance": 1
                }
                similar.append(item)
        for n1 in json_res["result"]:
            for n2 in n1["similar_to"]:
                if n2["game_id"] not in seen:
                    seen.add(n2["game_id"])
                    item = {
                        "game_id": n2["game_id"],
                        "title": n2["title"],
                        "distance": 2
                    }
                    similar.append(item)
        return similar
    except Exception as e:
        print(f'Error al obtener "": {e}')


def query3(client: DgraphClient, user_id: str):
    """
    Identificar los 3 géneros más jugados por el usuario
    y recomendar hasta 15 videojuegos de estos géneros,
    ordenados por total_players
    """
    query = """
    query games_from_favorite_genres($u_id: string) {
        # Generos y videojuegos jugados
        var(func: eq(user_id, $u_id)) {
            played { j as uid }
        }
        var(func: eq(user_id, $u_id)) {
            my_played as played { uid }
        }
        # Contar videojuegos por genero
        var(func: uid(j)) @groupby(belongs_to_genre) {
            c as count(uid)
        }
        # Obtener los 3 mas jugados
        var(func: uid(c), orderdesc: val(c), first: 3) {
            top_genre as uid
        }
        # Obtener videojuegos no jugados de esos generos
        result(func: uid(top_genre)) {
            genre_name
            ~belongs_to_genre (first: 5, orderdesc: total_players)
            @filter(NOT uid(my_played)){
                game_id
                title
                total_players
            }
        }
    }
    """
    try:
        res = client.txn(read_only=True).query(query=query,
                                               variables={"$u_id": user_id})
        json_res = json.loads(res.json)
        games = []
        # Aplanar el arreglo y ordenar por total_players
        for group in json_res["result"]:
            genre = group["genre_name"]
            for g in group.get("~belongs_to_genre", []) or []:
                games.append({
                    "genre": genre,
                    "game_id": g["game_id"],
                    "title": g["title"],
                    "total_players": g["total_players"],
                })
        games.sort(key=lambda x: x["total_players"], reverse=True)
        return games
    except Exception as e:
        print(f'Error al obtener "": {e}')


def query4(client: DgraphClient, user_id: str):
    """
    Obtener usuarios seguidos por usuarios que sigo
    con los que comparto al menos 3 videojuegos jugados
    """
    query = """
    query follow_suggestion($u_id: string) {
        var(func: eq(user_id, $u_id)) { me as uid }
        var(func: uid(me)) {
            my_played as played { uid }
            followed as follows @filter(NOT uid(me)) { uid }
        }
        # obtener usuarios seguidos por seguidores que no son el usuario raiz
        # u otro en el primer nivel de la relacion
        var(func: uid(followed)) {
            fs as follows @filter(NOT uid(me, followed)) { uid }
        }
        result(func: uid(fs)) {
            user_id
            username
            shared_games: count(played @filter(uid(my_played)))
        }
    }
    """
    try:
        res = client.txn(read_only=True).query(query=query,
                                               variables={"$u_id": user_id})
        res_json = json.loads(res.json)
        # Filtrar los que tengan al menos 3 videojuegos compartidos y ordenar
        users = list(filter(lambda x: x["shared_games"] >= 3, res_json["result"]))
        users.sort(key=lambda x: x["shared_games"], reverse=True)
        return users
    except Exception as e:
        print(f'Error al obtener "": {e}')


def query5(client: DgraphClient, game_id: str):
    """
    Obtener videojuegos que fueron jugados por otros
    usuarios que jugaron un videojuego específico
    """
    query = """
    query also_played($g_id: string) {
      var(func: eq(game_id, $g_id)) {
        played_by as ~played {
          uid
        }
      }
      var(func: uid(played_by)) {
        others_played as played {
          uid
        }
      }
      result(func: uid(others_played)) {
        game_id
        title
        common_players: count(~played @filter(uid(played_by)))
      }
    }15
    """
    try:
        res = client.txn(read_only=True).query(query=query,
                                               variables={"$g_id": game_id})
        games = json.loads(res.json)["result"]
        # Filtrar los que tengan common_players y ordenar
        games = list(filter(lambda x: x["common_players"] >= 0, games))
        games.sort(key=lambda x: x["common_players"], reverse=True)
        lim = min(11, len(games) + 1)
        return games[0:lim]
    except Exception as e:
        print(f'Error al obtener "": {e}')


def query6(client: DgraphClient, user_id: str):
    """
    Obtener recomendaciones de videojuegos de generos
    no jugados ordenados la cantidad de usuarios seguidos
    que lo juegan
    """
    query = """
    query unplayed_genres($u_id: string) {
        # obtener ids de generos no jugados
        var(func: eq(user_id, $u_id)) {
            played {
                my_played as uid
                played_genres as belongs_to_genre { uid }
            }
            followed as follows { uid }
        }
        # obtener videojuegos de generos favoritos de amigos
        result(func: uid(followed)) {
            favorite_genres @filter(NOT uid(played_genres)) {
                genre_name
                ~belongs_to_genre (orderdesc: total_players, first: 1)
                @filter(NOT uid(my_played)){
                   game_id
                   title
                   total_players
                   average_rating
                   friends_count: count(~played @filter(uid(followed)))
                }
            }
        }
    }
    """
    try:
        res = client.txn(read_only=True).query(query=query,
                                               variables={"$u_id": user_id})
        res_json = json.loads(res.json)
        # Aplanar arreglo
        games = []
        for item in res_json["result"]:
            for genre in item.get("favorite_genres", []) or []:
                genre_name = genre["genre_name"]
                for g in genre.get("~belongs_to_genre", []) or []:
                    games.append({
                        "genre_name": genre_name,
                        "game_id": g["game_id"],
                        "title": g["title"],
                        "total_players": g["total_players"],
                        "average_rating": g["average_rating"],
                        "friends_count": g.get("friends_count", 0),
                    })
        games.sort(key=lambda x: x["friends_count"], reverse=True)
        return games
    except Exception as e:
        print(f'Error al obtener "": {e}')


def query7(client: DgraphClient, user_id: str):
    """
    Recomendar videojuegos de los desarrolladores
    de los videojuegos que el usuario calificó con 5 estrellas
    """
    query = """
    query liked_devs($u_id: string) {
        # Obtener juegos jugados por el usuario
        var (func: eq(user_id, $u_id)) {
            my_played as played { uid }
        }
        var (func: eq(user_id, $u_id)) {
            liked as played @facets(ge(rating, 4)) {
                uid
            }
        }
        var (func: uid(liked)) {
            dev as developed_by { uid }
        }
        result(func: uid(dev)) {
            dev_name
            games: ~developed_by @filter(NOT uid(my_played)){
                game_id
                title
                release_year
            }
        }
    }
    """
    try:
        res = client.txn(read_only=True).query(query=query,
                                               variables={"$u_id": user_id})
        # Eliminar los desarrolladores de los que no se encontraron juegos
        # sin jugar
        res_json = json.loads(res.json)
        devs = [dev for dev in res_json["result"] if "games" in dev]
        return devs
    except Exception as e:
        print(f'Error al obtener "": {e}')


def query8(client: DgraphClient, user_id: str, game_id: str):
    """
    Buscar a las personas que sigo y que juegan un videojuego
    específico
    """
    query = """
    query coop_candidates($u_id: string, $g_id: string) {
        # Encontrar a todas las personas que sigue el usuario
        var (func: eq(user_id, $u_id)) {
            me as uid
            followed as follows { uid }
        }
        # Obtener los jugadores del juego y filtrar a los seguidos
        # por el usuario, comprobar si la relación es mutua
        result(func: eq(game_id, $g_id)) {
            ~played @filter(uid(followed)) {
                user_id
                username
                mutual: follows @filter(uid(me)) { uid }
            }
        }
    }
    """
    try:
        res = client.txn(read_only=True).query(query=query,
                                               variables={"$u_id": user_id,
                                                          "$g_id": game_id})
        res_json = json.loads(res.json)
        users = []
        # Indicar si los usuarios se siguen mutuamente
        for u in res_json["result"][0]["~played"]:
            u["mutual"] = True if "mutual" in u else False
            users.append(u)
        return users
    except Exception as e:
        print(f'Error al obtener "": {e}')
