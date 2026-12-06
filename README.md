# Recomendación de videojuegos
Integrantes del equipo:
- Axel Vázquez - 759603
- Daniel Jiménez - 756045
- Haziel Murillo - 757186

La idea es una plataforma web donde los jugadores pueden explorar un catálogo de videojuegos, ver la ficha de cada juego, revisar su propio historial de juego y recibir recomendaciones de qué jugar después. Dentro de la app el usuario podrá buscar juegos por nombre, género o plataforma, ver algunas estadísticas del catálogo (por ejemplo, qué géneros tienen mejor calificación o cuánto cuestan los juegos en cada consola), consultar cuánto y cuándo ha jugado, y ver qué juegan las personas que sigue.  
MongoDB guarda el catálogo, es decir juegos, géneros, plataformas, precios, idiomas, requisitos y demás metadatos. Cada juego trae información un poco distinta (uno de PC tiene requisitos de sistema, uno de consola no), así que los documentos flexibles nos acomodan muy bien. Dgraph guarda las conexiones, quién sigue a quién, quién jugó o marcó como favorito qué juego, a qué géneros pertenece cada juego, quién lo desarrolló y qué juegos se parecen entre sí, y de estas relaciones salen las recomendaciones. Cassandra guarda el historial de actividad, sesiones de juego, tiempo jugado y logros. Son muchísimos registros que crecen todos los días y que casi siempre se leen por usuario o por juego, ordenados por fecha, que es justo donde Cassandra rinde mejor.

### Instalar dependencias
```
pip install -r requirements.txt
```

### Levantar Cassandra
```
docker run --name cassandra -p 9042:9042 -d cassandra:4.1
```
Cassandra tarda como un minuto en arrancar. Se puede revisar si ya está lista con `docker exec cassandra nodetool status` (debe aparecer `UN`).

### Levantar MongoDB
```
docker run --name mongodb -p 27017:27017 -d mongo:7
```
La conexión usa `mongodb://localhost:27017` y la base `game_catalog` (se pueden cambiar con las variables `MONGO_URI` y `MONGO_DB`).

### Levantar Dgraph
```
docker run --name dgraph -d -p 8080:8080 -p 9080:9080 dgraph/standalone:latest
```

### Generar los datos
Desde la carpeta principal del proyecto:
```
python generate_data.py
```
Lee `data/games.csv` y crea `games.json`, `users.json`, `follows.json`, `played.json` y `similar.json` en `data/`. Usa una semilla fija, así que siempre salen los mismos datos y las tres bases comparten los mismos ids. Los json ya vienen en el repo, así que este paso solo hace falta si se cambia el script.

### Cargar datos
```
python populate.py
```

### Ejecutar la interfaz gráfica
```
python ui.py
```
Se abre una ventana con las tres bases en la barra izquierda. El punto junto a cada base indica si se pudo conectar (verde), si sigue conectando (amarillo) o si falló (rojo). Al elegir una consulta aparecen sus parámetros con un valor de ejemplo, y con el botón ejecutar o con enter se muestran los resultados en una tabla junto con el tiempo que tardó.

En Mac, si sale el error `No module named '_tkinter'`, hay que instalar Tk con `brew install python-tk` (o usar el Python de python.org, que ya lo trae).

### Ejecutar las consultas en consola
También se puede usar el menú de texto:
```
python main.py
```
Se tendrá un menú que permitirá seleccionar a qué base de datos se desa acceder, y después un menú que contiene todas las consultas diseñadas para esa base de datos


## Cassandra
Todo lo de Cassandra está en la carpeta `Cassandra/`:
- `schema.cql`: las 7 tablas del keyspace `game_activity`.
- `schema.py`: crea las tablas leyendo `schema.cql`.
- `populate_cassandra.py`: genera las sesiones y logros y los inserta en todas las tablas.
- `queries.py`: las 8 consultas, una función por requerimiento.

| Opción | Consulta | Tabla | Partition key | Clustering key |
|---|---|---|---|---|
| 1 | Últimas 20 sesiones de un usuario | sessions_by_user | user_id | session_start DESC |
| 2 | Sesiones de un usuario entre dos fechas | sessions_by_user | user_id | session_start DESC |
| 3 | Sesiones de un usuario con un juego | sessions_by_user_game | user_id, game_id | session_start DESC |
| 4 | Minutos jugados por día en un mes | playtime_by_user_day | user_id, month | play_date ASC |
| 5 | Últimas 100 sesiones de un juego en un día | sessions_by_game_day | game_id, play_date | session_start DESC, user_id |
| 6 | Últimos 30 logros de un usuario | achievements_by_user | user_id | unlocked_at DESC, achievement_id |
| 7 | Últimas 25 sesiones en una plataforma | sessions_by_user_platform | user_id, platform | session_start DESC |
| 8 | Actividad por hora de un juego en un día | activity_by_game_hour | game_id, play_date | hour ASC |

Las sesiones se generan a partir de `data/played.json` y `data/games.json`, así coinciden con lo que hay en Dgraph y MongoDB.

Cada sesión se escribe en las 4 tablas de sesiones (desnormalización) y los totales de las tablas 4 y 8 se calculan en el script antes de insertar, porque Cassandra no está pensada para sumar al consultar. Para insertar rápido se usan prepared statements y `execute_concurrent_with_args`, y todas las consultas usan la partition key completa, así que ninguna necesita `ALLOW FILTERING`.

En el menú cada consulta sugiere un valor de ejemplo que sí existe en la base. Basta con presionar Enter para usarlo.


## MongoDB
Todo lo de MongoDB está en la carpeta `mongo/`:
- `populate_mongo.py`: arma los documentos a partir de `data/games.json`, los inserta en la colección `games` y crea los índices.
- `indexes.py`: los 6 índices de la colección.
- `queries.py`: las 8 consultas, una función por requerimiento.
- `explain.py`: compara cada consulta con su índice contra un recorrido completo (`python -m mongo.explain`).

Toda la información del catálogo vive en una sola colección, `games`, con plataformas, precios, géneros, idiomas y modos de juego embebidos, así que ninguna consulta necesita joins. Solo los juegos de PC llevan `system_requirements`.

| Opción | Consulta | Técnica | Índice |
|---|---|---|---|
| 1 | Ficha completa de un videojuego | findOne | `game_id` (único) |
| 2 | Mejores 20 por género y plataforma | find + sort + limit | `genres, average_rating` |
| 3 | Búsqueda de juegos por título | `$text` | `title` (texto) |
| 4 | Lanzamientos de un periodo por clasificación | rango de fechas + `$in` | `age_rating, release_date` |
| 5 | Multijugador en español para una plataforma | filtros sobre arreglos | `platforms.name` |
| 6 | Estadísticas del catálogo por género | agregación | ninguno (recorre todo el catálogo) |
| 7 | Precios por plataforma | agregación | `release_date` |
| 8 | Desarrolladoras mejor calificadas | agregación | ninguno (recorre todo el catálogo) |

En la consulta 7 el `$match` va primero para que use el índice antes del `$unwind`. En la 8 el `$match` va después del `$group` porque `total_games` apenas existe ya agrupado.

La búsqueda por título usa un índice de texto, así que encuentra palabras completas sin importar mayúsculas (por ejemplo `star`), no pedazos de palabra.

## Dgraph
La carpeta `dgraph/` incluye:
- `populate.py`: inserta todos los nodos con sus aristas con los datos de la carpeta `/data`.
- `dgraph_schema.py`: contiene la definición del schema y funciones auxiliares para insertar nodos y aristas.
- `dgraph_queries.py`: contiene la implementación de las 8 consultas.
- `drop_schema.py`: módulo auxiliar para eliminar el schema de la app.
- `ui_queries.py`: hace las consultas funcionales desde la interfaz gráfica.

Se utilizan 4 tipos de nodos (User, Game, Developer, Genre) y 6 tipos de aristas (played, follows, belongs_to_genre, developed_by, similar_to, favorite_genres) para representar todas las relaciones que crean las actividades de los usuarios en la plataforma y hacer recomendaciones basadas en ellas.

|    Opción | Consulta                                                 | Recorrido                                                                                           |   |   |   |
|-----------|----------------------------------------------------------|-----------------------------------------------------------------------------------------------------|---|---|---|
| 1         | Juegos que les gustan a las personas que sigo            | User -> follows -> User ->  played[favorite] -> Game                                                |   |   |   |
| 2         | Juegos similares a uno dado                              | Game -> similar_to -> Game                                                                          |   |   |   |
| 3         |   Recomendaciones por géneros favoritos                  | User -> played -> Game ->  belongs_to_genre -> Genre  <- ~belongs_to_genre -> Game                  |   |   |   |
| 4         | Sugerencias de personas a seguir                         | User -> follows -> User (count played)                                                              |   |   |   |
| 5         |  Quienes jugaron esto también jugaron                    | Game -> ~played -> User -> played ->  Game                                                          |   |   |   |
| 6         |  Géneros no jugados con respaldo de personas que sigo    | User -> follows -> User ->  favorite_geres -> Genre <-  belongs_to_genre -> Game                    |   |   |   |
| 7         |   Más juegos de desarrolladores que le gustan al usuario | User -> played[rating] -> Game ->  developed_by -> Developer  <- ~developed_by -> Developer -> Game |   |   |   |
| 8         | Personas que sigo y juegan un juego                      | User -> follows -> User -> played ->  Game                                                          |   |   |   |

## Cómo agregar consultas a la interfaz
La interfaz no hay que tocarla. Cada base tiene un archivo con la lista de sus 8 consultas:

- `Cassandra/ui_queries.py`
- `mongo/ui_queries.py`
- `dgraph/ui_queries.py`

Cada consulta es un diccionario así:
```python
{
    "title": "Mejores juegos por género y plataforma",
    "description": "find + sort + limit 20, índice genres, average_rating",
    "params": [("genre", "Role-Playing"), ("platform", "PS3")],
    "run": top_por_genero,
}
```
`run` es una función que recibe la conexión (la sesión de Cassandra, la base de MongoDB o el cliente de Dgraph) y luego los parámetros en el mismo orden que `params`, todos como texto. Debe regresar una lista de diccionarios o de filas, y la interfaz arma la tabla sola. Si la consulta todavía no está lista, se deja `"run": pending` y la interfaz muestra que está pendiente.

En Dgraph, `dgraph/ui_queries.py` ya busca `query1` a `query8` en `dgraph/dgraph_queries.py`, así que basta con que esas funciones reciban `(client, parámetros...)` y regresen el resultado.
