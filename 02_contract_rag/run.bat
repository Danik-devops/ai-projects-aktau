@echo off
cd /d "%~dp0"
start "" http://127.0.0.1:8001
"C:\AI_Projects\.venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8001
pause
