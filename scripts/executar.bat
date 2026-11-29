@echo off
REM Sobe a API no Windows (sem Docker). Rode antes: scripts\instalar.bat
cd /d "%~dp0.."

if not exist ".venv" (
  echo Ambiente nao encontrado. Rode antes: scripts\instalar.bat
  exit /b 1
)

echo API em http://localhost:8000/docs  (Ctrl+C para parar)
.venv\Scripts\python -m uvicorn app.main:app --reload
