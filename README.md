# CineHybrid — Recomendador de Filmes (FastAPI + Docker)

Trabalho da disciplina de Sistemas de Recomendação. É uma API que recomenda filmes
usando o dataset **MovieLens (ml-latest-small)**: 9.742 filmes, 610 usuários e 100.836 notas.

## 1. Como configurar e executar

### Pré-requisitos

Escolha **uma** das duas formas:

| Forma | O que precisa ter instalado |
|---|---|
| Docker (recomendada) | Docker Desktop (Windows/Mac) ou Docker Engine + Compose (Linux) |
| Local, sem Docker | Python 3.10 ou mais novo |

Não precisa baixar o dataset: os CSVs do MovieLens já estão em `data/ml-latest-small/`.

### Opção A: Docker

1. Abra o Docker Desktop e espere ele iniciar.
2. Na pasta do projeto, rode:
   ```bash
   docker compose up --build
   ```
   Na primeira vez demora alguns minutos (baixa o Python e instala as bibliotecas).
3. Quando aparecer `Uvicorn running on http://0.0.0.0:8000`, abra http://localhost:8000/docs.
4. Para parar: `Ctrl + C` e depois `docker compose down`.

Na primeira execução o banco SQLite é criado e preenchido com o MovieLens (leva menos de 1 segundo).
Os dados ficam num volume do Docker e continuam lá nas próximas vezes. Para apagar tudo e
recarregar do zero: `docker compose down -v`.

### Opção B: sem Docker

Os scripts ficam na pasta `scripts/`. Primeiro instala, depois executa.

| | Linux / Mac / Git Bash | Windows (Prompt de Comando) |
|---|---|---|
| Instalar | `bash scripts/instalar.sh` | `scripts\instalar.bat` |
| Executar a API | `bash scripts/executar.sh` | `scripts\executar.bat` |
| Rodar os testes | `bash scripts/testar.sh` | `scripts\testar.bat` |

O instalar cria um ambiente virtual `.venv` e instala o `requirements.txt`.
Depois de executar, a API fica em http://localhost:8000/docs.

### Configuração

| Variável | Para que serve | Padrão |
|---|---|---|
| `DB_PATH` | caminho do arquivo SQLite | `recomendacao.db` (no Docker: `/db/recomendacao.db`) |

Para trocar a porta no Docker, mude `"8000:8000"` no `docker-compose.yml` (ex.: `"8001:8000"`).

### Testes

```bash
# com Docker
docker compose --profile test run --rm testes
# sem Docker
bash scripts/testar.sh      # ou scripts\testar.bat no Windows
```

São 19 testes (unitários do modelo e de integração da API).

### Exemplo de uso (pelo Swagger em /docs)

1. `GET /items?busca=matrix` para achar o id de um filme.
2. `POST /users` com `{"name": "Milena", "favorite_genres": ["Sci-Fi"]}` para criar um usuário (anote o `user_id`).
3. `POST /users/{id}/ratings` com `{"item_id": 2571, "rating": 5}` para dar uma nota.
4. `GET /users/{id}/recommendations?n=5` para ver as recomendações e o motivo de cada uma.
5. `GET /items/1/similar` para ver filmes parecidos com Toy Story.

### Problemas comuns

- **Docker: "error during connect" / "docker_engine":** o Docker Desktop não está aberto.
- **"port is already allocated":** a porta 8000 está em uso; troque no `docker-compose.yml`.
- **Windows: "Python nao encontrado":** instale o Python em python.org e marque "Add Python to PATH".
- **Mudei os dados e nada mudou:** o banco já existia; apague-o (`docker compose down -v` ou o arquivo `.db`).

## 2. Endpoints

| Método | Rota | O que faz |
|---|---|---|
| POST | `/users` | cadastra usuário |
| POST | `/items` | cadastra filme |
| GET | `/items?busca=toy` | busca filmes pelo título |
| POST | `/users/{id}/ratings` | usuário dá uma nota (0.5 a 5) |
| PUT | `/users/{id}/preferences` | atualiza os gêneros favoritos |
| GET | `/users/{id}/recommendations?n=5&alpha=0.6` | recomendações (com o motivo de cada uma) |
| GET | `/items/{id}/similar` | filmes parecidos com um filme |

## 3. Como o modelo funciona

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

## 4. Limitações e o que dá para melhorar

- Não avaliei o modelo com métricas (RMSE, precision@k). Seria o próximo passo.
- Só uso gêneros no conteúdo; dava para usar as tags e o ano do filme.
- O modelo é refeito inteiro a cada nota nova, o que não escala para muito mais dados.
- Não tem autenticação.

## 5. Estrutura

```
app/        main.py (API), recommender.py (modelo), database.py, schemas.py
data/       CSVs do MovieLens
tests/      testes unitários e de integração
scripts/    instalar, executar e testar (.sh e .bat)
Dockerfile, docker-compose.yml, requirements.txt
```

## Créditos

Dataset: F. Maxwell Harper and Joseph A. Konstan. 2015. *The MovieLens Datasets: History and Context.*
ACM TiiS 5, 4, Article 19. https://doi.org/10.1145/2827872 (licença completa em `data/ml-latest-small/README.txt`)
