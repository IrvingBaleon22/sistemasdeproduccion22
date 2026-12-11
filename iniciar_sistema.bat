@echo off
setlocal
cd /d "%~dp0"
python manage.py migrate
if errorlevel 1 (
  echo Error al aplicar migraciones.
  pause
  exit /b 1
)
python manage.py runserver 0.0.0.0:4000
