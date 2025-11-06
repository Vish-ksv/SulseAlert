#!/bin/bash
# Local development runner script for SulseAlert Agent
# This script ensures the app runs correctly with proper Python path setup

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "Warning: Virtual environment not activated."
    echo "Run: source venv/bin/activate"
    exit 1
fi

# Set PYTHONPATH to include project root
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Run the application
python -m src.main

