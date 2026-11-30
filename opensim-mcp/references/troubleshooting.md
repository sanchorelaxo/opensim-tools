# LSL Compile Errors — OpenSim LSL ≠ Standard SL LSL

These are NOT viewer issues — OpenSim's YEngine doesn't support some standard LSL patterns.

## Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `(line, col) Error: undefined constant/function/variable break` | `break` keyword doesn't exist in OpenSim | Exit loop via `i = count;` or restructure |
| `(line, col) Error: undefined constant/function/variable llClamp` | `llClamp()` doesn't exist | Manual: `if(v<min)v=min;if(v>max)v=max;` |
| `(line, col) Error: undefined constant/function/variable llGetInventoryType(string,integer)` | Wrong arg count | Use `llGetInventoryType(name)` with 1 arg only |
| `(line, col) Error: undefined name llStringTrim(string)` | `llStringTrim()` doesn't exist | Write a manual trim helper or use bare string checks |
| `llDialog: Button label cannot be blank` | Empty strings in button list | Remove blank `" "` separators, use only valid button names |

## Loop Exit (no `break`)

```lsl
// WRONG - break doesn't exist in OpenSim LSL:
for (i = 0; i < count; i++) {
    if (found) break;  // COMPILE ERROR
}

// CORRECT:
integer found = -1;
for (i = 0; i < count; i++) {
    if (llGetInventoryName(INVENTORY_OBJECT, i) == target) {
        found = i;
        i = count;  // Exit loop
    }
}
```

## Manual Clamp (no `llClamp`) / Manual Trim (no `llStringTrim`)

```lsl
// WRONG - llClamp doesn't exist:
float val = llClamp(value, 0.0, 1.0);  // COMPILE ERROR

// CORRECT:
float val = value;
if (val < 0.0) val = 0.0;
if (val > 1.0) val = 1.0;

// WRONG - llStringTrim doesn't exist:
string t = llStringTrim(input);  // COMPILE ERROR

// CORRECT (if you need trim):
string t = input;  // Use bare string comparison, or:
if (llGetSubString(t, 0, 0) == " ") t = llGetSubString(t, 1, -1);  // strip leading space
```

**Note:** In most cases you can skip trim entirely — `if (str != "")` works without trimming.

## llDialog Button List (no blank buttons)

```lsl
// WRONG - blank strings cause error:
list buttons = ["OK", "", "──────────", "", "Help"];  // ERROR

// CORRECT - no blank entries:
list buttons = ["OK", "Status", "Help"];
```

## Particle System Constants — NOT Supported in OpenSim LSL

OpenSim's YEngine does not support many particle constants that work in standard SL LSL.

**Known unsupported constants:**

| Constant | Purpose | Fix |
|----------|---------|-----|
| `PSYS_PART_FOUR_SOURCE_DEPTH` | Depth flag | Remove; use `PSYS_PART_EMISSIVE_MASK` alone |
| `PSYS_BF_SOURCE_ALPHA` | Blend source | Remove |
| `PSYS_BF_ONE_MINUS_SOURCE_ALPHA` | Blend dest | Remove |
| `PSYS_PART_START_GLOW` / `PSYS_PART_END_GLOW` | Glow values | Remove |
| `PSYS_SRC_BURN_COLOR` | Burn color | Remove |
| `PSYS_SRC_OUTER_TARGET_ALPHA` | Outer alpha target | Remove |
| `PSYS_SRC_INNER_TARGET_ALPHA` | Inner alpha target | Remove |
| `PSYS_SRC_OMEGA` | Angular velocity | Remove |

**Known unsupported symbolic names (use raw integers instead):**

| Constant | Fix |
|----------|-----|
| `PSYS_SRC_PATTERN_EXPLODE` | Use `2` |
| `PSYS_SRC_PATTERN_CONE` | Use `4` |
| `PSYS_PART_EMISSIVE_MASK` | Use `256` |
| `PSYS_SRC_LIFETIME` | Remove — does not exist |
| `PSYS_SRC_ANGLE_BEGIN` / `PSYS_SRC_ANGLE_END` | Remove — do not exist |

See `opensim-asset-creation/references/particle-system-ref.md` for complete working particle presets using only numeric constants.

## Session-based curl (fallback when MCP fails)

```bash
SESSION=$(curl -s -X POST http://127.0.0.1:9000/StartSession/ \
  -d "USER=Test" -d "PASS=secret" | grep -oP '<SessionID>\K[^<]+')
curl -s -X POST http://127.0.0.1:9000/SessionCommand/ \
  -d "ID=$SESSION" -d "COMMAND=show users full"
curl -s -X POST http://127.0.0.1:9000/ReadResponses/$SESSION/
```

## opensim.sh CRLF Fix

```bash
# If opensim.sh has CRLF line endings (from Windows/mixed origins),
# fix it first or you get "cannot execute: required file not found":
sed -i 's/\r$//' ~/opensimulator/bin/opensim.sh
chmod +x ~/opensimulator/bin/opensim.sh

# The wrapper also uses relative dotnet OpenSim.dll so it only works from bin/.
# Use the direct form instead:
/usr/bin/dotnet OpenSim.dll -console=rest
```

## Port 9000 Occupied After Crash

- If OpenSim crashed, an orphaned dotnet process may still hold port 9000.
- Find it: `ss -tlnp | grep 9000` (shows PID/command) or `lsof -i :9000`
- Kill: `kill <PID>` then restart OpenSim
- **Two dotnet processes can coexist** — one with `-console=rest` (MCP bridge), one without. Port 9000 is bound by whichever starts first.
- **Which instance is active?** — `tail -n 3 ~/opensimulator/bin/OpenSim.log`. If timestamps match current time, it's live.
- **Log files**: Only `OpenSim.log` (298KB+) is active. `opensim.log` (22KB), `opensim-console.log`, `opensim_direct.log` are stale.