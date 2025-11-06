#!/bin/bash
# Stop script for SulseAlert Agent
# Kills any process running on port 8080

PORT=8080

echo "Looking for process on port $PORT..."

PID=$(lsof -ti:$PORT)

if [ -z "$PID" ]; then
    echo "No process found running on port $PORT"
    exit 0
fi

echo "Found process $PID on port $PORT"
echo "Killing process..."
kill $PID

# Wait a moment and check if it's still running
sleep 1
if kill -0 $PID 2>/dev/null; then
    echo "Process still running, forcing kill..."
    kill -9 $PID
fi

echo "Process stopped successfully"

