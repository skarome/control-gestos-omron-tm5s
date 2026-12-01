@echo off
chcp 65001 >nul
cd /d "%~dp0"
set LOG=%~dp0instalar_log.txt
echo ============================================== > "%LOG%"
echo  INSTALACION - Control por Gestos TM5S >> "%LOG%"
echo ============================================== >> "%LOG%"
echo.
echo  Instalando Control por Gestos TM5S - Equipo 3
echo  (esto puede tardar varios minutos, no cierres esta ventana)
echo.

set "PY="
py -3.12 --version >nul 2>&1 && set "PY=py -3.12"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY py -3.11 --version >nul 2>&1 && set "PY=py -3.11"
if not defined PY py -3.10 --version >nul 2>&1 && set "PY=py -3.10"

if not defined PY (
  echo [1/4] Instalando Python 3.12...
  echo [1/4] Instalando Python 3.12 con winget >> "%LOG%"
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements >> "%LOG%" 2>&1
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
  if not defined PY py -3.12 --version >nul 2>&1 && set "PY=py -3.12"
) else (
  echo [1/4] Python ya esta instalado
)
if not defined PY (
  echo ERROR: no se pudo instalar Python. >> "%LOG%"
  echo ERROR: no se pudo instalar Python. Revisa instalar_log.txt
  echo RESULTADO: ERROR_PYTHON >> "%LOG%"
  pause
  exit /b 1
)
echo Python usado: %PY% >> "%LOG%"
%PY% --version >> "%LOG%" 2>&1

echo [2/4] Creando entorno del proyecto (.venv)...
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv >> "%LOG%" 2>&1

echo [3/4] Instalando MediaPipe y OpenCV...
".venv\Scripts\python.exe" -m pip install --upgrade pip >> "%LOG%" 2>&1
".venv\Scripts\python.exe" -m pip install -r requirements.txt >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR instalando librerias. Revisa instalar_log.txt
  echo RESULTADO: ERROR_PIP >> "%LOG%"
  pause
  exit /b 1
)

echo [4/4] Descargando modelos de MediaPipe...
".venv\Scripts\python.exe" -c "import main; main.descargar_modelos(); print('modelos OK')" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR descargando modelos. Revisa instalar_log.txt
  echo RESULTADO: ERROR_MODELOS >> "%LOG%"
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -c "import cv2, mediapipe; print('cv2', cv2.__version__, 'mediapipe', mediapipe.__version__)" >> "%LOG%" 2>&1

echo RESULTADO: OK >> "%LOG%"
echo.
echo  LISTO. Ya puedes abrir el programa con iniciar.bat
echo.
pause
