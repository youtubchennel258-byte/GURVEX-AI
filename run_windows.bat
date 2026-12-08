@echo off
python -m venv .venv
call .venv\Scripts\activate
python -m pip install -r requirements.txt
if not exist .env copy .env.example .env
echo.
echo .env file me GEMINI_API_KEY bharne ke baad server start karein.
pause
uvicorn main:app --reload
