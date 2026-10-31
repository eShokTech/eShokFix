@echo off
setlocal
set "TASK=eShokFix Mobile API"
schtasks /End /TN "%TASK%" >nul 2>&1
schtasks /Delete /TN "%TASK%" /F
if errorlevel 1 (
  echo No se encontro la tarea o no pudo eliminarse.
  echo Ejecuta esta CMD como Administrador.
  exit /b 1
)
echo Tarea eliminada. La API ya no arrancara automaticamente.
endlocal
