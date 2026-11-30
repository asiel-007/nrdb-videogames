from connect import connect_cassandra, connect_dgraph, connect_mongo
from Cassandra import queries as cq
from mongo import queries as mq
import dgraph.dgraph_queries as dgq
import json


def print_rows(rows):
    # imprime los resultados como una tabla sencilla
    if not rows:
        print("no hay resultados\n")
        return
    columns = rows[0]._fields
    print(" | ".join(columns))
    print("-" * 80)
    for row in rows:
        print(" | ".join(str(value) for value in row))
    print(f"\n{len(rows)} filas\n")


def ask(text, default):
    # pide un valor y si se deja vacio usa el de ejemplo
    value = input(f"{text} [{default}]: ").strip()
    return value or default


def cassandra_menu(session):
    if session is None:
        print("no hay conexion con cassandra")
        return

    # valores de ejemplo que si existen en la base, para no tener que adivinar
    sample = cq.sample_values(session) or {
        "user_id": "u_0001", "game_id": "g_0001", "platform": "PC",
        "date": "2026-10-15", "month": "2026-10",
    }

    while True:
        try:
            op = int(input("""Select a query:
        1. Last 20 game sessions of a user
        2. User sessions within a date range
        3. User session history for a specific game
        4. Daily playtime of a user during a month
        5. Last 100 sessions of a game on a specific date
        6. Last 30 achievements unlocked by a user
        7. Last 25 sessions of a user on a specific platform
        8. Hourly activity of a game on a specific day
        9. Return\n"""))
        except ValueError:
            print("Invalid option")
            continue

        try:
            if op == 1:
                user_id = ask("user_id", sample["user_id"])
                print_rows(cq.last_sessions(session, user_id))
            elif op == 2:
                user_id = ask("user_id", sample["user_id"])
                start = ask("start date (YYYY-MM-DD)", "2026-09-01")
                end = ask("end date (YYYY-MM-DD)", "2026-09-30")
                print_rows(cq.sessions_in_range(session, user_id, start, end))
            elif op == 3:
                user_id = ask("user_id", sample["user_id"])
                game_id = ask("game_id", sample["game_id"])
                print_rows(cq.sessions_by_game(session, user_id, game_id))
            elif op == 4:
                user_id = ask("user_id", sample["user_id"])
                month = ask("month (YYYY-MM)", sample["month"])
                print_rows(cq.playtime_by_day(session, user_id, month))
            elif op == 5:
                game_id = ask("game_id", sample["game_id"])
                date = ask("date (YYYY-MM-DD)", sample["date"])
                print_rows(cq.game_sessions_on_date(session, game_id, date))
            elif op == 6:
                user_id = ask("user_id", sample["user_id"])
                print_rows(cq.last_achievements(session, user_id))
            elif op == 7:
                user_id = ask("user_id", sample["user_id"])
                platform = ask("platform", sample["platform"])
                print_rows(cq.sessions_by_platform(session, user_id, platform))
            elif op == 8:
                game_id = ask("game_id", sample["game_id"])
                date = ask("date (YYYY-MM-DD)", sample["date"])
                print_rows(cq.activity_by_hour(session, game_id, date))
            elif op == 9:
                break
            else:
                print("Invalid option")
        except ValueError:
            # pasa cuando la fecha no tiene el formato correcto
            print("formato de fecha incorrecto\n")


def print_docs(docs):
    # imprime los documentos de mongodb como tabla sencilla
    if not docs:
        print("no hay resultados\n")
        return
    columns = []
    for doc in docs:
        for key in doc:
            if key not in columns:
                columns.append(key)
    print(" | ".join(columns))
    print("-" * 80)
    for doc in docs:
        cells = []
        for key in columns:
            text = str(doc.get(key, ""))
            cells.append(text if len(text) <= 40 else text[:37] + "...")
        print(" | ".join(cells))
    print(f"\n{len(docs)} resultados\n")


def mongo_menu(db):
    if db is None:
        print("no hay conexion con mongodb")
        return

    while True:
        try:
            op = int(input("""Select a query:
        1. Full details of a videogame
        2. Top 20 games by genre and platform
        3. Search games by title
        4. Releases in a period by age rating
        5. Online multiplayer games in Spanish for a platform
        6. Catalog statistics by genre
        7. Price statistics by platform
        8. Top rated developers
        9. Return\n"""))
        except ValueError:
            print("Invalid option")
            continue

        try:
            if op == 1:
                game_id = ask("game_id", "g_0001")
                print_docs(mq.game_by_id(db, game_id))
            elif op == 2:
                genre = ask("genre", "Role-Playing")
                platform = ask("platform", "PS3")
                print_docs(mq.top_by_genre_platform(db, genre, platform))
            elif op == 3:
                text = ask("title text", "star")
                print_docs(mq.search_by_title(db, text))
            elif op == 4:
                year_from = ask("from year", "2008")
                year_to = ask("to year", "2012")
                ratings = ask("age ratings (separated by comma)", "E,E10+")
                print_docs(mq.releases_by_period(db, year_from, year_to, ratings))
            elif op == 5:
                platform = ask("platform", "PS3")
                print_docs(mq.multiplayer_spanish(db, platform))
            elif op == 6:
                print_docs(mq.genre_stats(db))
            elif op == 7:
                year_from = ask("from year", "2010")
                print_docs(mq.prices_by_platform(db, year_from))
            elif op == 8:
                print_docs(mq.top_developers(db))
            elif op == 9:
                break
            else:
                print("Invalid option")
        except ValueError:
            # pasa cuando el año no es un numero
            print("valor incorrecto\n")


def dgraph_menu(client):
    while True:
        op = int(input("""Select a query:
        1. Games liked by people I follow
        2. Similar games
        3. Recommendations by favorite genre
        4. Follow suggestions
        5. Who played this also played
        6. Genres played by friends but not by me
        7. More games from liked developers
        8. People I follow and play this game
        9. Return\n"""))
        if op == 1:
            print("Games liked by people I follow")
            user_id = input("Type user id: ")
            res = dgq.query1(client, user_id=user_id)
            print(json.dumps(res, indent=2))
        elif op == 2:
            print("Similar games")
            game_id = input("Type game id: ")
            res = dgq.query2(client, game_id=game_id)
            print(json.dumps(res, indent=2))
        elif op == 3:
            print("Recommendations by favorite genre")
            user_id = input("Type user id: ")
            res = dgq.query3(client, user_id=user_id)
            print(json.dumps(res, indent=2))
        elif op == 4:
            print("Follow suggestions")
            user_id = input("Type user id: ")
            res = dgq.query4(client, user_id=user_id)
            print(json.dumps(res, indent=2))
        elif op == 5:
            print("Who played this also played")
            game_id = input("Type game id: ")
            res = dgq.query5(client, game_id=game_id)
            print(json.dumps(res, indent=2))
        elif op == 6:
            print("Genres played by friends but not by me")
            user_id = input("Type user id: ")
            res = dgq.query6(client, user_id=user_id)
            print(json.dumps(res, indent=2))
        elif op == 7:
            print("More games from liked developers")
            user_id = input("Type user_id: ")
            res = dgq.query7(client, user_id=user_id)
            print(json.dumps(res, indent=2))
        elif op == 8:
            print("People i follow and play this game")
            user_id = input("Type user id: ")
            game_id = input("Type game id: ")
            res = dgq.query8(client, user_id=user_id, game_id=game_id)
            print(json.dumps(res, indent=2))
        elif op == 9:
            break
        else:
            print("Invalid option")


def main():
    cassandra_session = None
    try:
        dgraph_client = connect_dgraph()
    except Exception as e:
        print(f"Error connecting to Dgraph: {e}")
    # try:
    #     cassandra_session = connect_cassandra()
    # except Exception as e:
    #     print(f"Error connecting to Cassandra: {e}")
    mongo_db = None
    try:
        mongo_db = connect_mongo()
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
    while True:
        op = int(input("""Select :
        1. Sessions, activity and achievements
        2. Detailed videogame catalog
        3. Videogame recommendation
        4. Exit\n"""))
        if op == 1:
            cassandra_menu(cassandra_session)
        elif op == 2:
            mongo_menu(mongo_db)
        elif op == 3:
            dgraph_menu(client=dgraph_client)
        elif op == 4:
            break


if __name__ == "__main__":
    main()
