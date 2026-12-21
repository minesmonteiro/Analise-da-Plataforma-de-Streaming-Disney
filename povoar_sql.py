import sqlite3
import pandas as pd
import re

# Caminhos dos ficheiros da base de dados e do Excel
DB_PATH = "DisneyPlus.db"
EXCEL_PATH = "DisneyPlus.xlsx"

# Leitura do ficheiro Excel para um DataFrame
df = pd.read_excel(EXCEL_PATH)

# Estabelecimento da ligação à base de dados e criação do cursor
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Criação das tabelas necessárias ao modelo (caso ainda não existam)
schema_sql = """
CREATE TABLE IF NOT EXISTS TYPE (
    type_id   TEXT PRIMARY KEY,
    name      TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS RATING (
    rating_id  INTEGER PRIMARY KEY,
    rating     TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS GENRE (
    genre_id   INTEGER PRIMARY KEY,
    name       TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS COUNTRY (
    country_id INTEGER PRIMARY KEY,
    name       TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS PERSON (
    person_id  INTEGER PRIMARY KEY,
    name       TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS CONTEUDOS_DISNEY (
    show_id           INTEGER PRIMARY KEY,
    description       TEXT,
    title             TEXT,
    date_added        TEXT,
    release_year      INTEGER,
    duration_minutes  INTEGER,
    duration_seasons  INTEGER,
    rating_id         INTEGER,
    type_id           TEXT,
    FOREIGN KEY (rating_id) REFERENCES RATING(rating_id),
    FOREIGN KEY (type_id)   REFERENCES TYPE(type_id)
);

CREATE TABLE IF NOT EXISTS ACTED_BY (
    show_id   INTEGER,
    person_id INTEGER,
    PRIMARY KEY (show_id, person_id)
);

CREATE TABLE IF NOT EXISTS DIRECTED_BY (
    show_id   INTEGER,
    person_id INTEGER,
    PRIMARY KEY (show_id, person_id)
);

CREATE TABLE IF NOT EXISTS CREATED_IN (
    show_id    INTEGER,
    country_id INTEGER,
    PRIMARY KEY (show_id, country_id)
);

CREATE TABLE IF NOT EXISTS LISTED_AS (
    show_id   INTEGER,
    genre_id  INTEGER,
    PRIMARY KEY (show_id, genre_id)
);
"""
cur.executescript(schema_sql)

# Inserção dos tipos de conteúdo definidos no modelo (Movie e TV Show)
cur.execute("INSERT OR IGNORE INTO TYPE(type_id, name) VALUES ('M', 'Movie')")
cur.execute("INSERT OR IGNORE INTO TYPE(type_id, name) VALUES ('S', 'TV Show')")
conn.commit()


# Funçoes auxiliares

# Normalização de valores vindos do Excel
def normalize(value):
    if value is None or pd.isna(value):
        return None
    value = str(value).strip()
    return value if value else None

# Geração automática de IDs para tabelas auxiliares
def make_id_getter(table, id_col, name_col):
    ids = {}
    next_id = 1

    def get_id(value):
        nonlocal next_id
        value_norm = normalize(value)
        if value_norm is None:
            return None

        # Inserção do valor caso ainda não exista
        if value_norm not in ids:
            ids[value_norm] = next_id
            cur.execute(
                f"INSERT OR IGNORE INTO {table}({id_col}, {name_col}) VALUES (?, ?)",
                (next_id, value_norm),
            )
            next_id += 1

        return ids[value_norm]

    return get_id

# Geradores de IDs para cada tabela auxiliar
get_rating_id  = make_id_getter("RATING",  "rating_id",  "rating")
get_genre_id   = make_id_getter("GENRE",   "genre_id",   "name")
get_country_id = make_id_getter("COUNTRY", "country_id", "name")
get_person_id  = make_id_getter("PERSON",  "person_id",  "name")

# Conversão do tipo textual para o ID correspondente
def get_type_id(type_name):
    t = normalize(type_name)
    if t == "Movie": return "M"
    if t == "TV Show": return "S"
    return None

# Separação de listas em células com vários valores (ex.: géneros, países)
def split_list(cell):
    value_norm = normalize(cell)
    if value_norm is None:
        return []
    return [p.strip() for p in value_norm.split(",") if p.strip()]

# Extração de números de strings (usado para minutos ou temporadas)
def extract_number(text):
    text_norm = normalize(text)
    if text_norm is None:
        return None
    m = re.search(r"(\d+)", text_norm)
    return int(m.group(1)) if m else None

# Funções de extração de duração
def extract_minutes(duration_text):
    return extract_number(duration_text)

def extract_duration_seasons(duration_text):
    return extract_number(duration_text)


#Inserção de dados

# Inserção dos conteúdos e respetivas relações
for _, row in df.iterrows():

    show_id = int(row["show_id"])

    # Preparação e normalização dos dados
    duration_raw = None if pd.isna(row["duration"]) else str(row["duration"])
    description  = normalize(row["description"])
    title        = normalize(row["title"])
    date_added   = normalize(row["date_added"])
    release_year = None if pd.isna(row["release_year"]) else int(row["release_year"])

    type_id   = get_type_id(row["type"])
    rating_id = get_rating_id(row["rating"])

    # Definição da duração de acordo com o tipo
    duration_minutes = None
    duration_seasons = None

    if type_id == "M":
        duration_minutes = extract_minutes(duration_raw)
    elif type_id == "S":
        duration_seasons = extract_duration_seasons(duration_raw)

    # Inserção na tabela principal
    cur.execute(
        """
        INSERT OR IGNORE INTO CONTEUDOS_DISNEY
        (show_id, description, title, date_added, release_year,
         duration_minutes, duration_seasons, rating_id, type_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            show_id, description, title, date_added, release_year,
            duration_minutes, duration_seasons, rating_id, type_id,
        ),
    )

    # Inserção dos países
    for c in split_list(row["country"]):
        cid = get_country_id(c)
        if cid:
            cur.execute(
                "INSERT OR IGNORE INTO CREATED_IN (show_id, country_id) VALUES (?, ?)",
                (show_id, cid),
            )

    # Inserção dos géneros
    for g in split_list(row["listed_in"]):
        gid = get_genre_id(g)
        if gid:
            cur.execute(
                "INSERT OR IGNORE INTO LISTED_AS (show_id, genre_id) VALUES (?, ?)",
                (show_id, gid),
            )

    # Inserção de atores
    for actor in split_list(row["cast"]):
        pid = get_person_id(actor)
        if pid:
            cur.execute(
                "INSERT OR IGNORE INTO ACTED_BY (show_id, person_id) VALUES (?, ?)",
                (show_id, pid),
            )

    # Inserção de realizadores
    for director in split_list(row["director"]):
        pid = get_person_id(director)
        if pid:
            cur.execute(
                "INSERT OR IGNORE INTO DIRECTED_BY (show_id, person_id) VALUES (?, ?)",
                (show_id, pid),
            )

conn.commit()
conn.close()

print("foi importado")