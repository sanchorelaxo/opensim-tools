#!/bin/bash
# Restart OpenSimulator - stop then start
# Usage: ./restart-opensim.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Restarting OpenSimulator..."
echo ""

echo "Step 1: Stopping..."
"$SCRIPT_DIR/stop-opensim.sh"
sleep 3

echo ""
echo "Step 2: Starting..."
"$SCRIPT_DIR/start-opensim.sh"