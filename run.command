#!/bin/bash
cd "$(dirname "$0")"
echo "SalaDigital API starting..."
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
echo ""
echo "API docs: http://localhost:8000/docs"
echo "Press Ctrl+C to stop"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
