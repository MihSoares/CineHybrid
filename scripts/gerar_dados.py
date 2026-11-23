"""Gera um dataset pequeno de filmes e avaliações (sintético, reprodutível).

Serve para a aplicação funcionar sem baixar nada. Para usar o MovieLens de
verdade, basta substituir data/items.csv e data/ratings.csv (ver README).
"""
import csv
import random
from pathlib import Path

FILMES = [
    ("Matrix", "Action|Sci-Fi"), ("Blade Runner", "Sci-Fi|Thriller"),
    ("Interestelar", "Sci-Fi|Drama"), ("A Origem", "Sci-Fi|Thriller|Action"),
    ("Mad Max: Estrada da Fúria", "Action|Adventure"), ("Gladiador", "Action|Drama"),
    ("Os Vingadores", "Action|Adventure|Sci-Fi"), ("O Senhor dos Anéis", "Adventure|Fantasy"),
    ("Harry Potter", "Adventure|Fantasy|Family"), ("Shrek", "Animation|Comedy|Family"),
    ("Toy Story", "Animation|Comedy|Family"), ("Procurando Nemo", "Animation|Adventure|Family"),
    ("Divertida Mente", "Animation|Comedy|Drama"), ("Parasita", "Drama|Thriller"),
    ("Cidade de Deus", "Crime|Drama"), ("O Poderoso Chefão", "Crime|Drama"),
    ("Pulp Fiction", "Crime|Thriller"), ("Seven", "Crime|Thriller"),
    ("O Silêncio dos Inocentes", "Crime|Thriller|Horror"), ("O Iluminado", "Horror|Thriller"),
    ("Hereditário", "Horror|Drama"), ("Corra!", "Horror|Thriller"),
    ("Titanic", "Romance|Drama"), ("La La Land", "Romance|Musical|Drama"),
    ("Orgulho e Preconceito", "Romance|Drama"), ("Diário de uma Paixão", "Romance|Drama"),
    ("Superbad", "Comedy"), ("Se Beber, Não Case", "Comedy"),
    ("Meninas Malvadas", "Comedy|Teen"), ("“Central do Brasil”", "Drama"),
    ("O Auto da Compadecida", "Comedy|Adventure"), ("Tropa de Elite", "Action|Crime|Drama"),
    ("Coco", "Animation|Family|Musical"), ("Moana", "Animation|Adventure|Musical"),
    ("Bohemian Rhapsody", "Drama|Musical"), ("Whiplash", "Drama|Musical"),
    ("Jurassic Park", "Adventure|Sci-Fi|Thriller"), ("Indiana Jones", "Action|Adventure"),
    ("De Volta para o Futuro", "Adventure|Comedy|Sci-Fi"), ("Ex Machina", "Sci-Fi|Drama|Thriller"),
]
NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabi", "Hugo", "Iara", "João",
         "Karen", "Lucas", "Marina", "Nando", "Olívia", "Pedro", "Quésia", "Rafa", "Sara", "Tiago"]


def main(seed: int = 42) -> None:
    rnd = random.Random(seed)
    pasta = Path(__file__).resolve().parent.parent / "data"
    pasta.mkdir(exist_ok=True)

    with open(pasta / "items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "title", "genres"])
        for i, (titulo, generos) in enumerate(FILMES, start=1):
            w.writerow([i, titulo.replace("“", "").replace("”", ""), generos])

    todos = sorted({g for _, gs in FILMES for g in gs.split("|")})
    with open(pasta / "users.csv", "w", newline="", encoding="utf-8") as f, \
            open(pasta / "ratings.csv", "w", newline="", encoding="utf-8") as r:
        wu, wr = csv.writer(f), csv.writer(r)
        wu.writerow(["user_id", "name", "favorite_genres"])
        wr.writerow(["user_id", "item_id", "rating"])
        for u, nome in enumerate(NOMES, start=1):
            gostos = rnd.sample(todos, 3)
            wu.writerow([u, nome, "|".join(gostos)])
            # cada usuário avalia ~12 filmes; nota maior se bate com os gostos
            for i in rnd.sample(range(1, len(FILMES) + 1), 12):
                gs = FILMES[i - 1][1].split("|")
                afinidade = len(set(gs) & set(gostos))
                nota = min(5, max(1, round(2.5 + afinidade * 1.2 + rnd.uniform(-1, 1))))
                wr.writerow([u, i, nota])


if __name__ == "__main__":
    main()
