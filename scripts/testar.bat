@echo off
REM Roda os testes no Windows (sem Docker). Rode antes: scripts\instalar.bat
cd /d "%~dp0.."
.venv\Scripts\python -m pytest -v
