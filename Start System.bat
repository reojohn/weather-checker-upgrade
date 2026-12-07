@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Weather Checker - Startup
set "ROOT=%~dp0"
echo ========================================
echo       WEATHER CHECKER - PHASE 7
echo ========================================
where node >nul 2>&1 || goto missingnode
where npm >nul 2>&1 || goto missingnode
node -e "if (Math.max(20,Number(process.versions.node.split('.')[0])) !== Number(process.versions.node.split('.')[0])) process.exit(1)" || goto missingnode
where py >nul 2>&1
if not errorlevel 1 (
    set "PYTHON=py -3"
) else (
    where python >nul 2>&1 || goto missingpython
    set "PYTHON=python"
)
%PYTHON% -c "import sys; sys.exit(0 if sys.version_info[:2] in [(3,10),(3,11),(3,12),(3,13)] else 1)" || goto missingpython
powershell -NoProfile -Command "if (Get-NetTCPConnection -State Listen -LocalPort 8000,5173 -ErrorAction SilentlyContinue) { exit 1 }" || goto portbusy
if not exist "%ROOT%backend\.venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    %PYTHON% -m venv "%ROOT%backend\.venv" || goto failed
)
echo Checking dependency fingerprints...
set "REPAIR="
if /i "%~1"=="--repair" set "REPAIR=--repair"
"%ROOT%backend\.venv\Scripts\python.exe" "%ROOT%tools\prepare_dependencies.py" %REPAIR% || goto failed
echo Starting FastAPI...
start "Weather Checker - Backend" /D "%ROOT%backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log"
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 30;$i++){try{$r=Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2;if($r.service -eq 'weather-checker' -and $r.release -eq '7.0.0'){$ok=$true;break}}catch{};Start-Sleep -Seconds 1};if(-not $ok){exit 1}" || goto failed
echo Starting React...
start "Weather Checker - Frontend" /D "%ROOT%frontend" cmd /k "npm run dev"
powershell -NoProfile -Command "$ok=$false;for($i=0;$i -lt 30;$i++){try{$r=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:5173' -TimeoutSec 2;if($r.StatusCode -eq 200){$ok=$true;break}}catch{};Start-Sleep -Seconds 1};if(-not $ok){exit 1}" || goto failed
echo.
echo Both local servers are running.
echo Frontend: http://127.0.0.1:5173
echo Backend:  http://127.0.0.1:8000/docs
echo Close both server windows to stop the system.
start "" "http://127.0.0.1:5173"
pause
exit /b 0
:missingnode
echo ERROR: Install Node.js 20 or 22 LTS with npm, then retry.
goto failed
:missingpython
echo ERROR: Install Python 3.10 through 3.13, then retry.
goto failed
:portbusy
echo ERROR: Port 8000 or 5173 is occupied. Close the existing server first.
goto failed
:failed
echo Startup did not complete. Check the messages above and any server windows.
echo If a server window opened, close it before retrying.
pause
exit /b 1
