"""Banco de dados (SQLite) do projeto."""
import os
import sqlite3
from pathlib import Path

import pandas as pd

# pasta com os CSVs do MovieLens
PASTA_DADOS = Path(__file__).resolve().parent.parent / "data" / "ml-latest-small"


def caminho_banco() -> str:
    # no Docker o caminho vem da variável DB_PATH
    return os.getenv("DB_PATH", "recomendacao.db")


def conectar() -> sqlite3.Connection:
    con = sqlite3.connect(caminho_banco())
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def criar_tabelas():
    with conectar() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                favorite_genres TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                genres TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS ratings (
                user_id INTEGER NOT NULL REFERENCES users(user_id),
                item_id INTEGER NOT NULL REFERENCES items(item_id),
                rating REAL NOT NULL CHECK (rating BETWEEN 0.5 AND 5),
                PRIMARY KEY (user_id, item_id)
            );
            """
        )


def carregar_movielens():
    """Lê os CSVs do MovieLens e coloca no banco (só se o banco estiver vazio)."""
    with conectar() as con:
        if con.execute("SELECT COUNT(*) FROM items").fetchone()[0] > 0:
            return

        filmes = pd.read_csv(PASTA_DADOS / "movies.csv")
        notas = pd.read_csv(PASTA_DADOS / "ratings.csv")

        # filmes sem gênero vêm escritos "(no genres listed)", deixo vazio
        filmes["genres"] = filmes["genres"].replace("(no genres listed)", "")
        con.executemany("INSERT INTO items VALUES (?, ?, ?)",
                        filmes[["movieId", "title", "genres"]].itertuples(index=False, name=None))

        # o MovieLens não tem tabela de usuários, então crio uma a partir dos ids das notas
        ids = sorted(notas["userId"].unique())
        con.executemany("INSERT INTO users VALUES (?, ?, '')",
                        [(int(i), f"Usuário {i}") for i in ids])

        con.executemany("INSERT INTO ratings VALUES (?, ?, ?)",
                        notas[["userId", "movieId", "rating"]].itertuples(index=False, name=None))


def iniciar():
    criar_tabelas()
    carregar_movielens()
