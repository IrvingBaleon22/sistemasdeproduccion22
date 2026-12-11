@echo off
setlocal
set BACKUPDIR=backups
if not exist "%BACKUPDIR%" mkdir "%BACKUPDIR%"
for /f "tokens=1-3 delims=/ " %%a in ('date /t') do set TODAY=%%c-%%b-%%a
for /f "tokens=1-2 delims=: " %%a in ('time /t') do set NOW=%%a%%b
copy /Y db.sqlite3 "%BACKUPDIR%\db_%TODAY%_%NOW%.sqlite3"
echo Respaldo creado en %BACKUPDIR%
pause
