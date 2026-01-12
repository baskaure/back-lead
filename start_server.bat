@echo off
cd /d %~dp0
call venv\Scripts\activate.bat
echo Starting server...
uvicorn main:app --reload --host 0.0.0.0 --port 8000
pause

