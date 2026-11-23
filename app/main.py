"""API FastAPI do recomendador de filmes. A documentação (Swagger) fica em /docs."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from app import database
from app.recommender import filmes_similares, invalidar_cache, recomendar
from app.schemas import (ItemIn, ItemOut, PreferencesIn, RatingIn, Recommendation,
                         SimilarItem, UserIn, UserOut)


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.iniciar()
    invalidar_cache()
    yield


app = FastAPI(title="CineHybrid - Recomendador de Filmes (MovieLens)",
              description="Recomendação híbrida: filtragem colaborativa + conteúdo (gêneros).",
              version="1.0.0", lifespan=lifespan)


def _juntar(generos: list[str]) -> str:
    return "|".join(g.strip() for g in generos if g.strip())


def _usuario_existe(con, user_id: int):
    row = con.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Usuário não encontrado")
    return row


@app.get("/")
def raiz():
    return {"status": "ok", "docs": "/docs"}


@app.post("/users", response_model=UserOut, status_code=201)
def criar_usuario(u: UserIn):
    with database.conectar() as con:
        cur = con.execute("INSERT INTO users (name, favorite_genres) VALUES (?, ?)",
                          (u.name, _juntar(u.favorite_genres)))
        return UserOut(user_id=cur.lastrowid, name=u.name, favorite_genres=u.favorite_genres)


@app.post("/items", response_model=ItemOut, status_code=201)
def criar_item(i: ItemIn):
    with database.conectar() as con:
        cur = con.execute("INSERT INTO items (title, genres) VALUES (?, ?)",
                          (i.title, _juntar(i.genres)))
    invalidar_cache()  # o modelo precisa conhecer o filme novo
    return ItemOut(item_id=cur.lastrowid, title=i.title, genres=i.genres)


@app.get("/items", response_model=list[ItemOut])
def listar_itens(busca: str = Query("", description="Parte do título, ex.: toy story"),
                 limite: int = Query(20, ge=1, le=200)):
    # são quase 10 mil filmes, então limito o resultado e deixo buscar pelo título
    with database.conectar() as con:
        rows = con.execute("SELECT * FROM items WHERE title LIKE ? ORDER BY item_id LIMIT ?",
                           (f"%{busca}%", limite)).fetchall()
    return [ItemOut(item_id=r["item_id"], title=r["title"],
                    genres=[g for g in r["genres"].split("|") if g]) for r in rows]


@app.post("/users/{user_id}/ratings", status_code=201)
def avaliar_item(user_id: int, r: RatingIn):
    with database.conectar() as con:
        _usuario_existe(con, user_id)
        if con.execute("SELECT 1 FROM items WHERE item_id = ?", (r.item_id,)).fetchone() is None:
            raise HTTPException(404, "Item não encontrado")
        con.execute("INSERT OR REPLACE INTO ratings VALUES (?, ?, ?)",
                    (user_id, r.item_id, r.rating))
    invalidar_cache()  # a nota nova entra no modelo
    return {"user_id": user_id, "item_id": r.item_id, "rating": r.rating}


@app.put("/users/{user_id}/preferences", response_model=UserOut)
def atualizar_preferencias(user_id: int, p: PreferencesIn):
    with database.conectar() as con:
        row = _usuario_existe(con, user_id)
        con.execute("UPDATE users SET favorite_genres = ? WHERE user_id = ?",
                    (_juntar(p.favorite_genres), user_id))
    return UserOut(user_id=user_id, name=row["name"], favorite_genres=p.favorite_genres)


@app.get("/users/{user_id}/recommendations", response_model=list[Recommendation])
def obter_recomendacoes(user_id: int,
                        n: int = Query(5, ge=1, le=50),
                        alpha: float = Query(0.6, ge=0, le=1,
                                             description="Peso do colaborativo (0 = só conteúdo)")):
    with database.conectar() as con:
        _usuario_existe(con, user_id)
    return recomendar(user_id, n=n, alpha=alpha)


@app.get("/items/{item_id}/similar", response_model=list[SimilarItem])
def obter_similares(item_id: int, n: int = Query(5, ge=1, le=50)):
    """Filmes parecidos com um filme (tipo o 'quem viu este também viu')."""
    with database.conectar() as con:
        if con.execute("SELECT 1 FROM items WHERE item_id = ?", (item_id,)).fetchone() is None:
            raise HTTPException(404, "Item não encontrado")
    return filmes_similares(item_id, n=n)
