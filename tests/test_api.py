"""Testes de integração dos endpoints (banco real em arquivo temporário)."""


def test_raiz(client):
    assert client.get("/").json()["status"] == "ok"


def test_criar_usuario_e_item(client):
    u = client.post("/users", json={"name": "Milena", "favorite_genres": ["Sci-Fi"]})
    assert u.status_code == 201 and u.json()["name"] == "Milena"
    i = client.post("/items", json={"title": "Duna", "genres": ["Sci-Fi", "Adventure"]})
    assert i.status_code == 201
    assert any(x["title"] == "Duna" for x in client.get("/items").json())


def test_validacao_nome_vazio(client):
    assert client.post("/users", json={"name": ""}).status_code == 422


def test_avaliar_item(client):
    uid = client.post("/users", json={"name": "Teste"}).json()["user_id"]
    r = client.post(f"/users/{uid}/ratings", json={"item_id": 1, "rating": 5})
    assert r.status_code == 201
    assert client.post(f"/users/{uid}/ratings", json={"item_id": 1, "rating": 9}).status_code == 422
    assert client.post(f"/users/{uid}/ratings", json={"item_id": 999, "rating": 3}).status_code == 404


def test_atualizar_preferencias(client):
    uid = client.post("/users", json={"name": "Teste"}).json()["user_id"]
    r = client.put(f"/users/{uid}/preferences", json={"favorite_genres": ["Comedy", "Drama"]})
    assert r.status_code == 200 and r.json()["favorite_genres"] == ["Comedy", "Drama"]
    assert client.put("/users/9999/preferences", json={"favorite_genres": []}).status_code == 404


def test_recomendacoes(client):
    r = client.get("/users/1/recommendations?n=3")
    assert r.status_code == 200 and len(r.json()) == 3
    assert {"item_id", "title", "genres", "score"} <= set(r.json()[0])
    assert client.get("/users/9999/recommendations").status_code == 404
    assert client.get("/users/1/recommendations?alpha=2").status_code == 422


def test_fluxo_completo_usuario_novo(client):
    """Novo usuário -> preferências -> avaliações -> recomendações mudam."""
    uid = client.post("/users", json={"name": "Fluxo"}).json()["user_id"]
    antes = client.get(f"/users/{uid}/recommendations?n=5").json()
    client.put(f"/users/{uid}/preferences", json={"favorite_genres": ["Animation"]})
    depois = client.get(f"/users/{uid}/recommendations?n=5").json()
    assert "Animation" in depois[0]["genres"]
    assert [x["item_id"] for x in antes] != [x["item_id"] for x in depois]
    client.post(f"/users/{uid}/ratings", json={"item_id": depois[0]["item_id"], "rating": 5})
    apos = client.get(f"/users/{uid}/recommendations?n=5").json()
    assert depois[0]["item_id"] not in [x["item_id"] for x in apos]
