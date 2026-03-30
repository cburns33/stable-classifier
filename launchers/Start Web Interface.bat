@echo off
echo Starting Strip Center Classifier...
echo.
cd /d "%~dp0\.."
cd /d "%~dp0\.." && streamlit run interfaces/web/web_interface.py
pause
