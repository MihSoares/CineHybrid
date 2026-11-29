#!/usr/bin/env bash
# Roda os testes (sem Docker). Rode antes: bash scripts/instalar.sh
set -e
cd "$(dirname "$0")/.."
.venv/bin/python -m pytest -v
