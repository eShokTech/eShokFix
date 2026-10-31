@echo off
setlocal
set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
if not exist "%ROOT%\data" mkdir "%ROOT%\data"
cd /d "%ROOT%"
"%ROOT%\.venv\Scripts\python.exe" -m app.api.run_mobile_api >> "%ROOT%\data\mobile_api.log" 2>&1
endlocal
