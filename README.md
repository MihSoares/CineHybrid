# CineHybrid — Recomendador de Filmes (FastAPI + Docker)

Trabalho da disciplina de Sistemas de Recomendação. É uma API que recomenda filmes
usando o dataset **MovieLens (ml-latest-small)**: 9.742 filmes, 610 usuários e 100.836 notas.

## Como rodar

Com Docker:

```bash
docker compose up --build
```

Depois é só abrir http://localhost:8000/docs (Swagger) para testar os endpoints.

Sem Docker:

```bash
bash scripts/rodar.sh
```

Testes:

```bash
pytest
# ou no Docker:
docker compose --profile test run --rm testes
```

## Endpoints

| Método | Rota | O que faz |
|---|---|---|
| POST | `/users` | cadastra usuário |
| POST | `/items` | cadastra filme |
| GET | `/items?busca=toy` | busca filmes pelo título |
| POST | `/users/{id}/ratings` | usuário dá uma nota (0.5 a 5) |
| PUT | `/users/{id}/preferences` | atualiza os gêneros favoritos |
| GET | `/users/{id}/recommendations?n=5&alpha=0.6` | recomendações (com o motivo de cada uma) |
| GET | `/items/{id}/similar` | filmes parecidos com um filme |

## Como o modelo funciona

É um modelo **híbrido**: `score = alpha * colaborativo + (1 - alpha) * conteúdo`

- **Colaborativo (item-item):** dois filmes são parecidos se as mesmas pessoas avaliaram os dois
  (cosseno entre as colunas da matriz usuário x filme). A previsão para um filme é a média das notas
  do usuário ponderada por essa similaridade.
- **Conteúdo:** os gêneros viram vetores TF-IDF. O perfil do usuário é feito com os filmes que ele
  avaliou com nota 4 ou mais, mais os gêneros favoritos que ele informou.
- Os dois scores são colocados entre 0 e 1 antes de somar, e filmes que o usuário já viu não aparecem.
- **Usuário novo:** sem notas, usa só os gêneros favoritos; sem nada, recomenda os filmes mais populares.

### Decisões que tomei

- Usei **matrizes esparsas** (scipy), porque a matriz de notas é quase toda vazia e a versão
  densa não cabia bem na memória.
- O modelo fica em **cache** e só é refeito quando entra filme ou nota nova.
- Filmes com menos de 5 notas não entram na parte colaborativa, porque a similaridade deles é instável.
- Uso só os 100 filmes mais bem avaliados do usuário como base, para não ficar lento com usuários que avaliaram milhares.
- No denominador da previsão coloquei `+ 1` para filmes com pouca evidência não ganharem de filmes bem apoiados.
- Fiz o campo `reason` para explicar a recomendação ("Parecido com X" ou "Combina com seus gêneros...").
- O banco é **SQLite**, com volume no Docker para os dados não se perderem.

## Limitações e o que dá para melhorar

- Não avaliei o modelo com métricas (RMSE, precision@k). Seria o próximo passo.
- Só uso gêneros no conteúdo; dava para usar as tags e o ano do filme.
- O modelo é refeito inteiro a cada nota nova, o que não escala para muito mais dados.
- Não tem autenticação.

## Estrutura

```
app/        main.py (API), recommender.py (modelo), database.py, schemas.py
data/       CSVs do MovieLens
tests/      testes unitários e de integração
scripts/    rodar.sh
```

## Créditos

Dataset: F. Maxwell Harper and Joseph A. Konstan. 2015. *The MovieLens Datasets: History and Context.*
ACM TiiS 5, 4, Article 19. https://doi.org/10.1145/2827872 (licença completa em `data/ml-latest-small/README.txt`)
