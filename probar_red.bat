@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Abriendo el robot falso en otra ventana...
start "Robot falso" cmd /k ".venv\Scripts\python.exe robot_falso.py"
echo Recuerda: en config.py pon MODO_SIMULACION = False y IP_DEL_ROBOT = "127.0.0.1"
pause
