# Remote HTTP Trigger Pattern for OpenSim

## Problem

Testing library animations, gestures, particles, textures, and clothing visually in-world required manual interaction. A remote HTTP trigger allows automated sequential testing with 12-second observation pauses between asset types.

## Solution

**Two-part system:**
1. `master-controller.lsl` — receives HTTP commands via `osRequestURL()`, triggers in-world effects
2. `remote-http-test.py` — Python script sends HTTP commands with systematic delays

## master-controller.lsl HTTP Interface

The script calls `osRequestURL([])` on initialization. When granted, the URL is announced on channel -800 in local chat:

```
Remote HTTP URL: http://127.0.0.1:9000/lslhttp/...
```

### HTTP Commands (POST form-encoded)

| Command | Parameters | Description |
|---------|------------|-------------|
| `anim` | `arg=<animation-name>` | Play animation from inventory |
| `gesture` | `arg=<gesture-name>` | Activate gesture |
| `texture` | `arg=<texture-name>` | Apply texture to prim (ALL_SIDES) |
| `particle` | `arg=<preset-name>` | Apply particle preset |
| `wear` | `arg=<clothing-name>` | Wear clothing item |
| `bodypart` | `arg=<bodypart-name>` | Wear body part |
| `stop` | — | Stop current animation |
| `partoff` | — | Stop particles (`llParticleSystem([])`) |
| `ping` | — | Health check → returns "PONG" |
| `status` | — | Returns `Anim=<name> Sound=<name> Texture=<name> Particles=<0\|1>` |
| `list` | — | Lists all available animations and gestures in inventory |
| `help` | — | Returns command reference |

### Optional Callback URL

Include `cb=<url>` parameter to receive async error notification:
```
POST http://127.0.0.1:9000/lslhttp/... cmd=anim&arg=handshake&cb=http://localhost:9001/callback
```

If the command fails (item not found), the controller POSTs the error to `cb`.

## Python Test Script

```bash
python ~/.hermes/skills/opensim/opensim-asset-creation/scripts/remote-http-test.py <http-url>
```

### Test Sequence (12-second pauses between types)

```
ANIMATIONS:  handshake, tpose, tpose2, windsurf_left, bouncy_ball_left,
             bouncy_ball_right, bouncy_ball_run, bouncy_ball_super,
             bouncy_ball_walk, give_and_handshake, place_marker
[12 second pause]
GESTURES:    can we move along?, clap, dance1, dance2, dance3,
             definitely YES, LOL, me!, no, not sure, raise hand,
             surprised, take it outside, Wave, whoohoo!, wink!
[12 second pause]
PARTICLES:   smoke(4s), fire(2s), fountain(4s), bubble(3s),
             sparkle(2s), magic(2s), heart(3s)
[12 second pause]
TEXTURES:    brick2_256, brick1_256, cedar, cement_block, cobbles,
             creambrick, fgrass, granite, gravel, greybrick
[12 second pause]
CLOTHING:    Pants, Shirt
[12 second pause]
BODYPARTS:   Default Eyes, Hair, Shape, Skin
```

### Configuration (remote-http-test.py)

```python
CONTROLLER_URL = ""      # Set via command line
PAUSE_BETWEEN_TYPES = 12 # seconds
PAUSE_BETWEEN_ITEMS = 2  # seconds between items within a type
```

## Deployment Steps

1. Rez a prim in OpenSim viewer
2. Copy `master-controller.lsl` into the prim's contents as a new script
3. Touch/reset the script — it announces the HTTP URL on channel -800
4. Copy the URL and run: `python remote-http-test.py <url>`

## Particle Presets in master-controller.lsl

The master-controller has 7 built-in particle presets with 3+ second lifetimes:

| Preset | PSYS_PART_MAX_AGE | Pattern | Notes |
|--------|-------------------|---------|-------|
| smoke | 4.0s | EXPLODE | Gray, growing scale |
| fire | 2.0s | EXPLODE | Orange-red, emissive |
| fountain | 4.0s | ANGLE_CONE | Blue, burst 10×10 |
| bubble | 3.0s | ANGLE_CONE | Light blue, burst 15×5 |
| sparkle/magic | 2.0s | EXPLODE | Yellow-pink, burst 20×20 |
| heart | 3.0s | ANGLE_CONE | Pink-red, burst 5×5 |

All particle constants are **numeric only** — `PSYS_PART_FLAGS, 256` not `PSYS_PART_EMISSIVE_MASK`. Symbolic PSYS names do not exist in OpenSim 0.9.3.0 YEngine.

## Known Issues & Fixes

- **MCP returns 404**: OpenSim restarted. Restart MCP: `~/.hermes/skills/opensim/opensim-mcp/scripts/start-mcp.sh`
- **MCP fails to connect**: Use raw curl session commands as fallback:
  ```bash
  SESSION=$(curl -s -X POST http://127.0.0.1:9000/StartSession/ \
    -d "USER=Test" -d "PASS=secret" | grep -oP '<SessionID>\K[^<]+')
  curl -s -X POST http://127.0.0.1:9000/SessionCommand/ \
    -d "ID=$SESSION" -d "COMMAND=show users full"
  ```
- **HTTP IN denied**: Check `ExternalHostNameForLSL` in `[Network]` section of OpenSim.ini. See opensim-mcp SKILL.md → Troubleshooting → "llRequestURL() / osRequestURL() denied in standalone mode".
- **Animations not found**: Library animations are in the avatar's **Library folder**, not the object's inventory. Use `findInInventory(name, INVENTORY_ANIMATION)` which searches the owner's entire inventory including Library.

## OpenSim Library Asset UUIDs

Library root: `00000112-000f-0000-0000-000100bba000`

Inventory XML files at:
- `~/opensimulator/bin/inventory/AnimationsLibrary/AnimationsLibraryItems.xml`
- `~/opensimulator/bin/inventory/GesturesLibrary/GesturesLibraryItems.xml`
- `~/opensimulator/bin/inventory/TexturesLibrary/TexturesLibraryItems.xml`
- `~/opensimulator/bin/inventory/ClothingLibrary/ClothingLibraryItems.xml`
- `~/opensimulator/bin/inventory/BodyPartsLibrary/BodyPartsLibraryItems.xml`

These XML files contain item names, UUIDs, and description keys. Item discovery is handled by `getInvByType()` which enumerates inventory via `llGetInventoryName(type, i)` — no hardcoded lists needed.