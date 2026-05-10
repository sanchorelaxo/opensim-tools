#!/bin/bash
# Check OpenSimulator status
# Usage: ./opensim-status.sh

OPENSIM_CONSOLE_URL="${OPENSIM_CONSOLE_URL:-http://127.0.0.1:9000}"
OPENSIM_CONSOLE_USER="${OPENSIM_CONSOLE_USER:-Test}"
OPENSIM_CONSOLE_PASS="${OPENSIM_CONSOLE_PASS:-secret}"

echo "=== OpenSimulator Status ==="
echo ""

# Check if port is listening
if curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9000/ 2>/dev/null | grep -q "200"; then
    echo "✓ REST console is responding on port 9000"
    
    # Try to get info
    echo ""
    echo "Fetching server info..."
    
    # Start session
    response=$(curl -s -X POST "${OPENSIM_CONSOLE_URL}/StartSession/" \
        -d "USER=${OPENSIM_CONSOLE_USER}" \
        -d "PASS=${OPENSIM_CONSOLE_PASS}" 2>/dev/null)
    
    session_id=$(echo "$response" | grep -oP '<SessionID>\K[^<]+' 2>/dev/null)
    
    if [ -n "$session_id" ]; then
        # Send show info command
        result=$(curl -s -X POST "${OPENSIM_CONSOLE_URL}/SessionCommand/" \
            -d "ID=${session_id}" \
            -d "COMMAND=show info" 2>/dev/null)
        
        sleep 0.5
        
        # Read response
        responses=$(curl -s -X POST "${OPENSIM_CONSOLE_URL}/ReadResponses/${session_id}/" 2>/dev/null)
        
        echo "$responses"
        
        # Close session
        curl -s -X POST "${OPENSIM_CONSOLE_URL}/CloseSession/" -d "ID=${session_id}" > /dev/null 2>&1
    else
        echo "Could not authenticate with REST console"
        echo "Response: $response"
    fi
else
    echo "✗ OpenSimulator REST console is NOT running on port 9000"
    echo ""
    echo "To start: ~/.hermes/skills/opensim/opensim-mcp/scripts/start-opensim.sh"
    exit 1
fi

echo ""
echo "=== Process Check ==="
if pgrep -f "dotnet OpenSim" > /dev/null; then
    echo "✓ OpenSim process is running"
    pgrep -fa "dotnet OpenSim" | head -1
else
    echo "✗ No OpenSim process found"
fi