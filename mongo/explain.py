"""
analisis de las consultas de mongodb con explain("executionStats").

se corre desde la carpeta principal del proyecto:
    python -m mongo.explain

para cada consulta muestra el plan con su indice y lo compara contra un recorrido
completo de la coleccion (hint {"$natural": 1}), asi se ve cuantos documentos se
revisan con y sin indice.
"""

from mongo.queries import year_start

NATURAL = {"$natural": 1}

# (nombre, filtro, orden, limite); el req 3 no se compara porque $text exige su indice
FIND_CASES = [
    ("req 1  ficha de un juego", {"game_id": "g_0001"}, None, 0),
    ("req 2  top por genero y plataforma", {"genres": "Role-Playing", "platforms.name": "PS3"}, {"average_rating": -1}, 20),
    ("req 3  busqueda por titulo", {"$text": {"$search": "star"}}, {"title": 1}, 30),
    ("req 4  periodo y clasificacion",
     {"age_rating": {"$in": ["E", "E10+"]}, "release_date": {"$gte": year_start(2008), "$lt": year_start(2013)}},
     {"release_date": -1}, 0),
    ("req 5  multijugador en español", {"platforms.name": "PS3", "game_modes": "online_multiplayer", "languages": "es"},
     {"average_rating": -1}, 0),
]

# el req 7 empieza con un $match, el resto de la agregacion se calcula sobre esos documentos
REQ7_MATCH = [{"$match": {"release_date": {"$gte": year_start(2010)}}}]


def stage_names(plan):
    # recorre el plan de ejecucion y regresa los nombres de sus etapas, de arriba hacia abajo
    plan = plan.get("queryPlan", plan)
    names = [plan.get("stage", "?")]
    if "inputStage" in plan:
        names += stage_names(plan["inputStage"])
    for child in plan.get("inputStages", []):
        names += stage_names(child)
    return names


def find_parts(result):
    # el explain de una agregacion puede traer el plan arriba o dentro de $cursor
    if "stages" in result and "$cursor" in result["stages"][0]:
        result = result["stages"][0]["$cursor"]
    return result["queryPlanner"]["winningPlan"], result.get("executionStats", {})


def summarize(result):
    plan, stats = find_parts(result)
    return {
        "stages": " > ".join(stage_names(plan)),
        "docs_examined": stats.get("totalDocsExamined", "?"),
        "keys_examined": stats.get("totalKeysExamined", "?"),
        "returned": stats.get("nReturned", "?"),
        "ms": stats.get("executionTimeMillis", "?"),
    }


def explain_find(db, filter_, sort, limit, hint=None):
    command = {"find": "games", "filter": filter_}
    if sort:
        command["sort"] = sort
    if limit:
        command["limit"] = limit
    if hint:
        command["hint"] = hint
    return db.command({"explain": command, "verbosity": "executionStats"})


def explain_aggregate(db, pipeline, hint=None):
    command = {"aggregate": "games", "pipeline": pipeline, "cursor": {}}
    if hint:
        command["hint"] = hint
    return db.command({"explain": command, "verbosity": "executionStats"})


def show(label, summary):
    print(f"  {label:<10} {summary['stages']}")
    print(f"             docs examinados: {summary['docs_examined']}  llaves: {summary['keys_examined']}  "
          f"devueltos: {summary['returned']}  ms: {summary['ms']}")


def main():
    from connect import connect_mongo

    db = connect_mongo()
    for name, filter_, sort, limit in FIND_CASES:
        print(name)
        show("con indice", summarize(explain_find(db, filter_, sort, limit)))
        if "$text" not in filter_:
            show("sin indice", summarize(explain_find(db, filter_, sort, limit, hint=NATURAL)))
        print()

    print("req 7  precios por plataforma (solo el $match inicial)")
    show("con indice", summarize(explain_aggregate(db, REQ7_MATCH)))
    show("sin indice", summarize(explain_aggregate(db, REQ7_MATCH, hint=NATURAL)))


if __name__ == "__main__":
    main()
