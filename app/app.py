import warnings
warnings.filterwarnings("ignore", category=FutureWarning)

import os
import sqlite3
from flask import Flask, render_template, url_for, abort, session, request

APP = Flask(__name__)
APP.url_map.strict_slashes = False
APP.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "DisneyPlus.db")


def link(endpoint, pk_key, pk_value, label=None):
    return f'<a href="{url_for(endpoint, **{pk_key: pk_value})}">{label or pk_value}</a>'


MOVIE_ENDPOINTS = {
    'movies', 'movie_ratings', 'movies_by_rating', 'movie_genres',
    'movies_by_genre', 'movie_cast', 'movie_countries', 'movies_by_country',
    'movie_cast_people', 'movies_by_person'
}
TV_ENDPOINTS = {
    'tvshows', 'tv_ratings', 'tvshows_by_rating', 'tv_genres',
    'tvshows_by_genre', 'tv_cast', 'tv_countries', 'tv_by_country',
    'tv_cast_people', 'tv_by_person'
}


@APP.before_request
def set_nav_mode():
    endpoint = request.endpoint
    if endpoint in MOVIE_ENDPOINTS:
        session['nav_mode'] = 'movies'
    elif endpoint in TV_ENDPOINTS:
        session['nav_mode'] = 'tv'
    elif endpoint == 'index':
        session.pop('nav_mode', None)


@APP.context_processor
def inject_nav_mode():
    return {'nav_mode': session.get('nav_mode')}


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def fetch_shows(show_type, rating=None, genre=None, country=None, person_id=None, role=None):
    """
    Helper used by /movies and /tvshows to pull the basic show list with
    optional rating/genre/country/cast filters.
    """
    with get_conn() as conn:
        conditions = ["cd.type_id = ?"]
        params = [show_type]
        joins = []

        if rating:
            conditions.append("r.rating = ?")
            params.append(rating)
        if genre:
            conditions.append("g.name = ?")
            params.append(genre)
        if country:
            joins.append("JOIN CREATED_IN ci ON ci.show_id = cd.show_id")
            joins.append("JOIN COUNTRY ctry ON ctry.country_id = ci.country_id")
            conditions.append("ctry.name = ?")
            params.append(country)
        if person_id:
            if role == 'director':
                joins.append("JOIN DIRECTED_BY db ON db.show_id = cd.show_id")
                conditions.append("db.person_id = ?")
            else:  # actor or any
                joins.append("JOIN ACTED_BY ab ON ab.show_id = cd.show_id")
                conditions.append("ab.person_id = ?")
            params.append(person_id)

        where_clause = " AND ".join(conditions)
        join_clause = "\n            ".join(joins)

        rows = conn.execute(
            f"""
            SELECT
                cd.show_id,
                cd.title,
                r.rating,
                cd.duration_minutes,
                cd.duration_seasons,
                cd.description,
                GROUP_CONCAT(DISTINCT g.name) AS genres,
                cd.release_year,
                date(cd.date_added) AS date_added
            FROM CONTEUDOS_DISNEY cd
            LEFT JOIN RATING r    ON r.rating_id = cd.rating_id
            LEFT JOIN LISTED_AS la ON la.show_id = cd.show_id
            LEFT JOIN GENRE g     ON g.genre_id = la.genre_id
            {join_clause}
            WHERE {where_clause}
            GROUP BY
                cd.show_id, cd.title, r.rating,
                cd.duration_minutes, cd.duration_seasons, cd.description,
                cd.release_year, date_added
            ORDER BY cd.title;
            """,
            params
        ).fetchall()

    return rows


def fetch_genres(show_type):
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT DISTINCT g.name AS genre
            FROM GENRE g
            JOIN LISTED_AS la      ON la.genre_id = g.genre_id
            JOIN CONTEUDOS_DISNEY cd ON cd.show_id = la.show_id
            WHERE cd.type_id = ?
            ORDER BY g.name;
            """,
            (show_type,)
        ).fetchall()


def fetch_ratings(show_type):
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT DISTINCT r.rating
            FROM CONTEUDOS_DISNEY cd
            LEFT JOIN RATING r ON r.rating_id = cd.rating_id
            WHERE cd.type_id = ? AND r.rating IS NOT NULL
            ORDER BY r.rating;
            """,
            (show_type,)
        ).fetchall()


def fetch_cast(show_id):
    with get_conn() as conn:
        show = conn.execute(
            """
            SELECT
                cd.show_id,
                cd.title,
                cd.description,
                date(cd.date_added) AS date_added,
                cd.release_year,
                cd.duration_minutes,
                cd.duration_seasons,
                cd.type_id,
                t.name AS type_name,
                r.rating
            FROM CONTEUDOS_DISNEY cd
            LEFT JOIN TYPE t   ON t.type_id = cd.type_id
            LEFT JOIN RATING r ON r.rating_id = cd.rating_id
            WHERE cd.show_id = ?;
            """,
            (show_id,)
        ).fetchone()

        actors = conn.execute(
            """
            SELECT p.person_id, p.name
            FROM ACTED_BY ab
            JOIN PERSON p ON p.person_id = ab.person_id
            WHERE ab.show_id = ?
            ORDER BY p.name;
            """,
            (show_id,)
        ).fetchall()

        directors = conn.execute(
            """
            SELECT p.person_id, p.name
            FROM DIRECTED_BY db
            JOIN PERSON p ON p.person_id = db.person_id
            WHERE db.show_id = ?
            ORDER BY p.name;
            """,
            (show_id,)
        ).fetchall()

        genres = conn.execute(
            """
            SELECT g.genre_id, g.name
            FROM LISTED_AS la
            JOIN GENRE g ON g.genre_id = la.genre_id
            WHERE la.show_id = ?
            ORDER BY g.name;
            """,
            (show_id,)
        ).fetchall()

        countries = conn.execute(
            """
            SELECT c.country_id, c.name
            FROM CREATED_IN ci
            JOIN COUNTRY c ON c.country_id = ci.country_id
            WHERE ci.show_id = ?
            ORDER BY c.name;
            """,
            (show_id,)
        ).fetchall()

    return show, actors, directors, genres, countries


@APP.route('/')
def index():
    return render_template('index.html')

# MOVIES

@APP.route('/movies/')
def movies():
    rows = fetch_shows(show_type='M')
    return render_template('movies.html', movies=rows, page_title='Movies')


@APP.route('/movies/ratings/')
def movie_ratings():
    ratings = fetch_ratings(show_type='M')
    return render_template('movies_ratings.html', ratings=ratings)


@APP.route('/movies/ratings/<rating>/')
def movies_by_rating(rating):
    rows = fetch_shows(show_type='M', rating=rating)
    page_title = f"Movies rated {rating}"
    return render_template('movies.html', movies=rows, page_title=page_title)


@APP.route('/movies/genres/')
def movie_genres():
    genres = fetch_genres(show_type='M')
    return render_template('movies_genres.html', genres=genres)


@APP.route('/movies/genres/<genre>/')
def movies_by_genre(genre):
    rows = fetch_shows(show_type='M', genre=genre)
    page_title = f"Movies in {genre}"
    return render_template('movies.html', movies=rows, page_title=page_title)


@APP.route('/movies/countries/')
def movie_countries():
    countries = fetch_countries(show_type='M')
    return render_template('movies_countries.html', countries=countries)


@APP.route('/movies/countries/<country>/')
def movies_by_country(country):
    rows = fetch_shows(show_type='M', country=country)
    page_title = f"Movies filmed in {country}"
    return render_template('movies.html', movies=rows, page_title=page_title)


@APP.route('/movies/cast/')
def movie_cast_people():
    actors = fetch_people(show_type='M', role='actor')
    directors = fetch_people(show_type='M', role='director')
    return render_template('movies_cast_people.html', actors=actors, directors=directors)


@APP.route('/movies/cast/<role>/<int:person_id>/')
def movies_by_person(role, person_id):
    rows = fetch_shows(show_type='M', person_id=person_id, role=role)
    person_name = get_person_name(person_id)
    page_title = f"Movies with {role} {person_name}"
    return render_template('movies.html', movies=rows, page_title=page_title)


@APP.route('/movies/<int:show_id>/cast/')
def movie_cast(show_id):
    show, actors, directors, genres, countries = fetch_cast(show_id)
    if not show:
        abort(404)
    return render_template(
        'cast.html',
        show=show,
        actors=actors,
        directors=directors,
        genres=genres,
        countries=countries,
        back_endpoint='movies'
    )

# TV SHOWS

@APP.route('/tvshows/')
def tvshows():
    rows = fetch_shows(show_type='S')
    return render_template('tvshows.html', tvshows=rows)


@APP.route('/tvshows/ratings/')
def tv_ratings():
    ratings = fetch_ratings(show_type='S')
    return render_template('tv_ratings.html', ratings=ratings)


@APP.route('/tvshows/ratings/<rating>/')
def tvshows_by_rating(rating):
    rows = fetch_shows(show_type='S', rating=rating)
    page_title = f"TV shows rated {rating}"
    return render_template('tvshows.html', tvshows=rows, page_title=page_title)


@APP.route('/tvshows/genres/')
def tv_genres():
    genres = fetch_genres(show_type='S')
    return render_template('tv_genres.html', genres=genres)


@APP.route('/tvshows/genres/<genre>/')
def tvshows_by_genre(genre):
    rows = fetch_shows(show_type='S', genre=genre)
    page_title = f"TV shows in {genre}"
    return render_template('tvshows.html', tvshows=rows, page_title=page_title)


@APP.route('/tvshows/countries/')
def tv_countries():
    countries = fetch_countries(show_type='S')
    return render_template('tv_countries.html', countries=countries)


@APP.route('/tvshows/countries/<country>/')
def tv_by_country(country):
    rows = fetch_shows(show_type='S', country=country)
    page_title = f"TV shows filmed in {country}"
    return render_template('tvshows.html', tvshows=rows, page_title=page_title)


@APP.route('/tvshows/cast/')
def tv_cast_people():
    actors = fetch_people(show_type='S', role='actor')
    directors = fetch_people(show_type='S', role='director')
    return render_template('tv_cast_people.html', actors=actors, directors=directors)


@APP.route('/tvshows/cast/<role>/<int:person_id>/')
def tv_by_person(role, person_id):
    rows = fetch_shows(show_type='S', person_id=person_id, role=role)
    person_name = get_person_name(person_id)
    page_title = f"TV shows with {role} {person_name}"
    return render_template('tvshows.html', tvshows=rows, page_title=page_title)


@APP.route('/tvshows/<int:show_id>/cast/')
def tv_cast(show_id):
    show, actors, directors, genres, countries = fetch_cast(show_id)
    if not show:
        abort(404)
    return render_template(
        'cast.html',
        show=show,
        actors=actors,
        directors=directors,
        genres=genres,
        countries=countries,
        back_endpoint='tvshows'
    )
 
# Helpers for country/cast listings
def fetch_countries(show_type):
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT DISTINCT c.name AS country
            FROM COUNTRY c
            JOIN CREATED_IN ci ON ci.country_id = c.country_id
            JOIN CONTEUDOS_DISNEY cd ON cd.show_id = ci.show_id
            WHERE cd.type_id = ?
            ORDER BY c.name;
            """,
            (show_type,)
        ).fetchall()


def fetch_people(show_type, role):
    join_table = "ACTED_BY" if role == 'actor' else "DIRECTED_BY"
    with get_conn() as conn:
        return conn.execute(
            f"""
            SELECT DISTINCT p.person_id, p.name
            FROM PERSON p
            JOIN {join_table} rel ON rel.person_id = p.person_id
            JOIN CONTEUDOS_DISNEY cd ON cd.show_id = rel.show_id
            WHERE cd.type_id = ?
            ORDER BY p.name;
            """,
            (show_type,)
        ).fetchall()


def get_person_name(person_id):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT name FROM PERSON WHERE person_id = ?;",
            (person_id,)
        ).fetchone()
    return row['name'] if row else f"Person {person_id}"

# CONTEUDOS_DISNEY

@APP.route('/conteudos_disney/')
def conteudos_disney_list():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT show_id, title, release_year
            FROM CONTEUDOS_DISNEY
            ORDER BY show_id;
            """
        ).fetchall()

    return render_template(
        'table_list.html',
        table_name='CONTEUDOS_DISNEY',
        pk_name='show_id',
        rows=rows,
        detail_endpoint='conteudo_detail'
    )


@APP.route('/conteudos_disney/<int:show_id>/')
def conteudo_detail(show_id):
    with get_conn() as conn:
        record = conn.execute(
            """
            SELECT
                c.show_id,
                c.description,
                c.title,
                date(c.date_added) AS date_added,
                c.release_year,
                c.duration_minutes,
                c.duration_seasons,
                c.rating_id,
                c.type_id,
                t.name AS type_name,
                r.rating
            FROM CONTEUDOS_DISNEY c
            LEFT JOIN TYPE t   ON c.type_id = t.type_id
            LEFT JOIN RATING r ON c.rating_id = r.rating_id
            WHERE c.show_id = ?;
            """,
            (show_id,)
        ).fetchone()

        genres_raw = conn.execute(
            """
            SELECT g.genre_id, g.name
            FROM LISTED_AS la
            JOIN GENRE g ON g.genre_id = la.genre_id
            WHERE la.show_id = ?
            ORDER BY g.name;
            """,
            (show_id,)
        ).fetchall()

        countries_raw = conn.execute(
            """
            SELECT c.country_id, c.name
            FROM CREATED_IN ci
            JOIN COUNTRY c ON c.country_id = ci.country_id
            WHERE ci.show_id = ?
            ORDER BY c.name;
            """,
            (show_id,)
        ).fetchall()

        actors_raw = conn.execute(
            """
            SELECT p.person_id, p.name
            FROM ACTED_BY a
            JOIN PERSON p ON p.person_id = a.person_id
            WHERE a.show_id = ?
            ORDER BY p.name;
            """,
            (show_id,)
        ).fetchall()

        directors_raw = conn.execute(
            """
            SELECT p.person_id, p.name
            FROM DIRECTED_BY d
            JOIN PERSON p ON p.person_id = d.person_id
            WHERE d.show_id = ?
            ORDER BY p.name;
            """,
            (show_id,)
        ).fetchall()

    genres = [
        {"genre_id": link('genre_detail', 'genre_id', g['genre_id']), "name": g['name']}
        for g in genres_raw
    ]
    actors = [
        {"person_id": link('person_detail', 'person_id', a['person_id']), "name": a['name']}
        for a in actors_raw
    ]
    directors = [
        {"person_id": link('person_detail', 'person_id', d['person_id']), "name": d['name']}
        for d in directors_raw
    ]
    countries = [
        {"country_id": link('country_detail', 'country_id', c['country_id']), "name": c['name']}
        for c in countries_raw
    ]

    related_sections = [
        {"title": "Genres", "rows": genres},
        {"title": "Countries", "rows": countries},
        {"title": "Actors", "rows": actors},
        {"title": "Directors", "rows": directors}
    ]

    return render_template(
        'table_detail.html',
        table_name='CONTEUDOS_DISNEY',
        record=record,
        related_sections=related_sections,
        back_endpoint='conteudos_disney_list'
    )

# PERSON

@APP.route('/person/')
def person_list():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT person_id, name
            FROM PERSON
            ORDER BY person_id;
            """
        ).fetchall()

    return render_template(
        'table_list.html',
        table_name='PERSON',
        pk_name='person_id',
        rows=rows,
        detail_endpoint='person_detail'
    )


@APP.route('/person/<int:person_id>/')
def person_detail(person_id):
    with get_conn() as conn:
        record = conn.execute(
            "SELECT * FROM PERSON WHERE person_id = ?;",
            (person_id,)
        ).fetchone()

        acted_raw = conn.execute(
            """
            SELECT c.show_id, c.title, t.name AS type_name, r.rating
            FROM ACTED_BY a
            JOIN CONTEUDOS_DISNEY c ON c.show_id = a.show_id
            LEFT JOIN TYPE t ON t.type_id = c.type_id
            LEFT JOIN RATING r ON r.rating_id = c.rating_id
            WHERE a.person_id = ?
            ORDER BY c.title;
            """,
            (person_id,)
        ).fetchall()

        directed_raw = conn.execute(
            """
            SELECT c.show_id, c.title, t.name AS type_name, r.rating
            FROM DIRECTED_BY d
            JOIN CONTEUDOS_DISNEY c ON c.show_id = d.show_id
            LEFT JOIN TYPE t ON t.type_id = c.type_id
            LEFT JOIN RATING r ON r.rating_id = c.rating_id
            WHERE d.person_id = ?
            ORDER BY c.title;
            """,
            (person_id,)
        ).fetchall()

    acted = [
        {
            "show_id": link('conteudo_detail', 'show_id', a['show_id']),
            "title": a['title'],
            "type": a['type_name'],
            "rating": a['rating']
        }
        for a in acted_raw
    ]
    directed = [
        {
            "show_id": link('conteudo_detail', 'show_id', d['show_id']),
            "title": d['title'],
            "type": d['type_name'],
            "rating": d['rating']
        }
        for d in directed_raw
    ]

    related_sections = [
        {"title": "Acted in", "rows": acted},
        {"title": "Directed", "rows": directed}
    ]

    return render_template(
        'table_detail.html',
        table_name='PERSON',
        record=record,
        related_sections=related_sections,
        back_endpoint='person_list'
    )

# GENRE

@APP.route('/genre/')
def genre_list():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT genre_id, name
            FROM GENRE
            ORDER BY genre_id;
            """
        ).fetchall()

    return render_template(
        'table_list.html',
        table_name='GENRE',
        pk_name='genre_id',
        rows=rows,
        detail_endpoint='genre_detail'
    )


@APP.route('/genre/<int:genre_id>/')
def genre_detail(genre_id):
    with get_conn() as conn:
        record = conn.execute(
            "SELECT * FROM GENRE WHERE genre_id = ?;",
            (genre_id,)
        ).fetchone()

        contents_raw = conn.execute(
            """
            SELECT c.show_id, c.title, t.name AS type_name, r.rating
            FROM LISTED_AS la
            JOIN CONTEUDOS_DISNEY c ON c.show_id = la.show_id
            LEFT JOIN TYPE t ON t.type_id = c.type_id
            LEFT JOIN RATING r ON r.rating_id = c.rating_id
            WHERE la.genre_id = ?
            ORDER BY c.title;
            """,
            (genre_id,)
        ).fetchall()

    contents = [
        {
            "show_id": link('conteudo_detail', 'show_id', c['show_id']),
            "title": c['title'],
            "type": c['type_name'],
            "rating": c['rating']
        }
        for c in contents_raw
    ]

    related_sections = [{"title": "Contents", "rows": contents}]

    return render_template(
        'table_detail.html',
        table_name='GENRE',
        record=record,
        related_sections=related_sections,
        back_endpoint='genre_list'
    )

# RATING

@APP.route('/rating/')
def rating_list():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT rating_id, rating
            FROM RATING
            ORDER BY rating_id;
            """
        ).fetchall()

    return render_template(
        'table_list.html',
        table_name='RATING',
        pk_name='rating_id',
        rows=rows,
        detail_endpoint='rating_detail'
    )


@APP.route('/rating/<int:rating_id>/')
def rating_detail(rating_id):
    with get_conn() as conn:
        record = conn.execute(
            "SELECT * FROM RATING WHERE rating_id = ?;",
            (rating_id,)
        ).fetchone()

        contents_raw = conn.execute(
            """
            SELECT c.show_id, c.title, t.name AS type_name
            FROM CONTEUDOS_DISNEY c
            LEFT JOIN TYPE t ON t.type_id = c.type_id
            WHERE c.rating_id = ?
            ORDER BY c.title;
            """,
            (rating_id,)
        ).fetchall()

    contents = [
        {
            "show_id": link('conteudo_detail', 'show_id', c['show_id']),
            "title": c['title'],
            "type": c['type_name']
        }
        for c in contents_raw
    ]

    related_sections = [{"title": "Contents", "rows": contents}]

    return render_template(
        'table_detail.html',
        table_name='RATING',
        record=record,
        related_sections=related_sections,
        back_endpoint='rating_list'
    )

# TYPE

@APP.route('/type/')
def type_list():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT type_id, name
            FROM TYPE
            ORDER BY type_id;
            """
        ).fetchall()

    return render_template(
        'table_list.html',
        table_name='TYPE',
        pk_name='type_id',
        rows=rows,
        detail_endpoint='type_detail'
    )


@APP.route('/type/<type_id>/')
def type_detail(type_id):
    with get_conn() as conn:
        record = conn.execute(
            "SELECT * FROM TYPE WHERE type_id = ?;",
            (type_id,)
        ).fetchone()

        contents_raw = conn.execute(
            """
            SELECT c.show_id, c.title, r.rating
            FROM CONTEUDOS_DISNEY c
            LEFT JOIN RATING r ON r.rating_id = c.rating_id
            WHERE c.type_id = ?
            ORDER BY c.title;
            """,
            (type_id,)
        ).fetchall()

    contents = [
        {
            "show_id": link('conteudo_detail', 'show_id', c['show_id']),
            "title": c['title'],
            "rating": c['rating']
        }
        for c in contents_raw
    ]

    related_sections = [{"title": "Contents", "rows": contents}]

    return render_template(
        'table_detail.html',
        table_name='TYPE',
        record=record,
        related_sections=related_sections,
        back_endpoint='type_list'
    )

# COUNTRY

@APP.route('/country/')
def country_list():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT country_id, name
            FROM COUNTRY
            ORDER BY country_id;
            """
        ).fetchall()

    return render_template(
        'table_list.html',
        table_name='COUNTRY',
        pk_name='country_id',
        rows=rows,
        detail_endpoint='country_detail'
    )


@APP.route('/country/<int:country_id>/')
def country_detail(country_id):
    with get_conn() as conn:
        record = conn.execute(
            "SELECT * FROM COUNTRY WHERE country_id = ?;",
            (country_id,)
        ).fetchone()

        contents_raw = conn.execute(
            """
            SELECT
                cd.show_id,
                cd.title,
                t.name AS type_name,
                r.rating
            FROM CREATED_IN ci
            JOIN CONTEUDOS_DISNEY cd ON cd.show_id = ci.show_id
            LEFT JOIN TYPE t   ON t.type_id = cd.type_id
            LEFT JOIN RATING r ON r.rating_id = cd.rating_id
            WHERE ci.country_id = ?
            ORDER BY cd.title;
            """,
            (country_id,)
        ).fetchall()

    contents = [
        {
            "show_id": link('conteudo_detail', 'show_id', c['show_id']),
            "title": c['title'],
            "type": c['type_name'],
            "rating": c['rating']
        }
        for c in contents_raw
    ]

    related_sections = [{"title": "Contents filmed here", "rows": contents}]

    return render_template(
        'table_detail.html',
        table_name='COUNTRY',
        record=record,
        related_sections=related_sections,
        back_endpoint='country_list'
    )

# QUERIES 

QUESTION_TEXTS = {
    1:'Which film has the longest runtime?',
    2:'How many times does Scarlett Johansson appear in the Action-Adventure category?',
    3:'Show the actor-director pairs who always work together without repetition.',
    4:'How many minutes in total are there in all PG-13 rated films?',
    5:'How many films released before 2020 do not have a "!" in the description?',
    6:'List the titles of films that are released in September, where there is more than one country of origin and they are not from the United States.',
    7:'How many seasons would you have to watch to see all the animated series?',
    8:'List all films above the average total runtime of films whose genre begins with the letter A, has no rating, and the director participates in the film as an actor and has a country of origin.',
    9:'List all actors who have participated in films that have "Christmas" in the description and are longer than 100 minutes, grouped by film.',
    10:'What was the year in which the most Christmas films were released? Title or description containing "Christmas"'
}

SQL_FOLDER = os.path.join(os.path.dirname(__file__), 'questions')


def execute_query_from_file(file_number):
    sql_file_path = os.path.join(SQL_FOLDER, f"{file_number}.sql")

    if not os.path.exists(sql_file_path):
        return {"error": f"SQL file {file_number}.sql not found.", "query": "", "columns": [], "results": []}

    query = ""
    conn = None
    try:
        with open(sql_file_path, "r") as sql_file:
            query = sql_file.read()

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query)

        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description] if cursor.description else []

        return {"error": None, "query": query, "columns": columns, "results": results}

    except Exception as e:
        return {"error": str(e), "query": query, "columns": [], "results": []}

    finally:
        if conn:
            conn.close()


@APP.route('/questions')
def questions():
    sql_files = sorted(
        [f for f in os.listdir(SQL_FOLDER) if f.endswith('.sql')],
        key=lambda x: int(x.split('.')[0])
    )

    questions = []
    for f in sql_files:
        num = int(f.split('.')[0])
        questions.append({
            "num": num,
            "filename": f,
            "text": QUESTION_TEXTS.get(num, "Questao sem descricao")
        })

    return render_template('questions.html', questions=questions)


@APP.route('/query-result/<int:file_number>')
def query_result(file_number):
    data = execute_query_from_file(file_number)
    return render_template('query_result.html', file_number=file_number, **data)