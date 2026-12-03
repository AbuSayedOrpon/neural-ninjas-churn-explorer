@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher was not found. Install Python 3.11 from python.org and select Add Python to PATH.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import streamlit, pandas, plotly, sklearn; print('Dependencies ready: Plotly is installed in this app environment.')"
if errorlevel 1 (
  echo Dependency installation failed. Check internet access and requirements.txt.
  pause
  exit /b 1
)
python -m streamlit run app.py
pause
