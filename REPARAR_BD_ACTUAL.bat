@echo off
setlocal
cd /d "%~dp0"
echo ================================================
echo EEP - REPARACION SEGURA DE LA BASE
 echo ================================================
echo.
if not exist db_limpia_v3_12.sqlite3 (
  echo ERROR: no se encontro db_limpia_v3_12.sqlite3
  pause
  exit /b 1
)
if exist db.sqlite3 (
  copy /Y db.sqlite3 db.sqlite3.antes_de_reparar.sqlite3 >nul
  echo Respaldo creado: db.sqlite3.antes_de_reparar.sqlite3
)
copy /Y db_limpia_v3_12.sqlite3 db.sqlite3 >nul
if errorlevel 1 goto error
python manage.py migrate
if errorlevel 1 goto error
echo.
echo Base reparada correctamente.
pause
exit /b 0
:error
echo ERROR al ejecutar migrate.
pause
exit /b 1
