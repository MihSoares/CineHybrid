#!/usr/bin/env bash
# Sobe a API (sem Docker). Rode antes: bash scripts/instalar.sh
# Uso: bash scripts/executar.sh
set -e
cd "$(dirname "$0")/.."

if [ ! -d ".venv" ]; then
  echo "Ambiente não encontrado. Rode antes: bash scripts/instalar.sh"
  exit 1
fi

echo "API em http://localhost:8000/docs  (Ctrl+C para parar)"
.venv/bin/python -m uvicorn app.main:app --reload
