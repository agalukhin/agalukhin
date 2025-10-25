#!/bin/bash

echo "Starting Sports Betting Monitor Web Interface..."
echo ""
echo "Open your browser at: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python3 -m http.server 3000
