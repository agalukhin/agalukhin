#!/bin/bash

echo "Starting Sports Betting Monitor..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Error: Virtual environment not found. Please run setup.sh first."
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env exists
if [ ! -f .env ]; then
    echo "Warning: .env file not found. Using defaults."
fi

# Start the application
echo "Starting backend server and scheduler..."
python main.py
