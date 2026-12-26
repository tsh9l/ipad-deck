@echo off
cd /d "%~dp0"
fc /b requirements.txt ".venv\ready.txt" >nul 2>nul
if not errorlevel 1 goto run
echo Setting up. This takes a minute or two and needs internet.
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if errorlevel 1 (python -m venv .venv) else (py -3 -m venv .venv)
if not exist ".venv\Scripts\python.exe" goto nopython
:install
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
copy /y requirements.txt ".venv\ready.txt" >nul
:run
start "" ".venv\Scripts\pythonw.exe" deck.py --restart
exit
:nopython
echo Python could not be started. Install Python 3.11 or newer from python.org, then try again.
pause
exit /b
:failed
echo.
echo The setup did not finish. Copy the red text above so it can be fixed.
pause
