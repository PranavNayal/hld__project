#!/usr/bin/env bash
# One-command local start (no Docker needed)
set -e

echo "=== Search Typeahead — Local Start ==="

# 1. Generate dataset if not present
if [ ! -f "data/queries.csv" ]; then
  echo "[1/3] Generating dataset (~97k queries)..."
  python scripts/generate_dataset.py
else
  COUNT=$(wc -l < data/queries.csv)
  echo "[1/3] Dataset already exists ($COUNT rows)"
fi

# 2. Install dependencies
echo "[2/3] Installing Python dependencies..."
pip install -r backend/requirements.txt -q

# 3. Start server
echo "[3/3] Starting server at http://localhost:8000 ..."
echo "      Open http://localhost:8000 in your browser"
echo "      API docs: http://localhost:8000/docs"
echo ""
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
