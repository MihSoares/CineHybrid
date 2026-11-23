"""Testes unitários do modelo (usam o MovieLens carregado no banco)."""
from app import database
from app.recommender import filmes_similares, recomendar


def test_recomenda_n_filmes_sem_repetir_os_vistos(client):
    recs = recomendar(1, n=5)
    assert len(recs) == 5
    with database.conectar() as con:
        vistos = {r[0] for r in con.execute("SELECT item_id FROM ratings WHERE user_id = 1")}
    assert not vistos & {r["item_id"] for r in recs}


def test_scores_entre_0_e_1_e_ordenados(client):
    scores = [r["score"] for r in recomendar(2, n=10)]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 1.01 for s in scores)  # 1.01 por causa do desempate por popularidade


def test_toda_recomendacao_tem_motivo(client):
    assert all(r["reason"] for r in recomendar(3, n=5))


def test_usuario_novo_com_generos_favoritos(client):
    with database.conectar() as con:
        uid = con.execute("INSERT INTO users (name, favorite_genres) VALUES ('Novo', 'Horror')"
                          ).lastrowid
    recs = recomendar(uid, n=5)
    assert len(recs) == 5
    assert "Horror" in recs[0]["genres"]


def test_usuario_novo_sem_nada_recebe_populares(client):
    with database.conectar() as con:
        uid = con.execute("INSERT INTO users (name) VALUES ('Vazio')").lastrowid
    recs = recomendar(uid, n=4)
    assert len(recs) == 4
    assert recs[0]["reason"] == "Filme popular entre os usuários"


def test_alpha_muda_o_resultado(client):
    so_conteudo = [r["item_id"] for r in recomendar(5, n=10, alpha=0.0)]
    so_colab = [r["item_id"] for r in recomendar(5, n=10, alpha=1.0)]
    assert so_conteudo != so_colab


def test_similares_de_toy_story_sao_animacoes(client):
    similares = filmes_similares(1, n=5)  # id 1 = Toy Story (1995)
    assert len(similares) == 5
    assert 1 not in [s["item_id"] for s in similares]
    assert sum("Animation" in s["genres"] for s in similares) >= 3


def test_similares_de_filme_que_nao_existe(client):
    assert filmes_similares(99999999) == []
