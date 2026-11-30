#!/usr/bin/env python3
"""Console test commands for OpenSim - items that work without LSL."""

import os
import subprocess
import time

CONSOLE_USER = os.environ.get("OPENSIM_CONSOLE_USER", "")
CONSOLE_PASS = os.environ.get("OPENSIM_CONSOLE_PASS", "")

COMMANDS = [
    ("show version", "Check OpenSim version"),
    ("show uptime", "Server uptime"),
    ("show users", "Connected avatars"),
    ("show regions", "Region list"),
    ("show stats", "Performance stats"),
    ("scripts show", "Running scripts"),
    ("terrain show 128 128", "Terrain height at point"),
    ("config show", "Configuration dump"),
    ("land show", "Parcel information"),
    ("get log level", "Current log level"),
]

def run_command(cmd):
    result = subprocess.run(
        ["curl", "-s", "-X", "POST", "http://127.0.0.1:9000/StartSession/",
         "-d", f"USER={CONSOLE_USER}", "-d", f"PASS={CONSOLE_PASS}"],
        capture_output=True, text=True
    )
    session = result.stdout.split("<SessionID>")[1].split("<")[0]
    
    subprocess.run(
        ["curl", "-s", "-X", "POST", "http://127.0.0.1:9000/SessionCommand/",
         "-d", f"ID={session}", "-d", f"COMMAND={cmd}"]
    )
    time.sleep(0.5)
    result = subprocess.run(
        ["curl", "-s", f"http://127.0.0.1:9000/ReadResponses/{session}/"],
        capture_output=True, text=True
    )
    subprocess.run(
        ["curl", "-s", "-X", "POST", "http://127.0.0.1:9000/CloseSession/",
         "-d", f"ID={session}"]
    )
    return result.stdout

for cmd, desc in COMMANDS:
    print(f"\n{'='*60}")
    print(f"CMD: {cmd}")
    print(f"DESC: {desc}")
    print(run_command(cmd)[:500])