# LSL Script Fixes for OpenSim

This session's fixes and discoveries for OpenSim LSL scripts.

## Error: "undefined name continue"

**Symptom**: `(229,27) Error: undefined constant/function/variable continue`

**Cause**: OpenSim LSL/YEngine does not support the `continue` keyword in loops.

**Affected scripts**: give-v1.lsl, trigger-v1.lsl, trigger-v2.lsl, media-v1.lsl, master-controller.lsl, rezzer-v3-fixed.lsl

**Fix**: Restructure the loop to use if-else instead of continue:

```lsl
// WRONG:
for (i = 0; i < count; i++) {
    string name = llGetInventoryName(type, i);
    if (name == "") continue;  // ERROR
    // ... rest of loop body
}

// CORRECT - wrap body in if:
for (i = 0; i < count; i++) {
    string name = llGetInventoryName(type, i);
    if (name == "") {
        // Skip empty names - do nothing
    } else {
        // ... rest of loop body
    }
}

// ALTERNATIVE - check before using name:
for (i = 0; i < count; i++) {
    string name = llGetInventoryName(type, i);
    if (name != "") {
        // safe to use name here
    }
}
```

**Key insight**: Empty inventory names `""` won't match any real item comparison anyway, so the check is just for safety. The comparison `llToLower("") == llToLower("target")` just returns FALSE and skips — no crash.

## Error: "undefined constant/function/variable ATTACHMENT_KEY"

**Symptom**: `(707,25) Error: undefined constant/function/variable ATTACHMENT_KEY` — same on line 723

**Cause**: Script calls `llAttachAvatarAssets(ATTACHMENT_KEY, found)` — this function **does not exist** in LSL or OSSL. Correct OpenSim function is `osForceAttachToAvatarFromInventory(string itemName, integer attachmentPoint)`.

**Note**: item name FIRST, attachment point second — original code had the order backwards.

**Affected**: `master-controller.lsl` — `wearClothingHTTP()` line 708 and `wearBodyPartHTTP()` line 723

**Fix** — replace both non-existent calls:
```lsl
// WRONG:
llAttachAvatarAssets(ATTACHMENT_KEY, found);

// CORRECT:
osForceAttachToAvatarFromInventory(found, ATTACHMENT_KEY);
```

Add global constant near other globals:
```lsl
integer ATTACHMENT_KEY = 7;  // ATTACH_HUD_BACK — change to desired point
```

**Common attachment points**: ATTACH_HUD_TOP=25, ATTACH_HUD_BOTTOM=26, ATTACH_HUD_LEFT=27, ATTACH_HUD_RIGHT=28, ATTACH_HUD_BACK=7.

### Full Attachment Point Reference for osForceAttachToAvatarFromInventory

```lsl
// Syntax: osForceAttachToAvatarFromInventory(string itemName, integer attachmentPoint)
// itemName = inventory item to attach
// attachmentPoint = raw integer (LSLand constants not supported in OpenSim YEngine)
```

| Name | Value | Common Use |
|------|-------|------------|
| `ATTACH_CHEST` | 1 | Clothing/shirt |
| `ATTACH_MUZZLE` | 5 | Face/head |
| `ATTACH_HUD_BACK` | 7 | HUD (default for master-controller) |
| `ATTACH_HUD_TOP` | 25 | HUD |
| `ATTACH_HUD_BOTTOM` | 26 | HUD |
| `ATTACH_HUD_LEFT` | 27 | HUD |
| `ATTACH_HUD_RIGHT` | 28 | HUD |
| `ATTACH_LHAND_RING` | 16 | Jewelry (left ring) |
| `ATTACH_RHAND_RING` | 17 | Jewelry (right ring) |
| `ATTACH_LARM` | 3 | Left arm |
| `ATTACH_RARM` | 4 | Right arm |
| `ATTACH_LFOOT` | 18 | Left foot |
| `ATTACH_RFOOT` | 19 | Right foot |
| `ATTACH_BACK` | 20 | Back attachment |
| `ATTACH_PELVIS` | 9 | Pelvis |
| `ATTACH_TAIL_BASE` | 41 | Tail base |
| `ATTACH_WOLF_TAIL` | 42 | Wolf tail tip |

**Usage in master-controller.lsl**: The `ATTACHMENT_KEY` global is set near other globals. Change its value to select the desired attachment point:
```lsl
integer ATTACHMENT_KEY = 7;  // Default: HUD_BACK — change to 1 for CHEST, etc.
```

For clothing HUD: 7 (HUD_BACK)
For body attachment: 1 (CHEST)
For tail/pelvis: 9 (PELVIS), 41 (TAIL_BASE), 42 (WOLF_TAIL)

## Error: "Button label cannot be blank"

**Symptom**: `llDialog: Button label cannot be blank`

**Cause**: OpenSim LSL/YEngine does not support the `continue` keyword in loops.

**Affected scripts**: give-v1.lsl, trigger-v1.lsl, trigger-v2.lsl, media-v1.lsl, master-controller.lsl, rezzer-v3-fixed.lsl

**Fix**: Restructure the loop to use if-else instead of continue:

```lsl
// WRONG:
for (i = 0; i < count; i++) {
    string name = llGetInventoryName(type, i);
    if (name == "") continue;  // ERROR
    // ... rest of loop body
}

// CORRECT - wrap body in if:
for (i = 0; i < count; i++) {
    string name = llGetInventoryName(type, i);
    if (name == "") {
        // Skip empty names - do nothing
    } else {
        // ... rest of loop body
    }
}

// ALTERNATIVE - check before using name:
for (i = 0; i < count; i++) {
    string name = llGetInventoryName(type, i);
    if (name != "") {
        // safe to use name here
    }
}
```

**Key insight**: Empty inventory names `""` won't match any real item comparison anyway, so the check is just for safety. The comparison `llToLower("") == llToLower("target")` just returns FALSE and skips — no crash.

## Error: "Button label cannot be blank"

**Symptom**: `llDialog: Button label cannot be blank`

**Cause**: `llGetInventoryName()` returns empty string `""` for some inventory slots (deleted/reserved items). These get added to button lists and crash llDialog.

**Fix**: Always filter empty names when building inventory lists:

```lsl
// WRONG - empty names cause llDialog crash:
list items = [];
integer count = llGetInventoryNumber(INVENTORY_ANIMATION);
for (i = 0; i < count; i++) {
    items += [llGetInventoryName(INVENTORY_ANIMATION, i)];  // May add ""!
}

// CORRECT - filter empty:
list items = [];
integer count = llGetInventoryNumber(INVENTORY_ANIMATION);
for (i = 0; i < count; i++) {
    string name = llGetInventoryName(INVENTORY_ANIMATION, i);
    if (name != "") items += [name];
}
```

## Error: "undefined PSYS_* constant" (SYMBOLIC)

**Symptom**: `(line) Error: undefined constant/function/variable PSYS_SRC_PATTERN_EXPLODE` or similar PSYS constants

**Cause**: OpenSim's YEngine does not support symbolic particle constants. ALL particle constants must be numeric integers.

**Known unsupported constants** (always use numeric replacement):

| Invalid Constant | Numeric Value | Notes |
|-----------------|---------------|-------|
| `PSYS_SRC_PATTERN_EXPLODE` | `2` | Pattern type |
| `PSYS_SRC_PATTERN_CONE` | `4` | Pattern type (ANGLE_CONE) |
| `PSYS_PART_EMISSIVE_MASK` | `256` | Glow flag |
| `PSYS_SRC_LIFETIME` | — | Does not exist — remove |
| `PSYS_SRC_ANGLE_BEGIN` | — | Does not exist — remove |
| `PSYS_SRC_ANGLE_END` | — | Does not exist — remove |
| `PSYS_PART_FOUR_SOURCE_DEPTH` | — | Does not exist — remove |
| `PSYS_BF_SOURCE_ALPHA` | — | Blend function — remove |
| `PSYS_BF_ONE_MINUS_SOURCE_ALPHA` | — | Blend function — remove |
| `PSYS_PART_START_GLOW` / `PSYS_PART_END_GLOW` | — | Does not exist — remove |
| `PSYS_SRC_BURN_COLOR` | — | Does not exist — remove |
| `PSYS_SRC_OUTER_TARGET_ALPHA` | — | Does not exist — remove |
| `PSYS_SRC_INNER_TARGET_ALPHA` | — | Does not exist — remove |
| `PSYS_SRC_OMEGA` | — | Does not exist — remove |

**Fix**: Replace ALL symbolic PSYS constants with raw integers. Working template:

```lsl
// Fire effect — all numeric, no symbolic names
llParticleSystem([
    PSYS_PART_FLAGS, 256, // EMISSIVE (was PSYS_PART_EMISSIVE_MASK)
    PSYS_PART_MAX_AGE, 2.0,
    PSYS_PART_START_SCALE, <0.5, 0.5, 0.0>,  // Z=0!
    PSYS_PART_END_SCALE, <0.1, 0.1, 0.0>,
    PSYS_PART_START_COLOR, <1.0, 0.5, 0.3>,  // RGB only, no alpha
    PSYS_PART_END_COLOR, <0.9, 0.2, 0.1>,
    PSYS_PART_START_ALPHA, 1.0,
    PSYS_PART_END_ALPHA, 0.0,
    PSYS_SRC_PATTERN, 2, // EXPLODE (was PSYS_SRC_PATTERN_EXPLODE)
    PSYS_SRC_MAX_AGE, 0,
    PSYS_SRC_TEXTURE, ""
]);

// Fountain — uses pattern 4 (ANGLE_CONE)
llParticleSystem([
    PSYS_PART_FLAGS, 256, // EMISSIVE
    PSYS_PART_MAX_AGE, 4.0,
    PSYS_PART_START_SCALE, <0.2, 0.2, 0.0>,
    PSYS_PART_END_SCALE, <0.1, 0.1, 0.0>,
    PSYS_PART_START_COLOR, <0.5, 0.8, 1.0>,
    PSYS_PART_END_COLOR, <0.3, 0.6, 1.0>,
    PSYS_PART_START_ALPHA, 1.0,
    PSYS_PART_END_ALPHA, 0.0,
    PSYS_SRC_PATTERN, 4, // ANGLE_CONE (was PSYS_SRC_PATTERN_CONE)
    PSYS_SRC_BURST_RATE, 10.0,
    PSYS_SRC_BURST_PART_COUNT, 10,
    PSYS_SRC_MAX_AGE, 0,
    PSYS_SRC_TEXTURE, ""
]);
```

**Particle Color Format**: Use 3-component vectors `<R, G, B>` ONLY. Do NOT use 4-component with alpha.

**Particle Scale Format**: Use Z = 0.0 (2D-style vectors work correctly).

**Scripts affected**: All scripts with particle systems — particle-v1.lsl, master-controller.lsl (v2), any script using particle presets.

## Error: "No more than 12 buttons can be shown"

**Symptom**: `llDialog: No more than 12 buttons can be shown`

**Cause**: llDialog limits to 12 buttons max (3x4 grid). Pagination required for long lists.

**Fix**: Limit to 9 items per page (leaving room for Prev/Next navigation):

```lsl
integer perPage = 9;  // Leave room for Nav buttons
integer start = page * perPage;
integer end = start + perPage;
if (end > total) end = total;

list buttons = llList2List(anims, start, end - 1);

// Add navigation if needed
if (page > 0) buttons += ["<< Prev"];
if (end < total) buttons += ["Next >>"];
```

## Menu Channel Conflict Between Scripts in Same Prim

**Symptom**: Clicking "Play Anim" in master-controller shows animation sub-menu. Clicking "List Anim" (a SOUND menu button) produces error "Animation not found: List Anim".

**Root cause**: Two scripts using overlapping `gMenuChannel` ranges:
- `master-controller.lsl`: `gMenuChannel = -8999` (listens -8999 through -8993)
- `trigger-v2.lsl`: `gMenuChannel = -8998` (was before fix)

Both scripts' `listen` handlers use `ch >= gMenuChannel && ch <= gMenuChannel + N`. The "List Anim" button from master-controller's sound sub-menu opens on channel -8998, which trigger-v2 also intercepts, and passes "List Anim" to its `playAnim()` function → error.

**Fix**: Offset one script's menu channel by -100 or more to avoid overlap:

```lsl
// In trigger-v2.lsl - offset to avoid master-controller conflict:
integer gChatChannel = 998;
integer gMenuChannel = -9100;  // Changed from -8998 (offset by -102)
```

This ensures:
- master-controller sub-menus: -8999, -8998, -8997, -8996, -8995, -8994, -8993
- trigger-v2 sub-menus: -9100, -9099, -9098, -9097, -9096, -9095, -9094

**Rule**: When multiple dialog-based scripts are in the same prim, use non-overlapping channel ranges. Offset by 100+ to be safe.

## Script Conflict: Touch Events in Same Prim

**Symptom**: Avatar says "Animation not found: List Anim" when selecting from trigger menu

**Cause**: Multiple scripts with `touch_start` in the same prim all fire simultaneously. The first script's sub-menu button (e.g., "List Anim" from sounds) gets picked up by another script's animation handler.

**Solution**: Separate scripts by prim OR offset menu channels (see above).

| Prim | Scripts | Purpose |
|------|---------|---------|
| Controller | master-controller, trigger-v2, give-v1, particle-v1, media-v1 | Control |
| Rezzer | rezzer-v3-fixed.lsl | Object rezzing |

**Rule**: Don't put multiple touch-based scripts in the same prim without channel offset.

## Fixed Scripts Summary

| Script | Fixes Applied |
|--------|--------------|
| give-v1.lsl | Removed `continue` (2 places), filter empty names in getGiveableList, getObjectList, getTextureList |
| trigger-v1.lsl | Removed `continue`, filter empty in getInvByType, findInInventory |
| trigger-v2.lsl | Removed `continue`, filter empty in getInvByTypeSafe, findInInventory |
| media-v1.lsl | Removed `continue`, filter empty in getInvByType, findInInventory |
| master-controller.lsl | Removed `continue`, filter empty in getInvByType, findInInventory, replaced `llAttachAvatarAssets` with `osForceAttachToAvatarFromInventory` |
| rezzer-v3-fixed.lsl | Removed `continue`, filter empty in findInInventory |
| rlv-v1.lsl | Replaced hardcoded blank button `""` with `"[None]"` |

## File Locations

All scripts at: `/home/rjodouin/.hermes/skills/opensim-asset-creation/scripts/`

| Script | Lines | Purpose |
|-------|-------|---------|
| master-controller.lsl | 866 | PRIMARY - all-in-one control |
| trigger-v2.lsl | 438 | Animation/sound trigger |
| give-v1.lsl | 409 | Give items |
| particle-v1.lsl | 657 | Particle effects |
| media-v1.lsl | 486 | Media URLs |
| rezzer-v3-fixed.lsl | 273 | Object rezzing |
| rlv-v1.lsl | 316 | RLV restrictions |
| anim-test-v2.lsl | ~80 | Library animation test |