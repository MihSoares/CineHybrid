# Sistema de Recomendação de Filmes (FastAPI + Docker)

API de recomendação **híbrida** (filtragem colaborativa + baseada em conteúdo).
Atividade da disciplina de Sistemas de Recomendação.

## Como executar

**Com Docker (recomendado)**

```bash
docker compose up --build
```

Acesse a documentação interativa (Swagger): http://localhost:8000/docs

**Sem Docker**

```bash
bash scripts/rodar.sh
```

## Testes

```bash
docker compose --profile test run --rm testes
# ou, localmente:
pytest
```

## Endpoints

| Método | Rota | Função |
|---|---|---|
| POST | `/users` | Adicionar usuário |
| POST | `/items` | Adicionar item (filme) |
| GET | `/items` | Listar itens |
| POST | `/users/{id}/ratings` | Registrar nota (1 a 5) de um item |
| PUT | `/users/{id}/preferences` | Atualizar gêneros favoritos |
| GET | `/users/{id}/recommendations?n=5&alpha=0.6` | Obter recomendações |

Exemplo:

```bash
curl -X POST localhost:8000/users -H "Content-Type: application/json" \
  -d '{"name": "Milena", "favorite_genres": ["Sci-Fi"]}'
curl "localhost:8000/users/21/recommendations?n=3"
```

## Modelo de recomendação

`score = alpha * colaborativo + (1 - alpha) * conteúdo` (alpha padrão = 0,6)

- **Colaborativo (item-item):** similaridade de cosseno entre filmes na matriz usuário × item; a nota prevista é a média das notas do usuário ponderada pela similaridade.
- **Conteúdo:** TF-IDF dos gêneros; o perfil do usuário é a média dos filmes que ele avaliou com nota ≥ 4 somada aos gêneros favoritos.
- Os dois scores são normalizados para [0, 1] antes de combinar. Filmes já avaliados não são recomendados.

### Decisões de design

- **Híbrido** para cobrir o *cold start*: usuário novo sem notas usa só os gêneros favoritos; sem nada, recebe os filmes mais populares.
- **SQLite** (biblioteca padrão) com volume no Docker: simples e persiste os dados.
- O modelo é recalculado a cada requisição, o que é suficiente para o tamanho do dataset; em produção seria pré-calculado e cacheado.
- **Dataset:** `data/` traz 40 filmes, 20 usuários e 240 avaliações sintéticas (geradas por `scripts/gerar_dados.py`). Para usar o MovieLens, troque `items.csv`, `users.csv` e `ratings.csv` mantendo as mesmas colunas (e apague o volume/banco para recarregar).

## Estrutura

```
app/        main.py (API), recommender.py (modelo), database.py, schemas.py
data/       CSVs de exemplo
tests/      testes unitários e de integração
scripts/    gerar_dados.py, rodar.sh
```
