@echo off
echo === Search Typeahead - Local Start ===

if not exist "data\queries.csv" (
    echo [1/3] Generating dataset...
    python scripts\generate_dataset.py
) else (
    echo [1/3] Dataset already exists
)

echo [2/3] Installing dependencies...
pip install -r backend\requirements.txt -q

echo [3/3] Starting server at http://localhost:8000 ...
echo       Open http://localhost:8000 in your browser
echo.
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
