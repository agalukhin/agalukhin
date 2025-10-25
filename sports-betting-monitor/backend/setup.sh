#!/bin/bash

echo "=================================="
echo "Sports Betting Monitor - Setup"
echo "=================================="

# Check Python version
echo ""
echo "Checking Python version..."
python3 --version

if [ $? -ne 0 ]; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Setup .env file
echo ""
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo ".env file created. Please edit it with your settings."
else
    echo ".env file already exists."
fi

# Initialize database
echo ""
echo "Initializing database..."
python -c "from models import init_db; init_db(); print('Database initialized successfully!')"

echo ""
echo "=================================="
echo "Setup completed successfully!"
echo "=================================="
echo ""
echo "To start the application:"
echo "  1. Activate virtual environment: source venv/bin/activate"
echo "  2. Edit .env file with your settings"
echo "  3. Run: python main.py"
echo ""
echo "To open the web interface:"
echo "  Open frontend/index.html in your browser"
echo "  Or run: cd ../frontend && python -m http.server 3000"
echo ""
