@echo off
setlocal
cd /d "%~dp0"
echo ===============================================
echo  ACTUALIZAR BASE DE DATOS - PEDIDOS ODF/MUESTRAS
echo ===============================================
echo.
python manage.py migrate
if errorlevel 1 (
  echo.
  echo ERROR: No se pudieron aplicar las migraciones.
  pause
  exit /b 1
)
echo.
echo Base de datos actualizada correctamente.
echo Ahora puedes iniciar el sistema normalmente.
pause
