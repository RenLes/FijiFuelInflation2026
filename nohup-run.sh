#!/bin/bash
# nohup-run.sh – Fiji Fuel Inflation Server launcher for Vast.ai
# Keeps server alive even when SSH/terminal connection drops
#
# Usage: chmod +x nohup-run.sh && ./nohup-run.sh

echo "Starting Fiji Fuel Inflation Server (nohup mode)..."
echo "Logs will be written to vast.log"
echo "Use 'tail -f vast.log' to monitor output"
echo ""

nohup python server.py > vast.log 2>&1 &
SERVER_PID=$!

echo "Server started with PID: $SERVER_PID"
echo "PID saved to server.pid"
echo "$SERVER_PID" > server.pid
echo ""
echo "To stop: kill \$(cat server.pid)"
echo "To monitor: tail -f vast.log"
