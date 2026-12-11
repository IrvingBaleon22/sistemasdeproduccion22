@echo off
setlocal
cd /d "%~dp0"
echo ================================================
echo EEP - INSTALACION DE BASE LIMPIA CORREGIDA
echo ================================================
echo.
if exist db.sqlite3 (
  echo Creando respaldo de la base actual...
  copy /Y db.sqlite3 "db.sqlite3.backup_%date:~-4%%date:~3,2%%date:~0,2%_%time:~0,2%%time:~3,2%%time:~6,2%.sqlite3" >nul
)
echo.
echo La base incluida ya contiene el esquema corregido,
echo las migraciones aplicadas y la integracion EEP.
echo.
python manage.py showmigrations
if errorlevel 1 goto error

echo.
echo Ejecutando comprobacion de migraciones...
python manage.py migrate
if errorlevel 1 goto error

echo.
echo ================================================
echo INSTALACION COMPLETADA
 echo ================================================
echo.
pause
exit /b 0
:error
echo.
echo ERROR. Revisa el mensaje anterior.
pause
exit /b 1
