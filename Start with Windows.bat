@echo off
rem Turns "start the deck when I sign in to Windows" on. Run it again to turn it off.
cd /d "%~dp0"
set "LINK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\iPad Deck.bat"
if exist "%LINK%" goto off
if not exist ".venv\ready.txt" goto notready
> "%LINK%" echo @echo off
>> "%LINK%" echo start "" /d "%CD%" "%CD%\.venv\Scripts\pythonw.exe" deck.py
if not exist "%LINK%" goto failed
echo ON: the deck now starts by itself when you sign in to Windows.
echo Run this file again to turn that off.
goto end
:off
del "%LINK%"
echo OFF: the deck no longer starts by itself.
goto end
:notready
echo Run "Start Deck.bat" once first, then run this file again.
goto end
:failed
echo Windows did not allow the startup file to be saved.
:end
pause
