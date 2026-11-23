FROM python:3.12-slim

WORKDIR /code

# Instala dependências primeiro (aproveita cache do Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data
COPY tests ./tests
COPY pytest.ini .

ENV DB_PATH=/db/recomendacao.db
RUN mkdir -p /db

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
