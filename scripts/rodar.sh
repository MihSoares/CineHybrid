#!/usr/bin/env bash
# Instala as dependências e sobe a API localmente (sem Docker).
set -e
cd "$(dirname "$0")/.."
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
