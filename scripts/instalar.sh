#!/usr/bin/env bash
# Instala o projeto (sem Docker): cria o ambiente virtual .venv e instala as bibliotecas.
# Uso: bash scripts/instalar.sh
set -e
cd "$(dirname "$0")/.."

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

echo "Pronto! Agora rode: bash scripts/executar.sh"
