#!/bin/bash
# Gracefully shutdown OpenSimulator via REST console
# Usage: ./stop-opensim.sh

OPENSIM_CONSOLE_URL="${OPENSIM_CONSOLE_URL:-http://127.0.0.1:9000}"
OPENSIM_CONSOLE_USER="${OPENSIM_CONSOLE_USER:-Test}"
OPENSIM_CONSOLE_PASS="${OPENSIM_CONSOLE_PASS:-secret}"

# Check if OpenSim is running
if ! curl -s -o /dev/null http://127.0.0.1:9000/; then
    echo "OpenSimulator does not appear to be running on port 9000"
    exit 1
fi

echo "Sending quit command to OpenSimulator REST console..."

# Start session and get session ID
response=$(curl -s -X POST "${OPENSIM_CONSOLE_URL}/StartSession/" \
    -d "USER=${OPENSIM_CONSOLE_USER}" \
    -d "PASS=${OPENSIM_CONSOLE_PASS}")

session_id=$(echo "$response" | grep -oP '<SessionID>\K[^<]+')

if [ -z "$session_id" ]; then
    echo "Failed to get session ID. Response:"
    echo "$response"
    exit 1
fi

echo "Session ID: $session_id"

# Send quit command
curl -s -X POST "${OPENSIM_CONSOLE_URL}/SessionCommand/" \
    -d "ID=${session_id}" \
    -d "COMMAND=quit" > /dev/null

sleep 1

# Close session
curl -s -X POST "${OPENSIM_CONSOLE_URL}/CloseSession/" \
    -d "ID=${session_id}" > /dev/null

echo "Quit command sent. OpenSimulator should be shutting down."
echo "Check: tail ~/opensimulator/bin/opensim.log"