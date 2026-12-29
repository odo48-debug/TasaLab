@echo off
setlocal
cd /d "%~dp0"

set "PY_EXE="
if exist "%~dp0.venv\Scripts\python.exe" set "PY_EXE=%~dp0.venv\Scripts\python.exe"
if not defined PY_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PY_EXE set "PY_EXE=python"

echo ============================================================
echo   TASA Lab — Interfaz Web Local (http://127.0.0.1:8000)
echo ============================================================
echo   Python: %PY_EXE%
echo   Pulsa Ctrl+C en esta ventana para detener el servidor.
echo.

set "KILLED_OLD=0"
for /f "tokens=5" %%P in ('netstat -ano ^| findstr /C:"127.0.0.1:8000 " ^| findstr /C:"LISTENING"') do (
    echo   Cerrando instancia anterior en puerto 8000 ^(PID %%P^)...
    taskkill /F /PID %%P >nul 2>&1
    set "KILLED_OLD=1"
)
if "%KILLED_OLD%"=="1" timeout /t 1 /nobreak >nul

start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:8000"
"%PY_EXE%" -m uvicorn webapp.app:app --host 127.0.0.1 --port 8000 --reload --reload-dir webapp --reload-dir pipeline --reload-dir scripts
if errorlevel 1 pause
endlocal
