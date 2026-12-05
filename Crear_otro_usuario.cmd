@echo off
call "%~dp0Abrir_bodega.cmd" --crear-cuenta
exit /b %errorlevel%
