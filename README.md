# opensim-tools

OpenSimulator tools for asset creation, scripting, and server management.

## Dragging and dropping a 3d model file (STL) into your opensimulator world in Firestorm viewer:

![Dragging and dropping a 3d model file (STL) into your opensimulator world in Firestorm viewer](assets/drag-drop-stl-opensim-firestorm.gif)

Two main areas:

- **opensim-asset-creation** — LSL/OSSL scripts for in-world control (animations, particles, clothing, gestures, rezzing), BVH→animation batch converter, IAR builder, HTTP remote test harness
- **opensim-mcp** — MCP server controller: start/stop/restart scripts, LSL knowledge indexing, REST bridge helpers

## Structure

```
opensim-asset-creation/
  SKILL.md               # Full workflow documentation
  README-Setup.md        # Server setup guide
  scripts/
    master-controller.lsl  # Unified in-world controller (HTTP API, dialog menus, animations, particles, clothing, gestures)
    remote-http-test.py    # Python test harness — sends HTTP commands and verifies responses
    bvh_to_anim.py         # Convert BVH mocap files to OpenSim .anim format
    batch_bvh_to_anim.py   # Batch BVH conversion
    iar_builder.py         # Build and import IAR inventory archives
    *.lsl                  # Specialty scripts: particles, gestures, animations, rezzer, media, RLV
  references/
    lsl-script-fixes.md           # Common LSL errors and fixes
    opensim-library-assets.md     # Built-in library assets reference
    opensim-library-animations.md # Available animations reference
    iar-builder-reference.md      # IAR builder usage
    remote-http-test-pattern.md   # HTTP test patterns and REST bridge

opensim-mcp/
  SKILL.md               # MCP server management documentation
  scripts/
    start-opensim.sh      # Start OpenSim server
    stop-opensim.sh       # Stop OpenSim server
    restart-opensim.sh    # Restart OpenSim server
    opensim-status.sh     # Server health check
    start-mcp.sh          # Start the MCP REST bridge
    lsl-search.sh         # Search LSL function/event reference
    index-lsl.sh          # Index LSL documentation into SQLite
    create-prim.sh        # Create a prim via REST console
    opensim-asset-tool.py # Asset inspection utility
  references/
    opensim-mcp-rest-bridge.md  # REST bridge architecture
    commands.md                 # Console command reference
    lsl-functions.md            # LSL function catalog
    lsl-events-states.md        # LSL events and states
    prim-creation.md            # Prim creation via console
    opensim-library-assets.md   # Library asset listing
```

## Quick Start

### Scripts

Copy LSL scripts into an in-world prim's inventory via your viewer, or use the REST console:

```bash
# Load IAR with scripts into avatar inventory
python opensim-asset-creation/scripts/iar_builder.py import archive.iar FirstName LastName password
```

### HTTP Test Harness

```bash
python opensim-asset-creation/scripts/remote-http-test.py http://127.0.0.1:9000/lslhttp/<uuid>/
```

### Server Control

```bash
./opensim-mcp/scripts/start-opensim.sh
./opensim-mcp/scripts/opensim-status.sh
./opensim-mcp/scripts/stop-opensim.sh
```

## Prerequisites

- OpenSimulator 0.9.x (tested on 0.9.3.0 Nessie Release)
- Python 3.10+ for scripts
- `gh` CLI for GitHub operations (optional)

## License

MIT
