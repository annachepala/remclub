#!/bin/bash
# RemClub MVP — Start Script
# Starts FastAPI backend. Run bot separately with: python3 bot/bot.py

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Load .env if exists
if [ -f "$SCRIPT_DIR/.env" ]; then
  export $(grep -v '^#' "$SCRIPT_DIR/.env" | xargs)
fi

echo "🏠 Starting RemClub MVP..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 Admin Panel: http://localhost:8000/admin"
echo "🔑 Admin Password: ${ADMIN_TOKEN:-remclub-admin-secret-2026}"
echo "📡 API Base: http://localhost:8000"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cd "$SCRIPT_DIR/backend"
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
