@echo off
setlocal
cd /d "%~dp0"
echo ===============================================
echo  REPARACION - REGISTROS DE PRODUCCION POR TURNO
echo ===============================================
echo.
python manage.py migrate programa_produccion
if errorlevel 1 (
  echo.
  echo ERROR: No se pudo ejecutar la migracion.
  echo Verifica que el entorno virtual este activado.
  pause
  exit /b 1
)
echo.
echo Base de datos actualizada correctamente.
pause
