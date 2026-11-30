---
name: "opensim-mcp"
description: "Control OpenSimulator via MCP — start/stop the simulator, manage regions, terrain, users, and assets through REST console commands. Use when starting OpenSim, running console commands, querying world state, or debugging MCP connectivity."
version: "1.0.0"
category: "gaming"
license: "MIT"
author: "User"
metadata:
  hermes:
    tags: [opensim, mcp, console, rest, region-management, terrain]
    related_skills: [opensim-asset-creation, opensim-lsl-pitfalls]
---

# OpenSimulator MCP Server Skill

Controls OpenSimulator via REST console. The MCP server translates tool calls into OpenSim console commands via HTTP.

## Quick Start

```bash
# Start OpenSimulator
cd ~/opensimulator/bin && /usr/bin/dotnet OpenSim.dll -console=rest &

# Start MCP bridge
~/.hermes/skills/opensim/opensim-mcp/scripts/start-mcp.sh
```

**Critical:** The MCP server entry point is `opensim_mcp.server:main` — NOT `python -m opensim_mcp` (fails with `No module named opensim_mcp.__main__`).

## MCP Tools

| Tool | Use for |
|------|---------|
| `get(command, args="")` | Read-only queries: show, info, stats |
| `set(command, args="")` | Mutations: create, delete, save, load, restart |
| `run(command)` | Any raw console command |

### Common Commands

**Server:** `get("show version")`, `get("show uptime")`, `get("show stats")`
**Regions:** `get("show regions")`, `set("change region", "Name")`, `set("create region", "NewRegion Regions/NewRegion.ini")`
**Terrain:** `set("terrain load", "file.png")`, `set("terrain save", "file.png")`, `get("terrain show", "128 128")`
**Archives:** `set("save oar", "backup.oar")`, `set("load oar", "backup.oar")`
**Users:** `get("show users", "full")`, `set("alert", "message")`, `set("kick user", "First Last reason")`
**Scripts:** `set("scripts stop")`, `set("scripts start")`, `get("scripts show")`
**Config:** `get("config show")`, `get("config get", "Network")`, `set("config set", "Section Key Value")`
**Shutdown:** `set("quit")` or `set("shutdown")`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENSIM_PATH` | `~/opensimulator` | OpenSim installation |
| `OPENSIM_CONSOLE_URL` | `http://127.0.0.1:9000` | REST console URL |
| `OPENSIM_CONSOLE_USER` | `Test` | REST console username |
| `OPENSIM_CONSOLE_PASS` | `secret` | REST console password |

## What This MCP CANNOT Do

**Console-based object creation does NOT work.** `load xml2` silently fails — no error, but no object appears. Use viewer to create prims or `llRezObject()` in an LSL script inside a rezzer prim.

## Troubleshooting

See `references/troubleshooting.md` for:
- LSL compile errors (no `break`, `llClamp`, `llStringTrim`, `llGetInventoryType(name, type)`)
- Session-based curl fallback when MCP fails
- Port 9000 occupied after crash / two dotnet processes coexistence
- opensim.sh CRLF fix
- `llRequestURL()` denied — `ExternalHostNameForLSL` fix
- `load xml2` silently drops objects — UUID/wrapper element format requirements

## LSL Knowledge Base

```bash
# Search LSL docs
~/.hermes/skills/opensim/opensim-mcp/scripts/lsl-search.sh "llRezObject"
~/.hermes/skills/opensim/opensim-mcp/scripts/lsl-search.sh --fn llSetScale
~/.hermes/skills/opensim/opensim-mcp/scripts/lsl-search.sh --event timer
```

Reference files in `references/`:
- `lsl-functions.md` — 204 LSL functions with signatures
- `lsl-events-states.md` — All events and state mechanics
- `commands.md` — OpenSim console command reference
- `opensim-library-assets.md` — Built-in library animations/gestures with test script
- `opensim-mcp-rest-bridge.md` — MCP REST bridge debugging, session curl fallback
- `ariadne4j-params.md` — Ariadne4j asset editor params (particles, RLV, animations, chat channels, attachment points)

## Verification

- [ ] `curl http://127.0.0.1:9000/` returns 200
- [ ] `get("show version")` returns OpenSim version
- [ ] `get("show users")` shows connected avatars
- [ ] `set("terrain save", "test.png")` creates a terrain file
- [ ] MCP tools work after OpenSim restart (restart MCP if port 9000 was rebound)