#!/usr/bin/env bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
echo "Set GEMINI_API_KEY in .env, then run: uvicorn main:app --reload"
