@echo off
title Add iPad Deck to Chrome
cd /d "%~dp0"
<nul set /p "=%~dp0video-extension" | clip
start "" chrome "chrome://extensions/"
explorer /select,"%~dp0video-extension"
echo.
echo   Two windows opened: Chrome's extensions page, and a folder window
echo   with "video-extension" highlighted.
echo   If Chrome shows another page, type chrome://extensions in its address bar.
echo.
echo   1. In Chrome, turn on "Developer mode" (top right).
echo   2. Remove any old "iPad Deck" or "iPad Deck video" card.
echo   3. Drag the video-extension folder onto the Chrome page and let go.
echo.
echo   If dragging doesn't work, click "Load unpacked", press Ctrl+V in the
echo   folder box, press Enter, then click "Select Folder".
echo.
echo   Done when a card named "iPad Deck" shows with its switch on.
echo.
pause
