"""Modelo de recomendação híbrido.

score(u, i) = alpha * colaborativo(u, i) + (1 - alpha) * conteudo(u, i)

- Colaborativo (item-item): similaridade de cosseno entre itens, calculada
  sobre a matriz usuário x item de avaliações. A nota prevista é a média
  das notas do usuário ponderada pela similaridade.
- Conteúdo: TF-IDF dos gêneros de cada item. O perfil do usuário é a média
  dos vetores dos itens bem avaliados (nota >= 4) mais os gêneros favoritos
  informados nas preferências.
- Cold start: sem avaliações o peso passa todo para o conteúdo; sem nada
  (nem preferências) recomenda os itens mais populares.
"""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.database import conectar


def _carregar() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    with conectar() as con:
        itens = pd.read_sql_query("SELECT * FROM items", con)
        notas = pd.read_sql_query("SELECT * FROM ratings", con)
        usuarios = {r["user_id"]: r["favorite_genres"] for r in
                    con.execute("SELECT user_id, favorite_genres FROM users")}
    return itens, notas, usuarios


def _normalizar(s: pd.Series) -> pd.Series:
    """Leva os scores para [0, 1] para poder combinar as duas fontes."""
    if s.empty or s.max() == s.min():
        return s * 0.0
    return (s - s.min()) / (s.max() - s.min())


def recomendar(user_id: int, n: int = 5, alpha: float = 0.6) -> list[dict]:
    itens, notas, usuarios = _carregar()
    if itens.empty:
        return []
    itens = itens.set_index("item_id")
    do_usuario = notas[notas.user_id == user_id].set_index("item_id")["rating"]
    gostos = [g for g in usuarios.get(user_id, "").split("|") if g]

    # --- conteúdo -------------------------------------------------------
    docs = itens["genres"].str.replace("|", " ", regex=False)
    tfidf = TfidfVectorizer(token_pattern=r"[^ ]+", lowercase=True)
    X = tfidf.fit_transform(docs)
    posicao = {iid: k for k, iid in enumerate(itens.index)}

    perfil = np.zeros(X.shape[1])
    for iid, nota in do_usuario.items():
        if nota >= 4:
            perfil += X[posicao[iid]].toarray().ravel() * (nota - 3)
    if gostos:
        perfil += tfidf.transform([" ".join(gostos)]).toarray().ravel()
    tem_conteudo = perfil.any()
    conteudo = pd.Series(0.0, index=itens.index)
    if tem_conteudo:
        conteudo = pd.Series(cosine_similarity(perfil.reshape(1, -1), X).ravel(),
                             index=itens.index)

    # --- colaborativo (item-item) ------------------------------------
    colab = pd.Series(0.0, index=itens.index)
    tem_colab = not do_usuario.empty and len(notas) > 1
    if tem_colab:
        matriz = notas.pivot(index="user_id", columns="item_id", values="rating") \
                      .reindex(columns=itens.index).fillna(0)
        sim = pd.DataFrame(cosine_similarity(matriz.T.values),
                           index=itens.index, columns=itens.index)
        for iid in itens.index:
            s = sim.loc[iid, do_usuario.index]
            if s.sum() > 0:
                colab[iid] = (s * do_usuario).sum() / s.sum()

    # --- combinação --------------------------------------------------
    if tem_colab and tem_conteudo:
        a = alpha
    elif tem_colab:
        a = 1.0
    else:
        a = 0.0
    score = a * _normalizar(colab) + (1 - a) * _normalizar(conteudo)

    if not tem_colab and not tem_conteudo:  # cold start total: popularidade
        score = _normalizar(notas.groupby("item_id")["rating"].count()
                            .reindex(itens.index).fillna(0))

    score = score.drop(index=do_usuario.index, errors="ignore")  # não repetir itens vistos
    top = score.sort_values(ascending=False).head(n)
    return [{"item_id": int(i), "title": itens.loc[i, "title"],
             "genres": itens.loc[i, "genres"].split("|"), "score": round(float(s), 4)}
            for i, s in top.items()]
