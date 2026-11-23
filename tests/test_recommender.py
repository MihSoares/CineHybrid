"""Testes unitários do modelo de recomendação."""
from app import database
from app.recommender import recomendar


def test_recomenda_n_itens_sem_repetir_vistos(client):
    recs = recomendar(1, n=5)
    assert len(recs) == 5
    with database.conectar() as con:
        vistos = {r[0] for r in con.execute("SELECT item_id FROM ratings WHERE user_id = 1")}
    assert not vistos & {r["item_id"] for r in recs}


def test_scores_ordenados_e_entre_0_e_1(client):
    scores = [r["score"] for r in recomendar(2, n=8)]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 1 for s in scores)


def test_cold_start_com_generos_favoritos(client):
    with database.conectar() as con:
        uid = con.execute("INSERT INTO users (name, favorite_genres) VALUES ('Novo', 'Horror')"
                          ).lastrowid
    recs = recomendar(uid, n=3)
    assert recs and all("Horror" in r["genres"] for r in recs[:1])


def test_cold_start_total_devolve_populares(client):
    with database.conectar() as con:
        uid = con.execute("INSERT INTO users (name) VALUES ('Vazio')").lastrowid
    assert len(recomendar(uid, n=4)) == 4


def test_alpha_muda_o_resultado(client):
    so_conteudo = [r["item_id"] for r in recomendar(3, n=10, alpha=0.0)]
    so_colab = [r["item_id"] for r in recomendar(3, n=10, alpha=1.0)]
    assert so_conteudo != so_colab
