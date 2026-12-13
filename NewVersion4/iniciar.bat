@echo off
rem StokTree - abre o programa usando o ambiente virtual .venv desta pasta.
rem Na primeira vez cria o .venv e instala o requirements.txt (Pillow e openpyxl).
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Preparando o StokTree na primeira execucao...
    where uv >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv || goto erro
        ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto erro
    ) else (
        uv venv .venv || goto erro
        uv pip install --python ".venv\Scripts\python.exe" -r requirements.txt || goto erro
    )
)

if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" main.py
) else (
    start "" ".venv\Scripts\python.exe" main.py
)
exit /b 0

:erro
echo.
echo Nao foi possivel preparar o ambiente. Confira se o Python ou o uv estao instalados
echo e se ha internet, e rode este arquivo de novo.
pause
exit /b 1
