@echo off
REM run.bat — Start the Bronze Tier AI Employee on Windows
REM Usage: run.bat [filesystem|gmail|orchestrator|all]

if "%1"=="" goto usage
if "%1"=="filesystem" goto filesystem
if "%1"=="gmail" goto gmail
if "%1"=="orchestrator" goto orchestrator
if "%1"=="all" goto all
goto usage

:filesystem
echo Starting Filesystem Watcher...
python watchers\filesystem_watcher.py
goto end

:gmail
echo Starting Gmail Watcher...
python watchers\gmail_watcher.py
goto end

:orchestrator
echo Starting Orchestrator...
python orchestrator.py
goto end

:all
echo Starting all Bronze Tier components...
echo.
echo [1/2] Starting Filesystem Watcher in background...
start "FS-Watcher" cmd /k python watchers\filesystem_watcher.py
echo [2/2] Starting Orchestrator in background...
start "Orchestrator" cmd /k python orchestrator.py
echo.
echo All components started in separate windows.
echo Drop files into the /Drop folder to test.
goto end

:usage
echo.
echo Usage: run.bat [filesystem^|gmail^|orchestrator^|all]
echo.
echo   filesystem   - Start the filesystem watcher only
echo   gmail        - Start the Gmail watcher only
echo   orchestrator - Start the orchestrator only
echo   all          - Start filesystem watcher + orchestrator
echo.

:end
