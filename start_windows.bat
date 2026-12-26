@echo off
title CyberDeck Local - Servidor Windows
set PYTHONUTF8=1

echo ==================================================
echo   CyberDeck Local - Iniciando servidor Windows
echo ==================================================
echo.

if not exist "%~dp0server\main.py" (
    echo [ERROR] No se encontro server\main.py
    echo Asegurate de EXTRAER todo el archivo .zip antes de ejecutar este script.
    echo.
    pause
    exit /b 1
)

cd /d "%~dp0server"
if errorlevel 1 (
    echo [ERROR] No se pudo entrar a la carpeta server.
    echo.
    pause
    exit /b 1
)

set "PYTHON_CMD="
py -3 --version >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=py -3"
if defined PYTHON_CMD goto found_python

python --version >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=python"
if defined PYTHON_CMD goto found_python

echo [ERROR] No se encontro Python instalado.
echo Descarga Python 3.10 - 3.12 desde https://www.python.org/downloads/
echo Marca la casilla "Add Python to PATH" al instalar.
echo.
pause
exit /b 1

:found_python
echo Usando Python: %PYTHON_CMD%
%PYTHON_CMD% --version
echo.

if exist ".venv\Scripts\python.exe" goto install_deps

echo [1/3] Creando entorno virtual...
%PYTHON_CMD% -m venv .venv
if errorlevel 1 (
    echo [ERROR] No se pudo crear el entorno virtual.
    echo.
    pause
    exit /b 1
)

:install_deps
echo [2/3] Instalando/verificando dependencias...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] Fallo la instalacion de dependencias.
    echo Si el error menciona pygame, instala Python 3.11 o 3.12 y vuelve a intentarlo.
    echo.
    pause
    exit /b 1
)

echo.
echo [3/3] Abriendo panel de configuracion y QR en el navegador...
start "" cmd /c "timeout /t 2 >nul && start http://localhost:8765"

echo.
echo NOTA: Si tu celular no logra conectar, permite Python/puerto 8765
echo       en el Firewall de Windows ^(perfil de red Privada^).
echo.
".venv\Scripts\python.exe" main.py
set "EXIT_CODE=%errorlevel%"
if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERROR] El servidor termino con codigo %EXIT_CODE%.
)
echo.
pause
