@echo off
setlocal
cd /d "%~dp0" || goto error
set "PY=.venv-1\Scripts\python.exe"
if exist "%PY%" goto entorno
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto entorno
where py >nul 2>nul
if errorlevel 1 goto sinpython
py -3 -m venv .venv || goto error
:entorno
if /i "%~1"=="--crear-cuenta" goto nueva
"%PY%" -c "from importlib.metadata import version; from packaging.requirements import Requirement; from pathlib import Path; r=[Requirement(x) for x in Path('requirements-panel.txt').read_text().splitlines() if x]; assert all(version(x.name) in x.specifier for x in r)" >nul 2>nul
if errorlevel 1 (
    "%PY%" -m pip install -r requirements-panel.txt || goto error
)
"%PY%" acceso.py || goto error
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.enableStaticServing false
if errorlevel 1 goto error
exit /b 0
:nueva
"%PY%" acceso.py --nueva || goto error
exit /b 0
:sinpython
echo Instala Python 3.12 para Windows con el lanzador py y vuelve a abrir BodegaWOM.
:error
echo No se pudo completar la operacion. Revisa el mensaje anterior.
pause
exit /b 1
