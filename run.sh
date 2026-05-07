#!/bin/bash
# Run Script - Start the PDF Intelligence System

# Set environment variables
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Check for API key
if [ -z "$GEMINI_API_KEY" ]; then
    if [ -f .env ]; then
        source .env
    fi
fi

# Default port
PORT=${PORT:-8000}

# Start the server
echo "Starting PDF Intelligence System..."
echo "API will be available at http://localhost:$PORT"
echo "Docs at http://localhost:$PORT/docs"
echo ""

cd app
uvicorn main:app --host 0.0.0.0 --port $PORT --reload
