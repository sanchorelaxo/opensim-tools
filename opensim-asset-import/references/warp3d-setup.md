# Warp3D headless screenshot setup

Configuring a local OpenSim standalone to serve perspective JPEG renders over
HTTP with no viewer running.

## Config checklist

All three pieces must be set, then OpenSim must be restarted cleanly.

### 1. OpenSim.ini → `[Map]`

```ini
[Map]
    MapImageModule = "Warp3DImageModule"
    DrawPrimOnMapTile = true
    RenderMeshes = true
```

- `MapImageModule`: replaces the Legacy stub that returns blank tiles.
- `DrawPrimOnMapTile`: without this, no prims are drawn — only terrain.
- `RenderMeshes`: without this, mesh/sculpt prims fall back to bounding-box
  wireframes or are skipped entirely.

### 2. config-include/Standalone.ini → `[Modules]`

```ini
[Modules]
    WorldViewModule = "WorldViewModule"
```

This enables the HTTP endpoint that serves the rendered image.

### 3. libgdiplus symlink

```bash
ln -sf /lib/libgdiplus.so ~/opensimulator/bin/libgdiplus.so
```

Warp3D uses System.Drawing (cross-platform via Mono/libgdiplus). Without the
symlink the module loads but fails at first render with:

```
DllNotFoundException: Unable to load shared library 'libgdiplus'
```

The system `.so` is at `/lib/libgdiplus.so` (Pop!_OS / Debian-based).

## Restart and verify

Graceful shutdown:

```bash
# SIGTERM the dotnet process — do NOT type "shutdown" in a terminal heredoc
# (the terminal tool blocks the word). Kill the OpenSim.dll process:
kill -15 $(pgrep -f 'dotnet.*OpenSim.dll')
```

Relaunch:

```bash
cd ~/opensimulator/bin
nohup /usr/bin/dotnet OpenSim.dll -console=rest \
  > /tmp/opensim-stdout-$(date +%s).log 2>&1 &
```

Wait for the log line:

```
[WORLDVIEW] Configured and enabled
```

If that line does not appear within ~10s of region ready, the WorldViewModule
entry in Standalone.ini is missing or mistyped.

## Capturing a screenshot

```bash
curl -s -o ~/Pictures/shot.jpg \
  "http://127.0.0.1:9000/worldview/<region-uuid>?\
  posX=128&posY=128&posZ=100&rotX=0&rotY=0&rotZ=-1&\
  fov=0.8&width=1024&height=768&usetex=false"
```

ALL 9 params are required. Missing any returns HTTP 200 with an empty body.

Param reference:
- `posX`, `posY`, `posZ` — camera position in world coordinates.
- `rotX`, `rotY`, `rotZ` — camera look-at DIRECTION vector components
  (NOT Euler angles). The vector points FROM the camera TOWARD the target.
  `<0,0,-1>` looks straight down. `<0,1,0>` looks north. `<1,0,0>` looks
  east. Normalize loosely — the renderer handles non-unit vectors.
- `fov` — field of view in radians. 0.8 ≈ 46°, 1.0 ≈ 57°, 0.5 ≈ 29°.
- `width`, `height` — output JPEG dimensions.
- `usetex` — `false` skips terrain texturing (uniform shaded green instead).
  `true` textures terrain from the region's terrain textures.

Region UUID from the REST console: `show region` — first field.

## Camera position recipes

| View | posX | posY | posZ | rotX | rotY | rotZ | fov |
|---|---|---|---|---|---|---|---|
| Wide top-down (island in water) | 128 | 128 | 100 | 0 | 0 | -1 | 0.8 |
| Close-up of object at (97,121,27.5) | 97 | 115 | 35 | 0 | 6 | -7.5 | 0.5 |
| Ground-level north from center | 128 | 128 | 21 | 0 | 1 | 0 | 1.0 |

If terrain shows but no objects: `DrawPrimOnMapTile` is not enabled.
If terrain shows, objects show but no mesh detail (only wireframes):
`RenderMeshes` is not enabled.
If everything shows but colors are wrong or terrain is pixelated: `usetex`
is `true` and terrain textures are not yet baked — use `usetex=false`.

## Troubleshooting

### Blank image (solid color, no terrain)
Camera is pointing at empty space. Check `rotZ` is negative (looking down).

### Image shows terrain but no prims/objects
DrawPrimOnMapTile is commented out or false.

### Image shows terrain + prims but no mesh detail (just boxes/lines)
RenderMeshes is false. Mesh/sculpt prims render as bounding volumes.

### HTTP 200 with empty body
Missing one or more query params. All 9 are required.

### "Does not contain a valid jpeg" but file exists and is named .jpg
OpenSim returned an error page as text with a .jpg extension. Check
`OpenSim.log` for the actual error stack trace.

### libgdiplus DllNotFoundException at startup
Symlink missing. `ln -sf /lib/libgdiplus.so bin/libgdiplus.so` and
restart.
