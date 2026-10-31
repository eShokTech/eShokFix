@echo off
setlocal
set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
set "TASK=eShokFix Mobile API"
if not exist "%ROOT%\.venv\Scripts\python.exe" (
  echo ERROR: No existe "%ROOT%\.venv\Scripts\python.exe"
  echo Crea el entorno virtual e instala requirements.txt antes de continuar.
  exit /b 1
)
if not exist "%ROOT%\data" mkdir "%ROOT%\data"
schtasks /Create /SC ONSTART /TN "%TASK%" /TR "%ROOT%\scripts\start_mobile_api.cmd" /RU SYSTEM /RL HIGHEST /F
if errorlevel 1 (
  echo ERROR: No se pudo crear la tarea. Ejecuta esta CMD como Administrador.
  exit /b 1
)
echo.
echo Tarea creada. La API arrancara al iniciar Windows, incluso sin abrir eShokFix.
echo Para iniciarla ahora sin reiniciar, ejecuta:
echo schtasks /Run /TN "%TASK%"
endlocal
