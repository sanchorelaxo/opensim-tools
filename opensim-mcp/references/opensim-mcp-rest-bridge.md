# OpenSim MCP Server — REST Bridge Pattern

## What makes opensim-mcp different

Most bridge MCP servers connect via a **socket** (Blender addon socket, TouchDesigner port 9876, etc.). OpenSim's MCP server uses a **REST/HTTP bridge** — it translates MCP tool calls into HTTP POST requests to OpenSim's built-in REST console.

```
MCP Client → opensim-mcp → HTTP POST → OpenSim REST Console (port 9000)
```

This matters for deployment because:
- The "start order" is the same (external app first, MCP bridge second) but enforced differently
- The external app exposes an HTTP endpoint, not a raw socket
- Configuration is URL + auth credentials, not host/port

## Architecture

```
OpenSimulator (dotnet process)
  └── REST Console (http_listener_port = 9000)
      ├── Auth: USER/PASS (from OpenSim.ini [Network] section)
      └── Commands: any console command via /SessionCommand/ endpoint

opensim-server-mcp (Python bridge)
  └── Receives MCP tool calls → translates to HTTP REST calls → parses XML response → returns to MCP client
```

## Deployment Steps (restated for this pattern)

### 1. Start OpenSim with REST console enabled

```bash
cd ~/opensimulator/bin
# Option A: using opensim.sh wrapper (CRLF-fix first if needed)
sed -i 's/\r$//' opensim.sh && chmod +x opensim.sh
./opensim.sh -console=rest &

# Option B: direct dotnet (avoids opensim.sh issues)
# opensim.sh only works from bin/ dir due to relative path — use direct form instead
/usr/bin/dotnet OpenSim.dll -console=rest &
```

**Critical fix — CRLF line endings in opensim.sh:**
The script is often shipped with CRLF from Windows/mixed origins. This causes:
```
/bin/bash: ./opensim.sh: cannot execute: required file not found
```
Fix: `sed -i 's/\r$//' ~/opensimulator/bin/opensim.sh && chmod +x ~/opensimulator/bin/opensim.sh`

**Critical fix — opensim.sh uses relative path:**
`dotnet OpenSim.dll` only works when `cd`'d into `bin/`. The direct form `dotnet OpenSim.dll -console=rest` from bin/ works. Or invoke with absolute path: `/usr/bin/dotnet /home/user/opensimulator/bin/OpenSim.dll -console=rest`

### 2. Verify OpenSim REST console is listening

```bash
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9000/
# Expected: 404 (REST endpoint exists but returns 404 for GET to root)
# StartSession returns XML with SessionID on valid auth
curl -s -X POST http://127.0.0.1:9000/StartSession/ -d "USER=Test" -d "PASS=secret"
```

### 3. Configure OpenSim REST auth

In `~/opensimulator/bin/OpenSim.ini`:
```ini
[Network]
ConsoleUser = "Test"
ConsolePass = "secret"        ; plain text in config (OpenSim limitation)
ConsolePort = 9000
```

### 4. Install MCP server (same venv pattern as socket bridges)

```bash
# Repo is in ~/Documents/git/opensim-server-mcp/
# Symlink into skill directory
ln -sf ~/Documents/git/opensim-server-mcp ~/.hermes/skills/opensim/opensim-mcp/opensim-server-mcp

# Recreate venv if broken (repo ships .venv without pip)
python3 -m venv ~/.hermes/skills/opensim/opensim-mcp/.venv
.venv/bin/python3 -m pip install -e .
```

### 5. Register in config.yaml

```yaml
mcp_servers:
  opensim:
    command: /home/user/.hermes/skills/opensim/opensim-mcp/.venv/bin/python3
    args:
      - /home/user/opensim-mcp/opensim_mcp/server.py
    env:
      OPENSIM_PATH: /home/user/opensimulator
      OPENSIM_CONSOLE_URL: http://127.0.0.1:9000
      OPENSIM_CONSOLE_USER: Test
      OPENSIM_CONSOLE_PASS: secret
```

### 6. Start MCP bridge (AFTER OpenSim is running)

```bash
# Now that port 9000 has an HTTP server listening
.venv/bin/python3 opensim_mcp/server.py &
```

## Startup Order (enforced)

For REST bridges: **OpenSim (HTTP server) must start first**, then the MCP bridge.

```bash
# Correct order:
1. dotnet OpenSim.dll -console=rest   # starts HTTP listener on 9000
2. python3 server.py                   # connects to HTTP, handles MCP calls

# Wrong order — MCP bridge will fail auth/connection immediately
```

## What opensim-mcp CAN do

| Operation | How |
|-----------|-----|
| Query world state | `get("show users full")` → avatar names, positions, viewers |
| Query region info | `get("show region")` → prim count, scripts, water height |
| Terrain operations | `set("terrain save/load", "filename")` |
| OAR/IAR archives | `set("save oar/load oar", "archive.oar")` |
| Config management | `get("config show")` / `set("config set", "Section Key Value")` |
| Script control | `set("scripts stop/start/suspend/resume")` |
| User management | `set("kick user")`, `set("alert")`, `set("teleport user")` |
| Object management | `get("show object name")` / `set("delete object name")` |

## What opensim-mcp CANNOT do

**No object creation via console.** OpenSim's REST console has no `create object` or `create prim` command. This is a fundamental architectural constraint:

```bash
# This returns "Invalid command":
set("create object", ...)

# Workaround: use an LSL script with llRezObject()
# 1. Create a prim in-world via viewer (right-click → Create)
# 2. Put an LSL script in the prim that calls llRezObject()
# 3. The script rezzes new objects from the prim's inventory
# 4. LSL scripts can set scale, color, rotation on rezzed objects
```

Key LSL functions for programmatic object creation:
- `llRezObject(string inventory, vector pos, vector vel, rotation rot, integer param)` — rez from inventory
- `llSetScale(vector scale)` — resize after rez (on_rez event)
- `llSetColor(vector color, integer face)` — recolor after rez
- `llSetRot(rotation rot)` — rotate after rez

## Key difference from socket bridges

| Aspect | Socket Bridge (Blender) | REST Bridge (OpenSim) |
|--------|------------------------|----------------------|
| Transport | Raw TCP socket | HTTP REST |
| Connection | Bridge connects to app's socket server | Bridge connects to app's HTTP endpoint |
| Protocol | Custom binary or text protocol | HTTP POST/GET with XML responses |
| Auth | None (local socket) | USER/PASS in OpenSim.ini |
| Discovery | Port scan or fixed port | Fixed URL (http://127.0.0.1:9000) |
| Startup | App socket must be listening first | Same — HTTP endpoint must be up first |

## Debugging REST bridge failures

```bash
# Test OpenSim REST console directly
SESSION=$(curl -s -X POST http://127.0.0.1:9000/StartSession/ \
  -d "USER=Test" -d "PASS=secret" | grep -oP '<SessionID>\K[^<]+')
curl -s -X POST "http://127.0.0.1:9000/SessionCommand/" \
  -d "ID=$SESSION" -d "COMMAND=show users"
curl -s -X POST "http://127.0.0.1:9000/ReadResponses/$SESSION/"
curl -s -X POST http://127.0.0.1:9000/CloseSession/ -d "ID=$SESSION"
```

If StartSession returns error: OpenSim.ini auth is wrong.
If SessionCommand returns empty: command was accepted but no output yet.
If ReadResponses returns empty: command still processing (rare).

## Reference

- OpenSim REST Console docs: https://opensimulator.dev/wiki/REST
- opensim-server-mcp repo: https://github.com/sanchorelaxo/opensim-server-mcp
- LSL reference: `~/.hermes/skills/opensim/opensim-mcp/references/lsl-functions.md`