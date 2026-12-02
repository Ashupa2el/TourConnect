@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Creating project virtual environment...
  py -m venv .venv
)
echo Installing or checking required packages...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
  echo Installation failed. Check your internet connection and Python installation.
  pause
  exit /b 1
)
echo Starting India Tourism Explorer...
.venv\Scripts\python.exe -m streamlit run app.py
pause
