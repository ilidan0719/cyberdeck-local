@echo off
chcp 65001 >nul
title Stream Deck Local - Servidor Windows

echo ==================================================
echo   Stream Deck Local - Iniciando servidor Windows
echo ==================================================
echo.

cd /d "%~dp0server"

where py >nul 2>nul
if %errorlevel%==0 (
    set PYTHON_CMD=py -3
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        set PYTHON_CMD=python
    ) else (
        echo [ERROR] No se encontro Python instalado.
        echo Descarga Python 3.10+ desde https://www.python.org/downloads/
        echo (Marca la casilla "Add Python to PATH" al instalar).
        pause
        exit /b 1
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creando entorno virtual...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
)

echo [2/3] Instalando/verificando dependencias...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Fallo la instalacion de dependencias.
    pause
    exit /b 1
)

echo [3/3] Abriendo panel de configuracion y QR en el navegador...
start "" cmd /c "timeout /t 2 >nul && start http://localhost:8765"

echo.
echo NOTA: Si tu celular no logra conectar, permite Python/puerto 8765
echo       en el Firewall de Windows (perfil de red Privada).
echo.
".venv\Scripts\python.exe" main.py

pause
