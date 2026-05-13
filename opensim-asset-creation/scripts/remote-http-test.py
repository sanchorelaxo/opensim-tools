#!/usr/bin/env python3
"""
Remote HTTP Test for OpenSim master-controller.lsl
Sends commands via HTTP POST with 12-second pauses between types.
Library items are dynamically discovered - no hardcoded names needed.
"""

import requests
import time
import sys
import json

# Configuration
# NOTE: URL changes each time the script restarts. Pass via command line or interactive prompt.
# Current active URL (from last session): http://127.0.0.1:9000/lslhttp/dea8861b-2eb7-45f8-bca4-a4ff7662bdb9/
CONTROLLER_URL = ""  # Set via command line or interactively
PAUSE_BETWEEN_TYPES = 12  # seconds
PAUSE_BETWEEN_ITEMS = 2   # seconds between items within a type

# Particle presets (from http://xahlee.org/sl/sl/ls-particles.html)
PARTICLES = ["beacon", "firework", "sparkler", "sprinkler", "trail"]

# Sample items to test - master-controller should find these in Library
# Using only confirmed items from the inventory XML files
ANIMATIONS = [
    "handshake", "tpose", "tpose2", "windsurf_left", 
    "bouncy_ball_left", "bouncy_ball_right", "bouncy_ball_run", 
    "bouncy_ball_super", "bouncy_ball_walk", "give_and_handshake", "place_marker"
]

GESTURES = [
    "can we move along?", "clap", "dance1", "dance2", "dance3",
    "definitely YES", "LOL", "me!", "no", "not sure",
    "raise hand", "suprised", "take it outside", "Wave", "whoohoo!", "wink!"
]

TEXTURES = [
    "brick2_256", "brick1_256", "cedar", "cement_block", "cobbles",
    "creambrick", "fgrass", "granite", "grass", "gravel", "greybrick"
]

CLOTHING = ["Pants", "Shirt", "Shoes", "Jacket", "Skirt"]

BODYPARTS = ["Default Eyes", "Hair", "Shape", "Skin", "Tattoo", "Alpha"]

# Additional HTTP commands to test (no item names needed)
UTILITY_COMMANDS = [
    ("stop", ""),        # Stop current animation
    ("partoff", ""),     # Disable particles
    ("status", ""),      # Show all settings
    ("list", ""),        # List all items in controller inventory
    ("stop", ""),        # Again to confirm repeatability
]


def send_command(url, cmd, arg="", callback=""):
    """Send HTTP command to the master-controller via POST"""
    if not url:
        print(f"  [SKIP] {cmd}:{arg} - no URL configured")
        return False
    
    try:
        data = {"cmd": cmd, "arg": arg}
        if callback:
            data["cb"] = callback
        
        resp = requests.post(url, data=data, timeout=10)
        text = resp.text.strip()[:500] if resp.text else ""
        print(f"  [OK] {cmd} '{arg}' -> {resp.status_code} {text}")
        return True
    except Exception as e:
        print(f"  [FAIL] {cmd} '{arg}' -> {e}")
        return False


def query_inventory(url):
    """Send 'list' command and display available inventory"""
    print(f"\n{'='*60}")
    print("QUERYING CONTROLLER INVENTORY")
    print(f"{'='*60}")
    
    if not url:
        print("[SKIP] No URL configured")
        return
    
    try:
        resp = requests.post(url, data={"cmd": "list"}, timeout=10)
        text = resp.text.strip()
        print(f"Status: {resp.status_code}")
        print(f"Inventory:\n{text}")
    except Exception as e:
        print(f"[FAIL] Could not reach controller: {e}")


def test_type(url, name, items, cmd_prefix=""):
    """Test all items of a specific type with 12-second pauses after each type"""
    print(f"\n{'='*60}")
    print(f"TESTING: {name.upper()} ({len(items)} items)")
    print(f"{'='*60}")
    
    for i, item in enumerate(items):
        print(f"\n  [{i+1}/{len(items)}] {item}")
        cmd = cmd_prefix if cmd_prefix else name
        send_command(url, cmd, item)
        if i < len(items) - 1:
            time.sleep(PAUSE_BETWEEN_ITEMS)
    
    print(f"\n  --- {name} complete, pausing {PAUSE_BETWEEN_TYPES}s ---\n")
    time.sleep(PAUSE_BETWEEN_TYPES)


def interactive_mode():
    """Prompt for URL if not provided"""
    global CONTROLLER_URL
    print("\n" + "="*60)
    print("OpenSim Asset Test - Interactive Mode")
    print("="*60)
    print("\nEnter the HTTP URL from your master-controller.lsl:")
    print("(It looks like: http://127.0.0.1:9000/lslhttp/...)")
    print("\nThe script will say in local chat: 'Remote controller active at: <URL>'")
    url = input("\nURL: ").strip()
    if url:
        CONTROLLER_URL = url


def main():
    global CONTROLLER_URL
    
    list_only = False
    
    # Parse command line args
    if len(sys.argv) > 1:
        if sys.argv[1] == "--help":
            print("Usage: python3 remote-http-test.py [--list] [controller_url]")
            print("\nTests OpenSim master-controller.lsl via HTTP.")
            print("12-second pauses between asset types.")
            print("\nOptions:")
            print("  --list    Query controller inventory first, then exit")
            print("\nExamples:")
            print("  python3 remote-http-test.py http://127.0.0.1:9000/lslhttp/abc123")
            print("  python3 remote-http-test.py --list")
            print("  python3 remote-http-test.py  # interactive mode")
            sys.exit(0)
        
        # Check for --list flag
        arg_idx = 1
        if sys.argv[arg_idx] == "--list":
            list_only = True
            arg_idx += 1
        
        # Remaining args: optional URL
        if arg_idx < len(sys.argv):
            CONTROLLER_URL = sys.argv[arg_idx]
    
    if not CONTROLLER_URL:
        interactive_mode()
    
    if not CONTROLLER_URL:
        print("Error: No controller URL provided")
        sys.exit(1)
    
    print(f"\nRemote HTTP Test for OpenSim")
    print(f"Controller URL: {CONTROLLER_URL}")
    print(f"Pause between types: {PAUSE_BETWEEN_TYPES}s")
    print(f"Pause between items: {PAUSE_BETWEEN_ITEMS}s")
    
    if list_only:
        query_inventory(CONTROLLER_URL)
        print("\n[--list mode] Inventory query complete. Exiting.")
        sys.exit(0)
    print(f"\nStarting test sequence...")
    
    # Initial connectivity check
    print("\n[INIT] Testing connectivity...")
    send_command(CONTROLLER_URL, "ping")
    time.sleep(3)
    
    # Test animations (12 second pause after)
    test_type(CONTROLLER_URL, "anim", ANIMATIONS)
    
    # Test gestures (12 second pause after)
    test_type(CONTROLLER_URL, "gesture", GESTURES)
    
    # Test particles (12 second pause after)
    print(f"\n{'='*60}")
    print(f"TESTING: PARTICLES ({len(PARTICLES)} presets)")
    print(f"{'='*60}")
    print("Particle presets use DURATIONS ≥ 3 seconds:")
    for i, p in enumerate(PARTICLES):
        print(f"\n  [{i+1}/{len(PARTICLES)}] {p}")
        send_command(CONTROLLER_URL, "particle", p)
        if i < len(PARTICLES) - 1:
            time.sleep(PAUSE_BETWEEN_ITEMS)
    print(f"\n  --- particles complete, pausing {PAUSE_BETWEEN_TYPES}s ---\n")
    time.sleep(PAUSE_BETWEEN_TYPES)
    
    # Test textures (12 second pause after)
    test_type(CONTROLLER_URL, "texture", TEXTURES)
    
    # Test clothing (12 second pause after)
    test_type(CONTROLLER_URL, "wear", CLOTHING)
    
    # Test body parts (12 second pause after)
    test_type(CONTROLLER_URL, "bodypart", BODYPARTS)
    
    # Test utility commands (stop, status, list, etc.)
    print(f"\n{'='*60}")
    print(f"TESTING: UTILITY COMMANDS (no items)")
    print(f"{'='*60}")
    for i, (cmd, arg) in enumerate(UTILITY_COMMANDS):
        print(f"\n  [{i+1}/{len(UTILITY_COMMANDS)}] {cmd}")
        send_command(CONTROLLER_URL, cmd, arg)
        if i < len(UTILITY_COMMANDS) - 1:
            time.sleep(PAUSE_BETWEEN_ITEMS)
    print(f"\n  --- utility complete ---\n")
    time.sleep(5)
    
    print("\n" + "="*60)
    print("TEST SEQUENCE COMPLETE")
    print("="*60)
    print("\nVisual results to verify:")
    print("  [Animations] - Avatar should play each animation sequence")
    print("  [Gestures]  - Avatar should trigger each gesture (emotes)")  
    print("  [Particles] - Prim should emit particles for 3-8 seconds")
    print("  [Textures]  - Prim should change to each texture pattern")
    print("  [Clothing]  - Avatar should wear items (HUD attachment)")
    print("  [BodyParts] - Avatar appearance should change")
    print("  [Utility]   - stop, partoff, status, list should respond")
    print("\nAlternate test via curl (paste in terminal):")
    print(f"  curl -X POST {CONTROLLER_URL} -d 'cmd=anim&arg=handshake'")
    print(f"  curl -X POST {CONTROLLER_URL} -d 'cmd=wear&arg=Pants'")
    print(f"  curl -X POST {CONTROLLER_URL} -d 'cmd=bodypart&arg=Default Eyes'")
    print(f"  curl -X POST {CONTROLLER_URL} -d 'cmd=particle&arg=fire'")
    print(f"  curl -X POST {CONTROLLER_URL} -d 'cmd=status'")
    print(f"  curl -X POST {CONTROLLER_URL} -d 'cmd=stop'")


if __name__ == "__main__":
    main()