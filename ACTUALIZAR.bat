@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  Mi Amali - actualizando el catalogo...
echo.
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo  No encuentro Python. Instalalo desde https://www.python.org/downloads/ y volve a abrir este archivo.
  pause
  exit /b 1
)
%PY% -m pip install --quiet --disable-pip-version-check pillow
%PY% herramientas\actualizar.py
echo.
echo  Listo. Abri index.html para revisar y despues subi los cambios a GitHub.
pause
