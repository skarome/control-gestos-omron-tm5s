@echo off
cd /d "%~dp0"
where code >/dev/null 2>&1 && (start "" code "%~dp0." "%~dp0main.py" & exit /b)
start "" "%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe" "%~dp0." "%~dp0main.py"
