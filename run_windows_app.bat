@echo off
setlocal

set "PROJECT_ROOT=%~dp0"
set "VENV_DIR=%PROJECT_ROOT%.venv"
set "VENV_PYTHON=%VENV_DIR%\Scripts\python.exe"
set "PYTHON_CMD=py -3.12"

cd /d "%PROJECT_ROOT%"

echo.
echo Live Face Recognition - local setup and launch
echo =================================================
echo.

%PYTHON_CMD% -c "import sys; print(sys.version)" >nul 2>&1
if errorlevel 1 (
    set "PYTHON_CMD=python"
    python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>&1
    if errorlevel 1 (
        echo Python 3.12 was not found.
        echo.
        echo Install Python 3.12 from https://www.python.org/downloads/
        echo Make sure Python is available as either py -3.12 or python.
        echo.
        pause
        exit /b 1
    )
)

if not exist "%VENV_PYTHON%" (
    echo Creating virtual environment...
    %PYTHON_CMD% -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo Failed to create the virtual environment.
        pause
        exit /b 1
    )
)

echo Installing application dependencies...
"%VENV_PYTHON%" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo Failed to update packaging tools.
    pause
    exit /b 1
)

"%VENV_PYTHON%" -m pip install -e .
if errorlevel 1 (
    echo Failed to install the application.
    pause
    exit /b 1
)

if not exist "%PROJECT_ROOT%known_faces" (
    mkdir "%PROJECT_ROOT%known_faces"
)

echo.
echo Starting Live Face Recognition...
echo Add reference images to the known_faces folder before starting recognition.
echo Use Exit App in the dashboard to close the server.
echo.

"%VENV_PYTHON%" -m face_recognition_app.main

echo.
echo Application closed.
pause

endlocal
