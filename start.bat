@echo off
cd /d "%~dp0"
echo Installing Python dependencies...
pip install -r requirements.txt -q
echo.
echo Starting Healthcare Chatbot (frontend + backend)...
echo Open in browser: http://localhost:5000/
echo.
start http://localhost:5000/
python app.py
