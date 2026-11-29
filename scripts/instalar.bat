@echo off
REM Instala o projeto no Windows (sem Docker): cria o ambiente virtual .venv e instala as bibliotecas.
REM Uso: dar dois cliques ou rodar scripts\instalar.bat no Prompt de Comando.
cd /d "%~dp0.."

python -m venv .venv
if errorlevel 1 (
  echo Python nao encontrado. Instale o Python 3.10 ou mais novo em python.org e marque "Add Python to PATH".
  exit /b 1
)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt

echo.
echo Pronto! Agora rode: scripts\executar.bat
