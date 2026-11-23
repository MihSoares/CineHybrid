"""Camada de persistência em SQLite (biblioteca padrão, sem dependências extras)."""
import csv
import os
import sqlite3
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def db_path() -> str:
    return os.getenv("DB_PATH", "recomendacao.db")


def conectar() -> sqlite3.Connection:
    con = sqlite3.connect(db_path())
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def criar_tabelas() -> None:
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
                rating REAL NOT NULL CHECK (rating BETWEEN 1 AND 5),
                PRIMARY KEY (user_id, item_id)
            );
            """
        )


def popular_com_csv() -> None:
    """Carrega os CSVs de data/ apenas se o banco estiver vazio."""
    with conectar() as con:
        if con.execute("SELECT COUNT(*) FROM items").fetchone()[0] > 0:
            return
        with open(DATA_DIR / "items.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                con.execute("INSERT INTO items VALUES (?, ?, ?)",
                            (int(r["item_id"]), r["title"], r["genres"]))
        with open(DATA_DIR / "users.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                con.execute("INSERT INTO users VALUES (?, ?, ?)",
                            (int(r["user_id"]), r["name"], r["favorite_genres"]))
        with open(DATA_DIR / "ratings.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                con.execute("INSERT INTO ratings VALUES (?, ?, ?)",
                            (int(r["user_id"]), int(r["item_id"]), float(r["rating"])))


def iniciar() -> None:
    criar_tabelas()
    popular_com_csv()
