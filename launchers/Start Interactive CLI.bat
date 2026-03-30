@echo off
echo Starting Strip Center Classifier...
echo.
cd /d "%~dp0\.."
cd /d "%~dp0\.." && python interfaces/cli/interactive_classifier.py
pause
