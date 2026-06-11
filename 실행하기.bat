@echo off
title Micro-Influencer Quality Scout
cd /d "%~dp0"
echo.
echo  Starting... A browser window will open shortly.
echo  (Close this window to quit the app)
echo.
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -m streamlit run app.py
pause
