#!/bin/bash
# Start OpenSimulator with REST console enabled
# Usage: ./start-opensim.sh

# Fix CRLF if present (common with Windows-originated scripts)
if file "$0" | grep -q "CRLF"; then
    echo "Fixing CRLF line endings..."
    sed -i 's/\r$//' "$0"
fi

cd ~/opensimulator/bin || exit 1

echo "Starting OpenSimulator with REST console..."
nohup /usr/bin/dotnet OpenSim.dll -console=rest > opensim.log 2>&1 &

echo "PID: $!"
echo "Waiting for startup..."
sleep 8

# Verify it's running
if curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9000/ 2>/dev/null | grep -q "200\|404"; then
    echo "OpenSimulator is running on port 9000"
else
    echo "Warning: Could not verify HTTP response. Check logs:"
    echo "  tail -f ~/opensimulator/bin/opensim.log"
fi

echo ""
echo "To check status: ~/.hermes/skills/opensim/opensim-mcp/scripts/opensim-status.sh"
echo "To stop: ~/.hermes/skills/opensim/opensim-mcp/scripts/stop-opensim.sh"
