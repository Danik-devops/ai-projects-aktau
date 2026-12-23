@echo off
cd /d "%~dp0"
start "" powershell -NoProfile -Command "Start-Sleep -Seconds 2; Start-Process 'http://127.0.0.1:8002'"
"C:\AI_Projects\.venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8002
pause
