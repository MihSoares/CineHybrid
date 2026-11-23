"""Testes de integração: chamam os endpoints de verdade (banco temporário)."""


def test_raiz(client):
    assert client.get("/").json()["status"] == "ok"


def test_banco_foi_carregado_com_movielens(client):
    r = client.get("/items?busca=toy story")
    assert r.status_code == 200
    assert any("Toy Story (1995)" == i["title"] for i in r.json())


def test_listar_itens_respeita_limite(client):
    assert len(client.get("/items?limite=3").json()) == 3


def test_criar_usuario_e_filme(client):
    u = client.post("/users", json={"name": "Milena", "favorite_genres": ["Sci-Fi"]})
    assert u.status_code == 201 and u.json()["name"] == "Milena"
    i = client.post("/items", json={"title": "Duna (2021)", "genres": ["Sci-Fi", "Adventure"]})
    assert i.status_code == 201
    assert client.get("/items?busca=Duna").json()[0]["title"] == "Duna (2021)"


def test_nome_vazio_da_erro_422(client):
    assert client.post("/users", json={"name": ""}).status_code == 422


def test_avaliar_filme(client):
    uid = client.post("/users", json={"name": "Teste"}).json()["user_id"]
    assert client.post(f"/users/{uid}/ratings", json={"item_id": 1, "rating": 4.5}).status_code == 201
    assert client.post(f"/users/{uid}/ratings", json={"item_id": 1, "rating": 9}).status_code == 422
    assert client.post(f"/users/{uid}/ratings", json={"item_id": 1, "rating": 0}).status_code == 422
    assert client.post(f"/users/{uid}/ratings", json={"item_id": 99999999, "rating": 3}).status_code == 404
    assert client.post("/users/99999/ratings", json={"item_id": 1, "rating": 3}).status_code == 404


def test_atualizar_preferencias(client):
    uid = client.post("/users", json={"name": "Teste"}).json()["user_id"]
    r = client.put(f"/users/{uid}/preferences", json={"favorite_genres": ["Comedy", "Drama"]})
    assert r.status_code == 200 and r.json()["favorite_genres"] == ["Comedy", "Drama"]
    assert client.put("/users/99999/preferences", json={"favorite_genres": []}).status_code == 404


def test_recomendacoes(client):
    r = client.get("/users/1/recommendations?n=3")
    assert r.status_code == 200 and len(r.json()) == 3
    assert {"item_id", "title", "genres", "score", "reason"} <= set(r.json()[0])
    assert client.get("/users/99999/recommendations").status_code == 404
    assert client.get("/users/1/recommendations?alpha=2").status_code == 422


def test_filmes_similares(client):
    r = client.get("/items/1/similar?n=4")
    assert r.status_code == 200 and len(r.json()) == 4
    assert client.get("/items/99999999/similar").status_code == 404


def test_fluxo_completo_usuario_novo(client):
    """Usuário novo -> preferências -> nota -> as recomendações mudam."""
    uid = client.post("/users", json={"name": "Fluxo"}).json()["user_id"]
    antes = client.get(f"/users/{uid}/recommendations?n=5").json()
    client.put(f"/users/{uid}/preferences", json={"favorite_genres": ["Animation"]})
    depois = client.get(f"/users/{uid}/recommendations?n=5").json()
    assert "Animation" in depois[0]["genres"]
    assert [x["item_id"] for x in antes] != [x["item_id"] for x in depois]

    primeiro = depois[0]["item_id"]
    client.post(f"/users/{uid}/ratings", json={"item_id": primeiro, "rating": 5})
    apos = client.get(f"/users/{uid}/recommendations?n=5").json()
    assert primeiro not in [x["item_id"] for x in apos]


def test_filme_novo_aparece_nas_recomendacoes(client):
    """Cadastra um filme novo de um gênero raro e confere que ele pode ser recomendado."""
    novo = client.post("/items", json={"title": "Filme Teste (2026)", "genres": ["Western"]}).json()
    uid = client.post("/users", json={"name": "Faroeste", "favorite_genres": ["Western"]}
                      ).json()["user_id"]
    ids = [x["item_id"] for x in client.get(f"/users/{uid}/recommendations?n=50").json()]
    assert novo["item_id"] in ids
