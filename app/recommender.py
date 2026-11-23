"""Modelo de recomendação híbrido.

Junta duas ideias:
  1. Filtragem colaborativa item-item: filmes parecidos são os que as mesmas
     pessoas avaliaram (similaridade de cosseno na matriz usuário x filme).
  2. Filtragem por conteúdo: filmes parecidos são os que têm gêneros parecidos
     (TF-IDF dos gêneros + cosseno).

score final = alpha * colaborativo + (1 - alpha) * conteudo
"""
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize

from app.database import conectar

# filmes com menos notas que isso não entram na parte colaborativa
# (com 1 ou 2 notas a similaridade fica instável)
MIN_AVALIACOES = 5

# para não ficar pesado, uso no máximo os 100 filmes mais bem avaliados do usuário
MAX_BASE = 100

_cache = {}


def invalidar_cache():
    """Chamar quando entrar filme ou nota nova, para o modelo ser refeito."""
    _cache.clear()


def _modelo():
    """Monta as matrizes uma vez só e guarda em _cache (montar toda hora seria lento)."""
    if _cache:
        return _cache

    with conectar() as con:
        itens = pd.read_sql_query("SELECT item_id, title, genres FROM items ORDER BY item_id", con)
        notas = pd.read_sql_query("SELECT user_id, item_id, rating FROM ratings", con)

    pos_item = {iid: k for k, iid in enumerate(itens["item_id"])}

    # matriz usuário x filme (esparsa, porque quase tudo é zero)
    usuarios = notas["user_id"].unique()
    pos_user = {u: k for k, u in enumerate(usuarios)}
    R = csr_matrix((notas["rating"].values,
                    (notas["user_id"].map(pos_user).values,
                     notas["item_id"].map(pos_item).values)),
                   shape=(len(usuarios), len(itens)))

    # cada filme vira um vetor de notas (linha) e normalizo para o produto escalar virar cosseno
    filme_x_usuario = normalize(R.T.tocsr())

    # conteúdo: gêneros viram "palavras"
    docs = itens["genres"].str.replace("|", " ", regex=False).str.lower()
    tfidf = TfidfVectorizer(token_pattern=r"[^ ]+")
    X = tfidf.fit_transform(docs)

    _cache.update(
        itens=itens,
        pos_item=pos_item,
        filme_x_usuario=filme_x_usuario,
        tfidf=tfidf,
        X=X,
        qtd_notas=np.asarray((R > 0).sum(axis=0)).ravel(),
        titulos=itens["title"].values,
        generos=[set(g.split("|")) - {""} for g in itens["genres"]],
    )
    return _cache


def _normalizar(v: np.ndarray) -> np.ndarray:
    """Coloca os valores entre 0 e 1."""
    if len(v) == 0 or v.max() == v.min():
        return np.zeros_like(v, dtype=float)
    return (v - v.min()) / (v.max() - v.min())


def _similaridade_colab(m, indices) -> np.ndarray:
    """Matriz (len(indices) x n_filmes) com a similaridade de cada filme dado com todos."""
    sim = (m["filme_x_usuario"][indices] @ m["filme_x_usuario"].T).toarray()
    sim[:, m["qtd_notas"] < MIN_AVALIACOES] = 0
    return sim


def recomendar(user_id: int, n: int = 5, alpha: float = 0.6) -> list[dict]:
    m = _modelo()
    pos_item = m["pos_item"]

    # pega as notas e os gêneros favoritos do usuário direto do banco
    with conectar() as con:
        linha = con.execute("SELECT favorite_genres FROM users WHERE user_id = ?",
                            (user_id,)).fetchone()
        notas_user = con.execute("SELECT item_id, rating FROM ratings WHERE user_id = ?",
                                 (user_id,)).fetchall()
    favoritos = [g for g in (linha["favorite_genres"] if linha else "").split("|") if g]
    vistos = {r["item_id"]: r["rating"] for r in notas_user if r["item_id"] in pos_item}

    # filmes que o usuário mais gostou (base para as duas partes)
    base = sorted(vistos.items(), key=lambda x: -x[1])[:MAX_BASE]
    idx_base = [pos_item[i] for i, _ in base]
    notas_base = np.array([nota for _, nota in base])

    # ---------- parte colaborativa ----------
    colab = np.zeros(len(m["itens"]))
    sim = None
    if idx_base:
        sim = _similaridade_colab(m, idx_base)
        # média das notas ponderada pela similaridade; o "+ 1" no denominador
        # faz filme com pouca evidência ficar com score menor
        colab = (notas_base @ sim) / (sim.sum(axis=0) + 1)
    tem_colab = colab.any()

    # ---------- parte de conteúdo ----------
    perfil = np.zeros(m["X"].shape[1])
    for i, nota in base:
        if nota >= 4:
            perfil += m["X"][pos_item[i]].toarray().ravel() * (nota - 3)
    if favoritos:
        perfil += m["tfidf"].transform([" ".join(favoritos).lower()]).toarray().ravel()
    tem_conteudo = perfil.any()
    conteudo = np.zeros(len(m["itens"]))
    if tem_conteudo:
        conteudo = cosine_similarity(perfil.reshape(1, -1), m["X"]).ravel()

    # ---------- junta tudo ----------
    # tira os filmes que o usuário já viu
    candidatos = np.ones(len(m["itens"]), dtype=bool)
    candidatos[idx_base] = False
    for i in vistos:
        candidatos[pos_item[i]] = False

    if tem_colab and tem_conteudo:
        a = alpha
    elif tem_colab:
        a = 1.0
    else:
        a = 0.0  # usuário novo: só conteúdo (ou popularidade, mais abaixo)

    popularidade = _normalizar(m["qtd_notas"].astype(float))
    score = a * _normalizar(colab[candidatos]) + (1 - a) * _normalizar(conteudo[candidatos])
    if not tem_colab and not tem_conteudo:
        score = popularidade[candidatos]  # cold start total: mais populares
    else:
        score = score + 0.01 * popularidade[candidatos]  # só para desempatar

    ids_candidatos = np.where(candidatos)[0]
    melhores = ids_candidatos[np.argsort(-score)[:n]]
    score_por_pos = dict(zip(ids_candidatos, score))

    # gêneros do perfil, usados na explicação
    generos_perfil = set(favoritos)
    for i, nota in base:
        if nota >= 4:
            generos_perfil |= m["generos"][pos_item[i]]

    resultado = []
    for pos in melhores:
        resultado.append({
            "item_id": int(m["itens"]["item_id"].iloc[pos]),
            "title": m["titulos"][pos],
            "genres": sorted(m["generos"][pos]),
            "score": round(float(score_por_pos[pos]), 4),
            "reason": _explicar(m, pos, sim, base, a, generos_perfil),
        })
    return resultado


def _explicar(m, pos, sim, base, a, generos_perfil) -> str:
    """Escreve o motivo da recomendação (para o usuário entender)."""
    # se o filme é parecido com algum que o usuário gostou, cita esse filme
    if sim is not None and a > 0:
        melhor = int(np.argmax(sim[:, pos]))
        if sim[melhor, pos] > 0.2:
            iid, nota = base[melhor]
            titulo = m["titulos"][m["pos_item"][iid]]
            return f'Parecido com "{titulo}", que você avaliou com {nota:g}'
    em_comum = sorted(m["generos"][pos] & generos_perfil)
    if em_comum:
        return "Combina com seus gêneros: " + ", ".join(em_comum)
    return "Filme popular entre os usuários"


def filmes_similares(item_id: int, n: int = 5, alpha: float = 0.5) -> list[dict]:
    """Filmes parecidos com um filme dado (mesma mistura colaborativo + conteúdo)."""
    m = _modelo()
    if item_id not in m["pos_item"]:
        return []
    pos = m["pos_item"][item_id]

    colab = _similaridade_colab(m, [pos])[0]
    conteudo = cosine_similarity(m["X"][pos], m["X"]).ravel()
    score = alpha * _normalizar(colab) + (1 - alpha) * _normalizar(conteudo)
    score[pos] = -1  # o próprio filme não entra

    resultado = []
    for p in np.argsort(-score)[:n]:
        resultado.append({
            "item_id": int(m["itens"]["item_id"].iloc[p]),
            "title": m["titulos"][p],
            "genres": sorted(m["generos"][p]),
            "score": round(float(score[p]), 4),
        })
    return resultado
