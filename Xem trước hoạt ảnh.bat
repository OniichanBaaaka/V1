@echo off
setlocal
cd /d "%~dp0"
set "INDEX_URL=file:///%~dp0index.html"
set "INDEX_URL=%INDEX_URL:\=/%"
rem 1. Kiem tra Microsoft Edge
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" --app="%INDEX_URL%" --window-size=1020,700
    exit /b 0
)
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" --app="%INDEX_URL%" --window-size=1020,700
    exit /b 0
)

rem 2. Kiem tra Google Chrome
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" (
    start "" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" --app="%INDEX_URL%" --window-size=1020,700
    exit /b 0
)
if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" (
    start "" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" --app="%INDEX_URL%" --window-size=1020,700
    exit /b 0
)

rem 3. Trinh duyet mac dinh cua he thong
start "" "%INDEX_URL%"
endlocal
