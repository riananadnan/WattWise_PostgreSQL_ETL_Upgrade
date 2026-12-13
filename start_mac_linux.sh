#!/usr/bin/env bash
# Starts WattWise: ML service (background) + website, then opens http://localhost:5050
# Press Ctrl+C to stop both.
cd "$(dirname "$0")"

( cd wattwise_ml && source venv/bin/activate && exec python -m uvicorn api:app --host 127.0.0.1 --port 8000 ) &
ML_PID=$!
trap 'kill $ML_PID 2>/dev/null' EXIT INT TERM

echo "Waiting for the ML service to start..."
for i in $(seq 1 60); do
  curl -s http://localhost:8000/health >/dev/null 2>&1 && break
  sleep 1
done

URL=http://localhost:5050
( sleep 2; (command -v open >/dev/null && open "$URL") || (command -v xdg-open >/dev/null && xdg-open "$URL") ) >/dev/null 2>&1 &
echo "The website is running at $URL  (Ctrl+C to stop)"
cd wattwise_app && npm start
