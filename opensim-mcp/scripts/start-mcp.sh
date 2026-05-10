#!/bin/bash
# Start the OpenSim MCP server
# Requires OpenSimulator to be running first with REST console enabled

OPENSIM_MCP_VENV="${HOME}/Documents/git/opensim-server-mcp/.venv"

if [ ! -f "${OPENSIM_MCP_VENV}/bin/opensim-mcp" ]; then
    echo "ERROR: MCP server not found at ${OPENSIM_MCP_VENV}/bin/opensim-mcp"
    echo "Make sure opensim-server-mcp is properly installed"
    exit 1
fi

echo "Starting OpenSim MCP server..."
echo "Using venv: ${OPENSIM_MCP_VENV}"
echo ""

# Set environment
export OPENSIM_PATH="${HOME}/opensimulator"
export OPENSIM_CONSOLE_URL="http://127.0.0.1:9000"
export OPENSIM_CONSOLE_USER="Test"
export OPENSIM_CONSOLE_PASS="secret"

# Check if OpenSim is running first
if ! curl -s -o /dev/null http://127.0.0.1:9000/ 2>/dev/null; then
    echo "WARNING: OpenSimulator REST console not responding on port 9000"
    echo "Start OpenSim first with:"
    echo "  ~/.hermes/skills/opensim/opensim-mcp/scripts/start-opensim.sh"
    echo ""
    echo "Press Ctrl+C to cancel, or Enter to continue anyway..."
    read -t 5 && echo "Continuing..."
fi

# Run MCP server
exec "${OPENSIM_MCP_VENV}/bin/opensim-mcp"